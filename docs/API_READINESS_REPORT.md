# ClashMind AI — External API & Credential Readiness Report

**Audit Date**: 2026-12-04  
**Scope**: Backend configuration (`backend/app/core/config.py`), `.env.example`, `.gitignore`, `backend/requirements.txt`, `frontend/package.json`, `frontend/vite.config.ts`, and all service integrations.

---

## 1. External API & Service Inventory

| # | Service / Dependency | Purpose | Env Variable(s) | Module | Required / Optional | Where to Obtain Credential | Integrated? | Live Connection Verified? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Google Gemini API** (`google-genai`) | Powers 6-agent War Room synthesis with structured JSON output | `GEMINI_API_KEY`, `GEMINI_MODEL`, `AI_TIMEOUT_SECONDS`, `AI_MAX_RETRIES` | Module 2: AI War Room (`backend/app/services/ai_war_room.py`) | **Optional** (app runs without it; AI synthesis disabled) | Google AI Studio (`https://aistudio.google.com/apikey`) | **Yes** (with timeout, retry, rate-limit, and Pydantic validation) | **No** (`GEMINI_API_KEY` not configured in local environment) |
| 2 | **Database Engine** (SQLite / PostgreSQL via SQLAlchemy) | Persistent storage for 11 relational entities | `DATABASE_URL` | Shared Persistence (`backend/app/db/database.py`) | **Optional** (defaults to `sqlite:///./clashmind.db`) | Local file (SQLite) or PostgreSQL connection string | **Yes** | **Yes** (local SQLite verified via `/health` and persistence tests) |
| 3 | **JWT Auth Signing** (`python-jose` + `bcrypt`) | User authentication and role-based access control | `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | Core Auth (`backend/app/core/security.py`) | **Required in Production** (has dev-only default) | Generate locally (e.g., 64-char random hex string) | **Yes** | **Yes** (verified in auth tests & live endpoints) |
| 4 | **CORS Policy** | Restricts browser origins allowed to call FastAPI | `CORS_ORIGINS` | Backend API (`backend/app/main.py`) | **Optional** (defaults to `http://localhost:5173,http://127.0.0.1:5173`) | Local / deployed frontend origin(s) | **Yes** | **Yes** |
| 5 | **Google OR-Tools** (`ortools`) | CP-SAT integer programming solver for attack allocations | None | Module 1: Optimizer (`backend/app/services/optimizer_service.py`) | **Local In-Process** (no credential) | PyPI (`ortools`) | **Yes** | **Yes** (verified in 8 unit tests + E2E) |
| 6 | **Clash of Clans Official API** | Live clan/war/player sync | N/A | Not used | **Not Integrated** | N/A (manual entry & dev sample seeder used instead) | **No** | **No** |

---

## 2. Environment Variable Classification

### Required Credentials
- **None for local startup**: The application boots and passes `/health` with zero `.env` file present.
- **For Production / Non-Local Deployment**:
  - `JWT_SECRET_KEY` — Must be replaced with a cryptographically random secret (the built-in default `dev-only-insecure-secret-key-replace-in-env-min-32-chars` must not be used in production).

### Optional Credentials
- `GEMINI_API_KEY` — Enables live 6-agent AI War Room analysis via Google Gemini. Without it, `GET /api/v1/wars/{id}/war-room/overview` and `POST /api/v1/wars/{id}/war-room/analyze` honestly return `ai_available: false` (`status: "unavailable"`) alongside verified deterministic database metrics.
- `DATABASE_URL` — Defaults to local SQLite (`sqlite:///./clashmind.db`). Can be set to a PostgreSQL URL if external DB hosting is desired.

### Development-Only / Tuning Variables
- `APP_NAME` (default `"ClashMind AI"`)
- `APP_ENV` (`development` | `test` | `staging` | `production`, default `development`)
- `DEBUG` (default `false`)
- `CORS_ORIGINS` (default `http://localhost:5173,http://127.0.0.1:5173`)
- `GEMINI_MODEL` (default `gemini-2.5-flash`)
- `AI_TIMEOUT_SECONDS` (default `25`)
- `AI_MAX_RETRIES` (default `2`)
- `JWT_ALGORITHM` (default `HS256`)
- `ACCESS_TOKEN_EXPIRE_MINUTES` (default `720`)

### Unused or Obsolete Variables / Dependencies
- **Frontend environment variables**: None (`frontend/` uses relative `/api` and `/health` paths proxied by `vite.config.ts`).
- **Note on `backend/requirements.txt`**: `langchain-google-genai` is listed as an installed dependency, while `ai_war_room.py` uses `google-genai` (`genai.Client`) directly for structured JSON schema enforcement.

---

## 3. Security Verification

- **`.env` files**: None present in root, `backend/`, or `frontend/` (`Test-Path` returned `False` for all three).
- **`.gitignore`**: Explicitly excludes `.env`, `.env.local`, `.env.*.local`, `*.pem`, `*.key`, `*.db`, `*.sqlite`, `backend/.venv/`, and `frontend/node_modules/`.
- **Frontend secret exposure**: Verified zero occurrences of `GEMINI_API_KEY`, `AIza...`, `VITE_*`, or `import.meta.env` in `frontend/src/`.
- **Log redaction**: `backend/app/core/logging.py` attaches `SecretRedactingFilter` to redact `AIza...`, `Bearer ...`, and `api_key/secret/password/token` patterns from logs.
- **Placeholder keys**: `.env.example` leaves `GEMINI_API_KEY=` blank and `config.py`'s `ai_configured` property rejects blank, `your-*`, and `changeme` values.

---

## 4. Final Submission Readiness Checklist

| Item | Status | Notes |
| :--- | :--- | :--- |
| **API integration complete** | **Yes** | Google Gemini (`google-genai` + LangGraph), SQLAlchemy DB, and FastAPI REST endpoints are fully integrated. |
| **Credential configured** | **Partial (Local Dev)** | App runs locally without `.env`; `GEMINI_API_KEY` is currently unset and `JWT_SECRET_KEY` uses its dev fallback. |
| **Live connection tested** | **Partial** | Local SQLite DB & FastAPI `/health` verified. **Live Google Gemini API connection has NOT been tested** (no `GEMINI_API_KEY` configured). |
| **Remaining setup required** | **Yes (for AI & Prod)** | 1. Copy `.env.example` to `.env`.<br>2. Set a strong random `JWT_SECRET_KEY`.<br>3. Set `GEMINI_API_KEY` from Google AI Studio and test `POST /api/v1/wars/{id}/war-room/analyze` with a live war. |
