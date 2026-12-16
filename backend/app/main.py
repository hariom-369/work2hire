from collections import defaultdict, deque
import os
from pathlib import Path
import threading
import time

from dotenv import load_dotenv
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .errors import AppError
from .llm_service import get_api_key, parse_resume
from .pdf_service import MAX_BYTES, extract_text
from .sanitize import sanitize
from .schemas import ResumeProfile

load_dotenv()


def _parse_origins(raw: str | None) -> list[str]:
    origins = [o.strip().rstrip("/") for o in (raw or "").split(",") if o.strip()]
    return origins or ["http://localhost:5173"]


_rate_lock = threading.Lock()
_rate_hits: dict[str, deque[float]] = defaultdict(deque)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _enforce_rate_limit(request: Request) -> None:
    limit = int(os.getenv("RATE_LIMIT_REQUESTS", "20"))
    window = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
    if limit <= 0 or window <= 0:
        return
    now = time.monotonic()
    ip = _client_ip(request)
    with _rate_lock:
        if len(_rate_hits) > 10_000:
            stale = [k for k, q in _rate_hits.items() if not q or now - q[-1] >= window]
            for k in stale:
                del _rate_hits[k]
        hits = _rate_hits[ip]
        while hits and now - hits[0] >= window:
            hits.popleft()
        if len(hits) >= limit:
            raise AppError(429, "RATE_LIMITED", "Too many requests. Please wait a moment and try again.")
        hits.append(now)


app = FastAPI(title="Resume to Portfolio API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_origins(os.getenv("FRONTEND_ORIGIN")),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


@app.exception_handler(AppError)
def handle_app_error(_: Request, exc: AppError):
    return error(exc.status, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
def handle_bad_request(_: Request, __: RequestValidationError):
    return error(400, "NO_FILE", "Please choose a PDF file to upload.")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/ready")
def ready():
    if not get_api_key():
        raise AppError(503, "NOT_CONFIGURED", "The server is missing its API key.")
    return {"status": "ready"}


# A plain "def" runs in a thread pool, so blocking work does not freeze the server.
@app.post("/api/resume", response_model=ResumeProfile)
def create_profile(request: Request, file: UploadFile = File(...)):
    _enforce_rate_limit(request)
    data = file.file.read(MAX_BYTES + 1)
    text, urls = extract_text(data)
    profile = parse_resume(text, urls)
    if not profile.is_resume or not profile.name:
        raise AppError(422, "NOT_RESUME", "This does not look like a resume.")
    return sanitize(profile, text, urls)


_static_dir = Path(os.getenv("STATIC_DIR", str(Path(__file__).resolve().parents[2] / "static")))
if _static_dir.is_dir():
    app.mount("/", StaticFiles(directory=_static_dir, html=True), name="static")
