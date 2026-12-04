from datetime import datetime
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class OptimizationRequest(BaseModel):
    objective_mode: Literal["maximize_stars", "maximize_win_prob", "safe_cleanup"] = "maximize_stars"
    risk_preference: Literal["conservative", "balanced", "aggressive"] = "balanced"
    max_th_gap_up: int = Field(default=2, ge=0, le=5)
    prefer_heuristic_fallback: bool = False
    manual_probability_overrides: Dict[str, float] = Field(
        default_factory=dict,
        description="Optional manual success probability overrides keyed by '<player_id>:<opponent_id>' in [0.05, 0.99]",
    )


class AssignmentResponse(BaseModel):
    id: int
    war_id: int
    optimization_run_id: Optional[int]
    player_id: int
    player_name: Optional[str] = None
    player_th: Optional[int] = None
    opponent_id: int
    opponent_name: Optional[str] = None
    opponent_position: Optional[int] = None
    opponent_th: Optional[int] = None
    attack_order: int
    expected_stars: float
    estimated_success_prob: float
    prob_source: str
    assignment_score: float
    reasoning: str
    is_manual_override: bool
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AssignmentUpdateRequest(BaseModel):
    opponent_id: Optional[int] = Field(default=None, ge=1)
    attack_order: Optional[int] = Field(default=None, ge=1, le=2)
    status: Optional[Literal["planned", "executed", "cancelled"]] = None
    reasoning: Optional[str] = Field(default=None, max_length=500)


class AssignmentCreateRequest(BaseModel):
    player_id: int = Field(..., ge=1)
    opponent_id: int = Field(..., ge=1)
    attack_order: int = Field(default=1, ge=1, le=2)
    reasoning: Optional[str] = Field(default="Manual leader assignment", max_length=500)


class OptimizationRunResponse(BaseModel):
    id: int
    war_id: int
    solver_used: str
    status: str
    objective_mode: str
    risk_preference: str
    total_score: float
    constraints_valid: bool
    constraint_notes_json: List[str]
    unassigned_players_json: List[dict]
    unassigned_targets_json: List[dict]
    assignments: List[AssignmentResponse] = Field(default_factory=list)
    created_at: datetime

    model_config = {"from_attributes": True}
