from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


VALID_WAR_SIZES = (5, 10, 15, 20, 25, 30, 40, 50)


class ClanCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    tag: str = Field(..., min_length=3, max_length=32)
    clan_level: int = Field(default=10, ge=1, le=50)
    description: Optional[str] = Field(default=None, max_length=500)

    @field_validator("tag")
    @classmethod
    def normalize_tag(cls, v: str) -> str:
        v = v.strip().upper()
        if not v.startswith("#"):
            v = f"#{v}"
        return v


class ClanResponse(BaseModel):
    id: int
    name: str
    tag: str
    clan_level: int
    description: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class PlayerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    player_tag: str = Field(..., min_length=3, max_length=32)
    town_hall_level: int = Field(..., ge=1, le=17)
    experience_level: int = Field(default=120, ge=1, le=500)
    hero_strength_score: float = Field(default=60.0, ge=0.0, le=100.0)
    offense_score: float = Field(default=60.0, ge=0.0, le=100.0)
    war_opt_in: bool = True
    attacks_available: int = Field(default=2, ge=0, le=2)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("player_tag")
    @classmethod
    def normalize_tag(cls, v: str) -> str:
        v = v.strip().upper()
        if not v.startswith("#"):
            v = f"#{v}"
        return v


class PlayerUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    town_hall_level: Optional[int] = Field(default=None, ge=1, le=17)
    experience_level: Optional[int] = Field(default=None, ge=1, le=500)
    hero_strength_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    offense_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    war_opt_in: Optional[bool] = None
    attacks_available: Optional[int] = Field(default=None, ge=0, le=2)
    notes: Optional[str] = Field(default=None, max_length=500)


class PlayerResponse(BaseModel):
    id: int
    clan_id: int
    name: str
    player_tag: str
    town_hall_level: int
    experience_level: int
    hero_strength_score: float
    offense_score: float
    war_opt_in: bool
    attacks_available: int
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class BaseScoutingUpsert(BaseModel):
    layout_type: str = Field(default="anti_3_star", max_length=64)
    inferno_modes: str = Field(default="mixed", max_length=64)
    eagle_artillery_exposed: bool = False
    scattershot_exposed: bool = False
    monolith_present: bool = False
    cc_troops_suspected: Optional[str] = Field(default=None, max_length=200)
    key_threats_json: List[str] = Field(default_factory=list)
    weaknesses_json: List[str] = Field(default_factory=list)
    scouting_notes: Optional[str] = Field(default=None, max_length=1000)
    scouted_by: Optional[str] = Field(default=None, max_length=64)


class BaseScoutingResponse(BaseScoutingUpsert):
    id: int
    opponent_id: int
    updated_at: datetime

    model_config = {"from_attributes": True}


class OpponentCreate(BaseModel):
    map_position: int = Field(..., ge=1, le=50)
    name: str = Field(..., min_length=1, max_length=100)
    base_tag: Optional[str] = Field(default=None, max_length=32)
    town_hall_level: int = Field(..., ge=1, le=17)
    defensive_strength: float = Field(default=60.0, ge=0.0, le=100.0)
    difficulty_rating: float = Field(default=60.0, ge=0.0, le=100.0)
    strategic_value: float = Field(default=1.0, ge=0.1, le=5.0)
    stars_earned_against: int = Field(default=0, ge=0, le=3)
    best_destruction_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    notes: Optional[str] = Field(default=None, max_length=500)


class OpponentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    town_hall_level: Optional[int] = Field(default=None, ge=1, le=17)
    defensive_strength: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    difficulty_rating: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    strategic_value: Optional[float] = Field(default=None, ge=0.1, le=5.0)
    stars_earned_against: Optional[int] = Field(default=None, ge=0, le=3)
    best_destruction_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    notes: Optional[str] = Field(default=None, max_length=500)


class OpponentResponse(BaseModel):
    id: int
    war_id: int
    map_position: int
    name: str
    base_tag: Optional[str]
    town_hall_level: int
    defensive_strength: float
    difficulty_rating: float
    strategic_value: float
    stars_earned_against: int
    best_destruction_pct: float
    notes: Optional[str]
    scouting: Optional[BaseScoutingResponse] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class WarCreate(BaseModel):
    clan_id: int = Field(..., ge=1)
    opponent_clan_name: str = Field(..., min_length=2, max_length=100)
    opponent_clan_tag: Optional[str] = Field(default=None, max_length=32)
    war_size: int = Field(default=15)
    attacks_per_member: int = Field(default=2, ge=1, le=2)
    risk_preference: Literal["conservative", "balanced", "aggressive"] = "balanced"
    objective: Literal["maximize_stars", "maximize_win_prob", "safe_cleanup"] = "maximize_stars"

    @field_validator("war_size")
    @classmethod
    def check_war_size(cls, v: int) -> int:
        if v not in VALID_WAR_SIZES:
            raise ValueError(f"war_size must be one of {VALID_WAR_SIZES}")
        return v


class WarUpdate(BaseModel):
    status: Optional[Literal["planning", "active", "completed"]] = None
    risk_preference: Optional[Literal["conservative", "balanced", "aggressive"]] = None
    objective: Optional[Literal["maximize_stars", "maximize_win_prob", "safe_cleanup"]] = None


class WarResponse(BaseModel):
    id: int
    clan_id: int
    opponent_clan_name: str
    opponent_clan_tag: Optional[str]
    war_size: int
    attacks_per_member: int
    status: str
    risk_preference: str
    objective: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WarDetailResponse(WarResponse):
    clan: ClanResponse
    players: List[PlayerResponse] = Field(default_factory=list)
    opponents: List[OpponentResponse] = Field(default_factory=list)
