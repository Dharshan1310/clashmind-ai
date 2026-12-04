from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ProvenanceItem(BaseModel):
    claim: str
    source_type: Literal[
        "verified_game_data",
        "user_provided",
        "calculated_estimate",
        "ai_generated_suggestion",
    ]


class WarAnalysisOutput(BaseModel):
    roster_readiness_score: float = Field(..., ge=0.0, le=100.0)
    remaining_attacks_total: int = Field(..., ge=0)
    key_strengths: List[str] = Field(default_factory=list)
    critical_gaps: List[str] = Field(default_factory=list)
    situation_summary: str


class OpponentThreatItem(BaseModel):
    opponent_position: int
    opponent_name: str
    threat_level: Literal["low", "medium", "high", "critical"]
    key_defenses: List[str] = Field(default_factory=list)
    recommended_approach: str


class OpponentAnalysisOutput(BaseModel):
    top_threats: List[OpponentThreatItem] = Field(default_factory=list)
    scouting_coverage_pct: float = Field(..., ge=0.0, le=100.0)
    unscouted_priority_positions: List[int] = Field(default_factory=list)


class AllocationReviewOutput(BaseModel):
    allocation_assessment: str
    risk_flags: List[str] = Field(default_factory=list)
    suggested_adjustments: List[str] = Field(default_factory=list)


class StrategyGuidanceOutput(BaseModel):
    priority_archetypes: List[str] = Field(default_factory=list)
    spell_and_siege_notes: List[str] = Field(default_factory=list)
    execution_warnings: List[str] = Field(default_factory=list)


class PerformanceEvalOutput(BaseModel):
    recorded_attacks_count: int = Field(..., ge=0)
    average_stars: Optional[float] = None
    average_destruction_pct: Optional[float] = None
    evidence_summary: str
    improvement_actions: List[str] = Field(default_factory=list)


class StrategicCoordinatorOutput(BaseModel):
    executive_brief: str
    immediate_next_actions: List[str] = Field(default_factory=list)
    confidence_note: str
    provenance_items: List[ProvenanceItem] = Field(default_factory=list)


class WarRoomAnalyzeRequest(BaseModel):
    focus_question: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional specific tactical question from the war leader.",
    )


class WarRoomAnalyzeResponse(BaseModel):
    war_id: int
    ai_available: bool
    model_used: str
    status: Literal["completed", "unavailable", "error"]
    error_message: Optional[str] = None
    war_analysis: WarAnalysisOutput
    opponent_analysis: OpponentAnalysisOutput
    allocation_review: AllocationReviewOutput
    strategy_guidance: StrategyGuidanceOutput
    performance_evaluation: PerformanceEvalOutput
    coordinator_summary: StrategicCoordinatorOutput
    created_at: datetime


class AIRecommendationRecordResponse(BaseModel):
    id: int
    war_id: int
    agent_name: str
    recommendation_type: str
    structured_payload_json: dict
    provenance_summary_json: dict
    model_used: str
    status: str
    error_message: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
