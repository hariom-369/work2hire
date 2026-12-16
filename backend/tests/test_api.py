from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.llm_service import _build_config, _candidate_models
from app.main import _parse_origins, _rate_hits, app
from app.sanitize import sanitize
from app.schemas import Contact, Education, Experience, Link, Project, ResumeProfile, SkillGroup

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clear_rate_limit_state():
    _rate_hits.clear()
    yield
    _rate_hits.clear()


def _make_pdf(pages_text: list[str], uri: str | None = None) -> bytes:
    """Build a minimal valid PDF 1.4 in memory for testing."""
    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    font_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    pages_id = 2
    add_obj(b"PLACEHOLDER")

    page_ids: list[int] = []
    for text in pages_text:
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = f"BT /F1 12 Tf 50 750 Td ({escaped}) Tj ET".encode("latin-1")
        content_id = add_obj(
            f"<< /Length {len(stream)} >>\nstream\n".encode("latin-1") + stream + b"\nendstream"
        )
        annots_entry = ""
        if uri:
            annot_id = add_obj(
                f"<< /Type /Annot /Subtype /Link /Rect [50 730 200 750] /A << /S /URI /URI ({uri}) >> >>".encode(
                    "latin-1"
                )
            )
            annots_entry = f" /Annots [{annot_id} 0 R]"
        page_id = add_obj(
            f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R{annots_entry} >>".encode(
                "latin-1"
            )
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("latin-1")
    catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("latin-1"))

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{i} 0 obj\n".encode("latin-1") + obj + b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return bytes(out)


def upload(data: bytes):
    return client.post("/api/resume", files={"file": ("cv.pdf", data, "application/pdf")})


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_rejects_non_pdf():
    res = upload(b"hello")
    assert res.status_code == 415
    assert res.json()["error"]["code"] == "NOT_PDF"


def test_rejects_broken_pdf():
    res = upload(b"%PDF-1.4 broken")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "UNREADABLE_PDF"


def test_rejects_large_file():
    res = upload(b"%PDF" + b"0" * (5 * 1024 * 1024))
    assert res.status_code == 413
    assert res.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_rejects_too_many_pages():
    pdf = _make_pdf(["Page content with enough characters"] * 6)
    res = upload(pdf)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "TOO_MANY_PAGES"


def test_rejects_no_text_pdf():
    pdf = _make_pdf(["Short"])
    res = upload(pdf)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "NO_TEXT"


def test_missing_file():
    res = client.post("/api/resume")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "NO_FILE"


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    pdf = _make_pdf(["Alex Sharma Full Stack Developer " + "x" * 100])
    res = upload(pdf)
    assert res.status_code == 500
    assert res.json()["error"]["code"] == "NOT_CONFIGURED"


def test_rejects_non_resume(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    mock_profile = ResumeProfile(is_resume=False, name=None)
    pdf = _make_pdf(["Invoice #12345 Total Amount $500 " + "item " * 30])
    with patch("app.llm_service.genai.Client") as mock_client_cls:
        mock_client_cls.return_value.models.generate_content.return_value = SimpleNamespace(
            text=mock_profile.model_dump_json()
        )
        res = upload(pdf)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "NOT_RESUME"


def test_fallback_model_and_full_parse(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "primary-model")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "fallback-model")

    mock_profile = ResumeProfile(
        is_resume=True,
        name="Alex Sharma",
        headline="Full Stack Developer",
        about="Full stack developer building web applications.",
        contact=Contact(
            email="alex@example.com",
            phone="+91 98765 43210",
            location="Bengaluru, India",
            links=[
                Link(label="GitHub", url="https://github.com/alex-sharma"),
                Link(label="Hallucinated", url="https://evil.example.com/fake"),
            ],
        ),
        education=[Education(institution="NIT Karnataka", degree="B.Tech CS", duration="2021-2025", score="8.9 CGPA")],
        experience=[
            Experience(
                role="Software Engineer Intern",
                company="Acme Tech",
                duration="May 2024 - Jul 2024",
                highlights=["Built FastAPI endpoints."],
            )
        ],
        skills=[SkillGroup(category="Languages", items=["Python", "JavaScript"])],
        projects=[Project(name="Career Platform", description="Job board app", tech=["React", "FastAPI"])],
        certifications=["AWS Cloud Practitioner"],
        achievements=["Hackathon Winner 2024"],
    )

    resume_text = (
        "Alex Sharma Full Stack Developer alex@example.com +91 98765 43210 Bengaluru India "
        "NIT Karnataka B.Tech CS Acme Tech Career Platform AWS Cloud Practitioner Hackathon Winner 2024"
    )
    pdf = _make_pdf([resume_text], uri="https://github.com/alex-sharma")

    calls: list[str] = []

    def fake_generate_content(model, contents, config):
        calls.append(model)
        if model == "primary-model":
            raise RuntimeError("Primary model overloaded")
        return SimpleNamespace(text=mock_profile.model_dump_json())

    with patch("app.llm_service.genai.Client") as mock_client_cls:
        mock_client_cls.return_value.models.generate_content.side_effect = fake_generate_content
        res = upload(pdf)

    assert res.status_code == 200
    assert calls == ["primary-model", "fallback-model"]
    body = res.json()
    assert body["name"] == "Alex Sharma"
    assert body["contact"]["email"] == "alex@example.com"
    assert body["contact"]["phone"] == "+91 98765 43210"
    assert [l["url"] for l in body["contact"]["links"]] == ["https://github.com/alex-sharma"]


