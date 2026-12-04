# ClashMind AI — Implementation Audit Report

**Audit Date**: 2026-12-04  
**Scope**: Complete inspection of Frontend (`frontend/`), Backend (`backend/`), Database (`SQLAlchemy` / `SQLite`), REST APIs, Optimizer (`OR-Tools`), AI War Room (`LangGraph` + `Gemini`), Strategy Planner, Tests, and Documentation.

---

## Classification Legend
- **Implemented**: Built end-to-end (backend service, DB persistence, API endpoint, frontend UI) and verified.
- **Partially Implemented**: Core functionality works, but specific edge cases, UI controls, or secondary workflows are incomplete.
- **Missing**: Not yet implemented.
- **Unverified**: Implemented in code, but requires external credentials/runtime not available in the test environment (e.g., live `GEMINI_API_KEY`).

---

## Module 1 — War Allocation Optimizer

| Capability | Status | Details |
| :--- | :--- | :--- |
| Clan & Player roster CRUD (TH, XP, hero/offense scores, attacks) | **Implemented** | `backend/app/api/wars.py`, `DashboardPage.tsx` |
| Enemy base & scouting CRUD | **Implemented** | `POST/GET/PATCH/DELETE /api/v1/wars/{id}/opponents`, `PUT /api/v1/opponents/{id}/scouting` |
| Google OR-Tools CP-SAT optimization solver | **Implemented** | `backend/app/services/optimizer_service.py` (`_solve_with_ortools`) |
| Deterministic greedy heuristic fallback | **Implemented** | `_solve_deterministic_heuristic`, labeled `deterministic_heuristic` / `heuristic` |
| Attack capacity & target capacity constraints | **Implemented** | Enforced in CP-SAT, heuristic, and `validate_assignments` |
| Duplicate assignment prevention | **Implemented** | DB unique constraint `uq_war_player_opponent_assignment`, API `409 Conflict`, solver & validator checks |
| Manual override & executed attack preservation | **Implemented** | Fixed during audit: preserved assignments now subtract from remaining player/target capacities and prevent `attack_order` collisions |
| Historical probability estimation | **Implemented** | Uses `historical_evidence` when $\ge 2$ outcomes exist for player; otherwise `heuristic_estimate` or `manual_override` |
| Manual assignment creation UI | **Partially Implemented** | Backend `POST /api/v1/wars/{id}/assignments` exists; frontend `OptimizerPage.tsx` supports overriding existing assignments and deleting them, but lacks a dedicated "Add Manual Assignment" form |
| Scouting editor UI in Dashboard | **Partially Implemented** | Backend `PUT /api/v1/opponents/{id}/scouting` exists; Dashboard shows scouting status (`Yes`/`No`) and Strategy Planner accepts manual notes, but Dashboard lacks an inline scouting edit modal |

**Working API Endpoints**: `POST /api/v1/wars/{war_id}/optimize`, `GET /api/v1/wars/{war_id}/optimization-runs`, `GET /api/v1/wars/{war_id}/assignments`, `POST /api/v1/wars/{war_id}/assignments`, `PATCH /api/v1/assignments/{assignment_id}`, `DELETE /api/v1/assignments/{assignment_id}`.

**Database Integration**: `optimization_runs`, `attack_assignments`, `players`, `opponents`, `attack_outcomes`.

**Existing Tests**: `backend/tests/unit/test_optimizer.py` (8 unit tests covering capacity, target limits, duplicates, manual overrides, executed attacks, TH gap, infeasible matchups, independent validation, historical probability, and heuristic fallback).

---

## Module 2 — AI War Room

| Capability | Status | Details |
| :--- | :--- | :--- |
| War overview metrics (stars, attacks remaining, scouting %) | **Implemented** | `GET /api/v1/wars/{war_id}/war-room/overview`, `WarRoomPage.tsx` |
| LangGraph 6-agent sequential orchestration | **Implemented** | `war_analysis_agent` $\rightarrow$ `opponent_analysis_agent` $\rightarrow$ `allocation_recommendation_agent` $\rightarrow$ `attack_strategy_agent` $\rightarrow$ `performance_evaluation_agent` $\rightarrow$ `strategic_coordinator_agent` |
| Gemini structured JSON output + Pydantic validation | **Unverified (Live)** | Implemented via `GeminiStructuredClient` (`google-genai`); live Gemini API call unverified without `GEMINI_API_KEY` |
| Timeout, retry, rate-limit & failure handling | **Implemented** | Tested via `FailingClient` stub in `test_ai_war_room_handles_provider_failure_gracefully` |
| Unconfigured API key graceful degradation | **Implemented** | Returns `ai_available: false`, `status: "unavailable"`, and factual DB baseline metrics |
| Data provenance tagging | **Implemented** | `ProvenanceItem` (`verified_game_data`, `user_provided`, `calculated_estimate`, `ai_generated_suggestion`) + `ProvenanceBadge.tsx` |
| Recommendation persistence | **Implemented** | Persisted in `ai_recommendations` table; `GET /api/v1/wars/{war_id}/war-room/recommendations` |
| Recommendation history viewer in UI | **Missing** | Backend `GET .../recommendations` exists, but `WarRoomPage.tsx` currently displays only the latest analysis run |

---

## Module 3 — Attack Strategy Planner & Analyzer

| Capability | Status | Details |
| :--- | :--- | :--- |
| Strategy catalog & TH/troop/spell compatibility check | **Implemented** | `STRATEGY_CATALOG` in `strategy_service.py`, `GET /api/v1/strategy/catalog` |
| Structured 3-phase attack plan generation & persistence | **Implemented** | `POST /api/v1/wars/{war_id}/strategy/plans`, `attack_plans` table |
| Explicit uncertainties, risks & manual scouting input | **Implemented** | `uncertainties_risks_json`, `manual_scouting_notes`, no fake image analysis |
| Attack outcome recording & stat synchronization | **Implemented** | `POST /api/v1/wars/{war_id}/strategy/outcomes` updates opponent stars/destruction, decrements player attacks, marks assignment `executed` |
| Plan-vs-actual diff & historical analytics | **Implemented** | `GET /api/v1/strategy/analytics` computes real averages and strategy breakdown strictly from `attack_outcomes` |
| War History & Analytics UI | **Implemented** | `WarHistoryPage.tsx` |

---

## Bugs & Limitations Identified During Audit

1. **[FIXED] Optimizer capacity & duplicate leak with manual/executed assignments**: `run_war_optimization` previously did not subtract preserved manual/executed assignments from player/target capacities before solving, and `validate_assignments` did not verify target capacity or TH gap. Fixed in `backend/app/services/optimizer_service.py`.
2. **[LIMITATION] Live Gemini 6-agent execution unverified**: No `GEMINI_API_KEY` is configured in the local `.env`, so live Gemini API calls remain unverified.
3. **[LIMITATION] Uncommitted git state**: All files are currently staged/untracked on `main` with no initial commit yet.
4. **[LIMITATION] Minor UI gaps**: Dashboard lacks an inline base-scouting modal; Optimizer UI lacks a standalone "Add Manual Assignment" form; War Room UI does not list past `AIRecommendation` records.
