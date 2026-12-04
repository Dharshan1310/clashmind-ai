# Developer Contribution Guide (Two-Developer Workflow)

## Roles
- **Developer 1 (`feature/ai-backend`)**: AI backend, Gemini integration, LangGraph 6-agent orchestration, strategy analysis.
- **Developer 2 (`feature/frontend-optimizer`)**: Frontend dashboard, War Allocation Optimizer UI, optimization integration, evaluation interface.

## Branching & Integration Rules
1. Integration branch is `develop`. Never push directly to `main`.
2. Pull the latest `develop` before starting work on personal feature branches.
3. Never force-push or reset shared branches.
4. Coordinate changes to shared schemas (`backend/app/schemas/` and `frontend/src/types/index.ts`) via Pull Requests.
5. Run `pytest` and `npm run build` after merging `develop` into your branch.
