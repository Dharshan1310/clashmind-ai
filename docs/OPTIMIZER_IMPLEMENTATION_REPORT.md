# Phase 1 — War Allocation Optimizer Implementation Report

**Date**: 2026-12-04  
**Module**: Module 1 — War Allocation Optimizer (`backend/app/services/optimizer_service.py`, `backend/app/api/optimizer.py`, `frontend/src/pages/OptimizerPage.tsx`)

---

## 1. Changes Made

### Backend Optimizer & Validation (`backend/app/services/optimizer_service.py`)
- **Manual Probability Override Validation**: Rejects `manual_probability_overrides` values outside `[0.0, 1.0]` with `ValidationError` (HTTP `422`) instead of silently clamping.
- **Preserved Manual & Executed Assignments**: Before building candidate edges, queries `is_manual_override=True` and `status="executed"` assignments, subtracts their planned counts from `player_caps` and `opp_caps`, excludes `preserved_pairs`, and continues `attack_order` from `preserved_player_order`.
- **Hard Independent Validation Gate**: `validate_assignments()` independently verifies duplicate pairs (including against `preserved_pairs`), player attack capacities (`player_caps`), opponent target capacities (`opp_caps`), and Town Hall gap (`max_th_gap_up`). If `constraints_valid` is `False`, `run_war_optimization()` raises `ValidationError` instead of persisting invalid results.

### Optimizer API Routes (`backend/app/api/optimizer.py`)
- **Target Capacity Enforcement on Manual Creation (`POST /api/v1/wars/{war_id}/assignments`)**: Rejects assigning to a 3-starred target or a target already at its `opp_max_hits` capacity (`1` for 2-star, `2` for <2-star) with `422`.
- **Executed Attack Protection & Target Capacity on Override (`PATCH /api/v1/assignments/{assignment_id}`)**: Prevents reassigning `status == "executed"` attacks to a different target (`422`), checks target capacity on the new opponent, and loads actual `AttackOutcome` history for the player when recalculating score/probability.

### Frontend UI (`frontend/src/pages/OptimizerPage.tsx`)
- Added **Add Manual Assignment** form (`POST /api/v1/wars/{war_id}/assignments`).
- Added **Use deterministic heuristic fallback** toggle (`prefer_heuristic_fallback`).
- Added dedicated **Unassigned Players** and **Unassigned Targets** detail panels.
- Disabled target-override dropdown on `executed` assignments and surfaced `constraint_notes_json`.

---

## 2. Files Modified

- `backend/app/services/optimizer_service.py`
- `backend/app/api/optimizer.py`
- `frontend/src/pages/OptimizerPage.tsx`
- `backend/tests/unit/test_optimizer.py`
- `backend/tests/integration/test_api_and_persistence.py`
- `docs/OPTIMIZER_IMPLEMENTATION_REPORT.md` (created)

---

## 3. Tests Executed & Results

- **Backend Pytest Suite** (`.\backend\.venv\Scripts\pytest.exe backend/tests -v`):
  - **19 passed** in `15.34s` (0 failed).
  - Covers: OR-Tools capacity & target limits, 2-star target limit, manual assignment preservation, executed attack preservation, Town Hall gap & infeasible matchups, independent validator checks (duplicates, player cap, target cap, TH gap), historical probability estimation & manual overrides, heuristic fallback, empty roster, invalid probability overrides, and API executed/target-capacity guards.
- **Frontend TypeScript Check & Production Build** (`cd frontend; npm run build`):
  - **Passed** in `6.72s` (`tsc -b && vite build` — 0 TypeScript errors; built `dist/index.html`, CSS, and JS bundles).

---

## 4. Remaining Limitations & Known Issues

- If 100% of remaining player or target capacity is already consumed by manual overrides, `run_war_optimization()` raises `ValidationError` ("No feasible player-to-target matchups satisfy the configured constraints and remaining capacities") rather than creating a zero-assignment `OptimizationRun`.
- Live browser E2E automation (Playwright/Cypress) was not run against `OptimizerPage.tsx`; frontend verification is via `tsc -b` type checking and Vite production build.
