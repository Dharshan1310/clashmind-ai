from datetime import datetime
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class AttackPhase(BaseModel):
    phase_number: int = Field(..., ge=1, le=6)
    phase_name: str
    objective: str
    troops_and_spells: List[str] = Field(default_factory=list)
    timing_seconds: str


class AttackPlanCreateRequest(BaseModel):
    opponent_id: int = Field(..., ge=1)
    player_id: Optional[int] = Field(default=None, ge=1)
    town_hall_level: int = Field(..., ge=1, le=17)
    strategy_name: str = Field(..., min_length=2, max_length=120)
    available_troops: List[str] = Field(default_factory=list)
    available_spells: List[str] = Field(default_factory=list)
    hero_availability: List[str] = Field(default_factory=list)
    manual_scouting_notes: Optional[str] = Field(default=None, max_length=1000)


class AttackPlanResponse(BaseModel):
    id: int
    war_id: int
    opponent_id: int
    player_id: Optional[int]
    strategy_name: str
    town_hall_level: int
    available_troops_json: List[str]
    available_spells_json: List[str]
    hero_availability_json: List[str]
    scouting_summary: str
    phases_json: List[dict]
    suitability_explanation: str
    uncertainties_risks_json: List[str]
    data_provenance_json: Dict[str, str]
    created_at: datetime

    model_config = {"from_attributes": True}


class AttackOutcomeCreateRequest(BaseModel):
    opponent_id: int = Field(..., ge=1)
    player_id: int = Field(..., ge=1)
    attack_plan_id: Optional[int] = Field(default=None, ge=1)
    assignment_id: Optional[int] = Field(default=None, ge=1)
    planned_strategy: str = Field(..., min_length=2, max_length=120)
    actual_strategy: str = Field(..., min_length=2, max_length=120)
    stars_achieved: int = Field(..., ge=0, le=3)
    destruction_percentage: float = Field(..., ge=0.0, le=100.0)
    execution_notes: Optional[str] = Field(default=None, max_length=1000)


class AttackOutcomeResponse(BaseModel):
    id: int
    war_id: int
    opponent_id: int
    player_id: int
    attack_plan_id: Optional[int]
    assignment_id: Optional[int]
    planned_strategy: str
    actual_strategy: str
    stars_achieved: int
    destruction_percentage: float
    outcome_status: str
    execution_notes: Optional[str]
    plan_vs_actual_diff: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


class StrategyPerformanceStats(BaseModel):
    strategy_name: str
    attempts: int
    avg_stars: float
    avg_destruction_pct: float
    three_star_rate: float


class PerformanceAnalyticsResponse(BaseModel):
    total_outcomes: int
    avg_stars: Optional[float]
    avg_destruction_pct: Optional[float]
    three_star_count: int
    two_star_count: int
    one_star_count: int
    zero_star_count: int
    plan_adherence_rate: Optional[float]
    strategy_breakdown: List[StrategyPerformanceStats] = Field(default_factory=list)
    data_note: str
