# Resume to Portfolio

A full-stack web application that transforms an uploaded PDF resume into a clean, responsive portfolio website automatically, without manual data entry.

## Tech Stack

| Layer | Choice | Purpose |
|---|---|---|
| Frontend | React 19 + Vite | Fast component-based UI and dev proxy |
| Styling | Tailwind CSS 4 | Responsive desktop and mobile layout |
| Backend | Python 3.11+ & FastAPI | REST API with automatic OpenAPI docs at `/docs` |
| Validation | Pydantic | Shared schema for LLM structured output and API responses |
| PDF Parsing | `pdfplumber` | Extracts text and embedded hyperlink URIs |
| LLM Parsing | Gemini API (`google-genai`) | Extracts structured JSON matching `ResumeProfile` |
| Testing | `pytest` + `httpx` | Automated API, validation, and sanitization tests |
| Database | None | Stateless processing; no personal data is stored |

## Project Structure

```text
work2hire/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── errors.py        # Structured AppError exception
│   │   ├── llm_service.py   # Gemini structured output + fallback model
│   │   ├── main.py          # FastAPI routes, CORS, error handlers
│   │   ├── pdf_service.py   # File size, signature, page count, text & link extraction
│   │   ├── sanitize.py      # Drops unverified emails/phones/links & unsafe URL schemes
│   │   └── schemas.py       # Pydantic ResumeProfile schema
│   ├── tests/
│   │   └── test_api.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Portfolio.jsx
│   │   │   └── UploadZone.jsx
│   │   ├── api.js
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── screenshots/
├── .gitignore
└── README.md
```

## Setup and Running Locally

### Prerequisites
- Python 3.11+
- Node.js 20.19+ (or 22.12+)
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/)

### 1. Backend Setup

```bash
cd backend
python -m venv venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`
- **Windows (cmd):** `venv\Scripts\activate.bat`
- **macOS / Linux:** `source venv/bin/activate`

Install dependencies and configure environment variables:

```bash
pip install -r requirements.txt
cp .env.example .env    # Windows cmd: copy .env.example .env
```

Edit `backend/.env` and set your `GEMINI_API_KEY` (never commit `.env`):

```env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_FALLBACK_MODEL=gemini-3.1-flash-lite
FRONTEND_ORIGIN=http://localhost:5173
RATE_LIMIT_REQUESTS=20
RATE_LIMIT_WINDOW_SECONDS=60
```

Run tests and start the API server:

```bash
python -m pytest
uvicorn app.main:app --reload
```

The backend runs at `http://localhost:8000` (Swagger UI at `http://localhost:8000/docs`).

### 2. Frontend Setup

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`, upload a PDF resume (use a synthetic or anonymised resume for testing), and view the generated portfolio.

To build for production:

```bash
npm run build
```

## API Reference

- `GET /api/health` — Returns `{"status": "ok"}`.
- `GET /api/ready` — Returns `{"status": "ready"}` when `GEMINI_API_KEY` is configured, or `503 NOT_CONFIGURED` otherwise.
- `POST /api/resume` — Accepts `multipart/form-data` with field `file` (PDF, up to 5 MB and 5 pages).

Error responses use a consistent JSON format:

```json
{ "error": { "code": "...", "message": "..." } }
```

| HTTP Status | Error Code | Meaning |
|---|---|---|
| 400 | `NO_FILE` | Missing file in request |
| 413 | `FILE_TOO_LARGE` | File exceeds 5 MB |
| 415 | `NOT_PDF` | File does not start with `%PDF` |
| 422 | `UNREADABLE_PDF` | Damaged or password-protected PDF |
| 422 | `TOO_MANY_PAGES` | Exceeds 5 pages |
| 422 | `NO_TEXT` | Fewer than 100 extracted characters (e.g., scanned/image PDF) |
| 422 | `NOT_RESUME` | Document is not a resume or lacks a name |
| 429 | `RATE_LIMITED` | Too many upload requests from the same client IP |
| 500 | `NOT_CONFIGURED` | `GEMINI_API_KEY` is missing on the server |
| 502 | `PARSE_FAILED` | Both primary and fallback Gemini models failed |

## Deployment

### Option A: Single-Container Docker (Railway, Render, Fly.io, Cloud Run)

A multi-stage [Dockerfile](Dockerfile) builds the React frontend and serves it directly from FastAPI alongside `/api/*`:

```bash
docker build -t work2hire .
docker run -p 8000:8000 -e GEMINI_API_KEY=your_key_here work2hire
```

### Option B: Split Frontend + Backend (e.g. Vercel + Render/Railway)

1. **Backend:** Deploy `backend/` running `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers` with `GEMINI_API_KEY` and `FRONTEND_ORIGIN` (comma-separated origins allowed, e.g. `https://your-app.vercel.app`).
2. **Frontend:** Deploy `frontend/` (`npm run build`, output `dist/`) with `VITE_API_URL=https://your-backend-domain.com`.

## Approach and Architecture

1. **Client-side pre-checks:** `UploadZone` and `App` validate `.pdf` extension and 5 MB limit before upload and show loading/error states (`role="alert"`).
2. **PDF extraction (`pdf_service.py`):** Validates size, `%PDF` header, page count (max 5), and extracts both visible text and embedded hyperlink URIs via `pdfplumber` (so links behind text like "GitHub" are preserved).
3. **Structured LLM parsing (`llm_service.py`):** Sends extracted text and links to Gemini using `response_json_schema=ResumeProfile.model_json_schema()` at low temperature (`0.1`), with automatic fallback to `GEMINI_FALLBACK_MODEL` if the primary model fails. Prompt instructions treat resume text as untrusted input and forbid inventing missing details.
4. **Post-LLM sanitization (`sanitize.py`):** Verifies that extracted `email`, `phone`, `contact.links`, and `projects[].url` actually appear in the PDF text or hyperlink list, and rejects non-HTTP(S) schemes (such as `javascript:` or `data:`).
5. **Conditional portfolio rendering (`Portfolio.jsx`):** Renders only sections that contain data and hides empty navigation links, keeping layout responsive across mobile and desktop viewports.

## Screenshots

Add screenshots captured from your local run into `screenshots/` before final submission:
- `screenshots/upload.png` — Upload screen
- `screenshots/portfolio-desktop.png` — Generated portfolio on desktop
- `screenshots/portfolio-mobile.png` — Generated portfolio on mobile (`360px`)
- `screenshots/error.png` — Invalid file / error handling state

## Known Limitations

- **Scanned / image-only PDFs:** OCR is not included; PDFs without selectable text return a `NO_TEXT` error.
- **Complex layouts:** Unusual multi-column or heavily graphical layouts may extract text out of reading order.
- **Partial hallucination verification:** `sanitize.py` programmatically verifies emails, phone numbers, and URLs against the PDF source; narrative text fields (such as experience highlights or summaries) rely on schema constraints and prompt rules.
- **API rate limits:** Subject to your Gemini API tier quotas.
