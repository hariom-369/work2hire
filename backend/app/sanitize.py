"""Drop contact details and links that do not appear in the PDF."""
import re

from .schemas import ResumeProfile


def _key(url: str) -> str:
    return re.sub(r"^(https?://)?(www\.)?", "", url.strip().lower()).rstrip("/")


def _url_in_source(key: str, source: str) -> bool:
    # Match the whole URL: "github.com/alex" must not pass because of "github.com/alex-sharma".
    pattern = (
        r"(?<![a-z0-9.@_-])(?:https?://)?(?:www\.)?"
        + re.escape(key)
        + r"/*(?![a-z0-9_/?#=&%~@+-])(?!\.[a-z0-9])"
    )
    return re.search(pattern, source) is not None


def _email_in_source(email: str, source: str) -> bool:
    pattern = r"(?<![a-z0-9._%+-])" + re.escape(email) + r"(?![a-z0-9_%+-])(?!\.[a-z0-9])"
    return re.search(pattern, source) is not None


def _phone_in_source(phone: str, source: str) -> bool:
    digits = re.sub(r"\D", "", phone)
    if not 7 <= len(digits) <= 15 or re.fullmatch(r"(?:(?:19|20)\d\d){2}", digits):
        return False  # too short or long for a phone number, or a date range like 2021 - 2025
    # Compare against single runs of digits, so unrelated numbers cannot combine into a match.
    for run in re.findall(r"\d(?:[\d().\-\u2010-\u2013]|[^\S\r\n])*", source):
        if digits in re.sub(r"\D", "", run):
            return True
    return False


def _safe_url(url: str | None, source: str) -> str | None:
    url = (url or "").strip()
    if not url:
        return None
    key = _key(url)
    # Reject other schemes (javascript:, data:) and anything not in the resume.
    if not key or re.match(r"^[a-z][a-z0-9+.-]*:(?!\d)", key) or not _url_in_source(key, source):
        return None
    return url if url.lower().startswith(("http://", "https://")) else f"https://{url}"


def sanitize(profile: ResumeProfile, text: str, urls: list[str]) -> ResumeProfile:
    source = "\n".join([text, *urls]).lower()
    c = profile.contact
    if c.email and not _email_in_source(c.email.lower(), source):
        c.email = None
    if c.phone and not _phone_in_source(c.phone, source):
        c.phone = None
    links = []
    for link in c.links:
        if url := _safe_url(link.url, source):
            link.url = url
            links.append(link)
    c.links = links
    for project in profile.projects:
        project.url = _safe_url(project.url, source)
    return profile
