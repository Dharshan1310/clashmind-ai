# ClashMind AI — System Architecture

## Layer Separation
1. **Frontend (`frontend/src/`)**: React 19 + TypeScript + Tailwind CSS v4. Consumes FastAPI REST endpoints via `src/api/client.ts` with JWT authentication.
2. **API Layer (`backend/app/api/`)**: FastAPI routers enforcing Pydantic v2 request validation, JWT auth (`deps.py`), and RBAC (`leader` / `co-leader` for mutations).
3. **Domain Services (`backend/app/services/`)**:
   - `optimizer_service.py`: Google OR-Tools CP-SAT integer programming model maximizing expected war stars/win-probability under capacity, TH-gap, and duplicate-prevention constraints, with a deterministic greedy fallback.
   - `ai_war_room.py`: LangGraph `StateGraph` sequentially orchestrating 6 specialized agents (`war_analysis_agent`, `opponent_analysis_agent`, `allocation_recommendation_agent`, `attack_strategy_agent`, `performance_evaluation_agent`, `strategic_coordinator_agent`) using `google-genai` structured JSON output, timeouts, retries, and rate-limit handling.
   - `strategy_service.py`: Evaluates TH/troop/spell compatibility, generates 3-phase plans with explicit risk/uncertainty notes, records actual outcomes, and computes strictly factual analytics.
4. **Persistence (`backend/app/db/`)**: SQLAlchemy 2.0 ORM with 11 relational tables (`users`, `clans`, `players`, `wars`, `opponents`, `base_scouting_records`, `optimization_runs`, `attack_assignments`, `attack_plans`, `attack_outcomes`, `ai_recommendations`) and SQLite `PRAGMA foreign_keys=ON`.
