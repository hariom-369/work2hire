"""Drop contact details and links that do not appear in the PDF."""
import re

from .schemas import ResumeProfile


def _key(url: str) -> str:
    return re.sub(r"^(https?://)?(www\.)?", "", url.strip().lower()).rstrip("/")


def _safe_url(url: str | None, source: str) -> str | None:
    if not url:
        return None
    key = _key(url)
    # Reject other schemes (javascript:, data:) and anything not in the resume.
    if not key or re.match(r"^[a-z][a-z0-9+.-]*:(?!\d)", key) or key not in source:
        return None
    return url if url.lower().startswith(("http://", "https://")) else f"https://{url}"


def sanitize(profile: ResumeProfile, text: str, urls: list[str]) -> ResumeProfile:
    source = "\n".join([text, *urls]).lower()
    c = profile.contact
    if c.email and c.email.lower() not in source:
        c.email = None
    if c.phone:
        digits = re.sub(r"\D", "", c.phone)
        if not digits or digits not in re.sub(r"\D", "", text):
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