def test_both_models_fail_returns_502(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    pdf = _make_pdf(["Alex Sharma Software Engineer " + "experience " * 20])
    with patch("app.llm_service.genai.Client") as mock_client_cls:
        mock_client_cls.return_value.models.generate_content.side_effect = RuntimeError("API down")
        res = upload(pdf)
    assert res.status_code == 502
    assert res.json()["error"]["code"] == "PARSE_FAILED"


def test_sanitize_drops_invented_and_unsafe_details():
    profile = ResumeProfile(
        is_resume=True,
        contact=Contact(
            email="fake@example.com",
            phone="9999999999",
            links=[
                Link(label="GitHub", url="github.com/alex"),
                Link(label="Invented", url="https://linkedin.com/in/nobody"),
                Link(label="Bad", url="javascript:alert(1)"),
            ],
        ),
        projects=[Project(name="Demo", url="https://not-in-pdf.example.com")],
    )
    out = sanitize(profile, "Alex github.com/alex javascript:alert(1)", [])
    assert out.contact.email is None
    assert out.contact.phone is None
    assert [l.url for l in out.contact.links] == ["https://github.com/alex"]
    assert out.projects[0].url is None


SOURCE_TEXT = "Alex alex@example.com +91 98765-43210 github.com/alex-sharma.\nIntern 2021 - 2025, rank 4321"


@pytest.mark.parametrize(
    "url, kept",
    [
        ("github.com/alex-sharma", True),
        ("https://www.github.com/alex-sharma/", True),
        ("  github.com/alex-sharma  ", True),
        ("github.com/alex", False),
        ("github.com", False),
        ("hub.com/alex-sharma", False),
        ("example.com", False),
    ],
)
def test_sanitize_matches_whole_urls(url, kept):
    profile = ResumeProfile(is_resume=True, projects=[Project(name="Demo", url=url)])
    out = sanitize(profile, SOURCE_TEXT, [])
    assert (out.projects[0].url is not None) is kept
    if kept:
        assert " " not in out.projects[0].url


@pytest.mark.parametrize(
    "email, kept",
    [("alex@example.com", True), ("Alex@Example.com", True), ("x@example.com", False), ("alex@example.co", False)],
)
def test_sanitize_matches_whole_emails(email, kept):
    profile = ResumeProfile(is_resume=True, contact=Contact(email=email))
    assert (sanitize(profile, SOURCE_TEXT, []).contact.email is not None) is kept


@pytest.mark.parametrize(
    "phone, kept",
    [
        ("+91 98765 43210", True),
        ("9876543210", True),
        ("2021 2025", False),
        ("2025 4321", False),
        ("4321", False),
    ],
)
def test_sanitize_verifies_phone_numbers(phone, kept):
    profile = ResumeProfile(is_resume=True, contact=Contact(phone=phone))
    assert (sanitize(profile, SOURCE_TEXT, []).contact.phone is not None) is kept


def test_ready_checks_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = client.get("/api/ready")
    assert res.status_code == 503
    assert res.json()["error"]["code"] == "NOT_CONFIGURED"

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    res = client.get("/api/ready")
    assert res.status_code == 200
    assert res.json() == {"status": "ready"}


def test_parse_origins_handles_multiple_and_trailing_slashes():
    assert _parse_origins(None) == ["http://localhost:5173"]
    assert _parse_origins(" https://app.example.com/ , https://preview.example.com ") == [
        "https://app.example.com",
        "https://preview.example.com",
    ]


def test_rate_limit_blocks_excess_requests(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "2")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "60")
    headers = {"x-forwarded-for": "203.0.113.10"}

    assert client.post("/api/resume", files={"file": ("a.txt", b"hello", "text/plain")}, headers=headers).status_code == 415
    assert client.post("/api/resume", files={"file": ("a.txt", b"hello", "text/plain")}, headers=headers).status_code == 415
    res = client.post("/api/resume", files={"file": ("a.txt", b"hello", "text/plain")}, headers=headers)
    assert res.status_code == 429
    assert res.json()["error"]["code"] == "RATE_LIMITED"

    # Different client IP is not blocked.
    other = client.post(
        "/api/resume",
        files={"file": ("a.txt", b"hello", "text/plain")},
        headers={"x-forwarded-for": "203.0.113.11"},
    )
    assert other.status_code == 415


def test_llm_config_and_candidate_models(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "gemini-3.1-flash-lite")
    assert _candidate_models() == ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash"]

    non_lite_cfg = _build_config("gemini-3.8-flash")
    assert non_lite_cfg.thinking_config is not None
    assert non_lite_cfg.thinking_config.thinking_budget == 0

    lite_cfg = _build_config("gemini-3.5-flash-lite")
    assert lite_cfg.thinking_config is None
