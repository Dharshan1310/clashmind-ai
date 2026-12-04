# ClashMind AI

**ClashMind AI** is a full-stack Clash of Clans war-planning and decision-support platform featuring:

1. **Module 1 — War Allocation Optimizer**: Google OR-Tools CP-SAT mathematical optimization engine (with deterministic heuristic fallback) for duplicate-free, constraint-validated attack assignments.
2. **Module 2 — AI War Room**: LangGraph 6-agent orchestration (`War Analysis`, `Opponent Analysis`, `Allocation Recommendation`, `Attack Strategy`, `Performance Evaluation`, and `Strategic Coordinator`) powered by Google Gemini with structured JSON schema validation and explicit data provenance.
3. **Module 3 — Attack Strategy Planner & Analyzer**: Town-Hall-aware strategy planning with manual scouting records, uncertainty/risk reporting, and real historical outcome analytics.

> **Note on Game Compliance**: ClashMind AI is a strategy assistant, not a game bot. It never automates gameplay or fabricates unseen base/historical data.

---

## Architecture & Folder Structure

```text
Clashmind1/
├── .env.example                 # Environment variable template (no secrets committed)
├── .gitignore                   # Excludes .env, venv, node_modules, *.db, dist
├── README.md
├── docs/
│   ├── ARCHITECTURE.md          # System architecture & module boundaries
│   ├── API_CONTRACTS.md         # REST API contracts for Developer 1 & 2
│   └── CONTRIBUTING.md          # Two-developer GitHub workflow & branch rules
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, health check, exception handlers
│   │   ├── core/                # Config, JWT/bcrypt security, secret-redacting logger
│   │   ├── db/                  # SQLAlchemy engine, PRAGMA foreign_keys, 11 ORM models
│   │   ├── schemas/             # Pydantic v2 request/response schemas
│   │   ├── services/            # optimizer_service.py, ai_war_room.py, strategy_service.py
│   │   └── api/                 # auth, wars, optimizer, war_room, strategy, settings
│   └── tests/                   # unit/, integration/, e2e/ pytest suite
└── frontend/
    ├── package.json
    ├── vite.config.ts           # Vite proxy for /api and /health -> 127.0.0.1:8000
    └── src/
        ├── api/client.ts        # Typed fetch client with JWT & error handling
        ├── types/index.ts       # TypeScript interfaces matching backend schemas
        ├── context/AuthContext.tsx
        ├── components/          # Layout, ProvenanceBadge, ConfirmModal
        └── pages/               # Dashboard, Optimizer, WarRoom, Strategy, History, Settings
```

---

## Local Setup & Execution

### 1. Environment Configuration
Copy `.env.example` to `.env` in the project root (or `backend/.env`):
```powershell
Copy-Item .env.example .env
```
Set a secure `JWT_SECRET_KEY` and optionally set `GEMINI_API_KEY` (kept strictly server-side). If `GEMINI_API_KEY` is omitted, all non-AI modules (Optimizer, Strategy Planner, War History, and deterministic War Room metrics) continue to work normally.

### 2. Backend Startup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Health check: `GET http://127.0.0.1:8000/health`  
Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

### 3. Frontend Startup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## Running Tests

### Backend Tests (Unit, Integration, End-to-End)
```powershell
.\backend\.venv\Scripts\pytest.exe backend/tests -v
```

### Frontend Type Check & Production Build
```powershell
cd frontend
npm run build
```

---

## Troubleshooting

- **AI War Room says `GEMINI_API_KEY is not configured`**: Add your Google Gemini API key to `.env` (`GEMINI_API_KEY=...`) and restart uvicorn.
- **Database reset during local dev**: Stop uvicorn and delete `backend/clashmind.db`; it will be recreated automatically on next startup.
- **CORS errors**: Ensure `CORS_ORIGINS` in `.env` includes `http://localhost:5173`.
