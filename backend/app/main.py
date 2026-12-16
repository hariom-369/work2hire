import os

from dotenv import load_dotenv
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .errors import AppError
from .llm_service import parse_resume
from .pdf_service import MAX_BYTES, extract_text
from .sanitize import sanitize
from .schemas import ResumeProfile

load_dotenv()
app = FastAPI(title="Resume to Portfolio API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")],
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


# A plain "def" runs in a thread pool, so blocking work does not freeze the server.
@app.post("/api/resume", response_model=ResumeProfile)
def create_profile(file: UploadFile = File(...)):
    data = file.file.read(MAX_BYTES + 1)
    text, urls = extract_text(data)
    profile = parse_resume(text, urls)
    if not profile.is_resume or not profile.name:
        raise AppError(422, "NOT_RESUME", "This does not look like a resume.")
    return sanitize(profile, text, urls)
