# API Contracts

All endpoints are prefixed with `/api/v1` (except `/health`). Authenticated endpoints require `Authorization: Bearer <token>`.

## Authentication
- `POST /api/v1/auth/register` -> `TokenResponse`
- `POST /api/v1/auth/login` -> `TokenResponse`
- `GET /api/v1/auth/me` -> `UserResponse`

## Clans, Roster & Wars
- `POST /api/v1/clans`, `GET /api/v1/clans`
- `POST /api/v1/clans/{clan_id}/players`, `GET /api/v1/clans/{clan_id}/players`, `PATCH /api/v1/players/{player_id}`, `DELETE /api/v1/players/{player_id}`
- `POST /api/v1/wars`, `GET /api/v1/wars`, `GET /api/v1/wars/{war_id}`, `PATCH /api/v1/wars/{war_id}`, `DELETE /api/v1/wars/{war_id}`
- `POST /api/v1/wars/{war_id}/opponents`, `GET /api/v1/wars/{war_id}/opponents`, `PATCH /api/v1/opponents/{opponent_id}`, `DELETE /api/v1/opponents/{opponent_id}`
- `PUT /api/v1/opponents/{opponent_id}/scouting`

## Module 1: War Allocation Optimizer
- `POST /api/v1/wars/{war_id}/optimize` -> `OptimizationRunResponse`
- `GET /api/v1/wars/{war_id}/optimization-runs` -> `List[OptimizationRunResponse]`
- `GET /api/v1/wars/{war_id}/assignments` -> `List[AssignmentResponse]`
- `POST /api/v1/wars/{war_id}/assignments` -> `AssignmentResponse`
- `PATCH /api/v1/assignments/{assignment_id}` -> `AssignmentResponse`
- `DELETE /api/v1/assignments/{assignment_id}`

## Module 2: AI War Room
- `GET /api/v1/wars/{war_id}/war-room/overview`
- `POST /api/v1/wars/{war_id}/war-room/analyze` -> `WarRoomAnalyzeResponse`
- `GET /api/v1/wars/{war_id}/war-room/recommendations` -> `List[AIRecommendationRecordResponse]`

## Module 3: Attack Strategy Planner & Analyzer
- `GET /api/v1/strategy/catalog`
- `POST /api/v1/wars/{war_id}/strategy/plans` -> `AttackPlanResponse`
- `GET /api/v1/wars/{war_id}/strategy/plans` -> `List[AttackPlanResponse]`
- `POST /api/v1/wars/{war_id}/strategy/outcomes` -> `AttackOutcomeResponse`
- `GET /api/v1/wars/{war_id}/strategy/outcomes` -> `List[AttackOutcomeResponse]`
- `GET /api/v1/strategy/analytics?war_id=` -> `PerformanceAnalyticsResponse`
