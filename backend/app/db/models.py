from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="leader", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    clans: Mapped[List["Clan"]] = relationship("Clan", back_populates="owner")


class Clan(Base):
    __tablename__ = "clans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    tag: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    clan_level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    owner_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    owner: Mapped[Optional["User"]] = relationship("User", back_populates="clans")
    players: Mapped[List["Player"]] = relationship("Player", back_populates="clan", cascade="all, delete-orphan")
    wars: Mapped[List["War"]] = relationship("War", back_populates="clan", cascade="all, delete-orphan")


class Player(Base):
    __tablename__ = "players"
    __table_args__ = (
        UniqueConstraint("clan_id", "player_tag", name="uq_clan_player_tag"),
        CheckConstraint("town_hall_level >= 1 AND town_hall_level <= 17", name="ck_player_th_range"),
        CheckConstraint("attacks_available >= 0 AND attacks_available <= 2", name="ck_player_attacks_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    clan_id: Mapped[int] = mapped_column(ForeignKey("clans.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    player_tag: Mapped[str] = mapped_column(String(32), nullable=False)
    town_hall_level: Mapped[int] = mapped_column(Integer, nullable=False)
    experience_level: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    hero_strength_score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    offense_score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    war_opt_in: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    attacks_available: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    clan: Mapped["Clan"] = relationship("Clan", back_populates="players")
    assignments: Mapped[List["AttackAssignment"]] = relationship("AttackAssignment", back_populates="player", cascade="all, delete-orphan")
    attack_plans: Mapped[List["AttackPlan"]] = relationship("AttackPlan", back_populates="player")
    attack_outcomes: Mapped[List["AttackOutcome"]] = relationship("AttackOutcome", back_populates="player")


class War(Base):
    __tablename__ = "wars"
    __table_args__ = (
        CheckConstraint("war_size IN (5, 10, 15, 20, 25, 30, 40, 50)", name="ck_war_size_valid"),
        CheckConstraint("attacks_per_member IN (1, 2)", name="ck_attacks_per_member_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    clan_id: Mapped[int] = mapped_column(ForeignKey("clans.id", ondelete="CASCADE"), nullable=False, index=True)
    opponent_clan_name: Mapped[str] = mapped_column(String(100), nullable=False)
    opponent_clan_tag: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    war_size: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    attacks_per_member: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planning", nullable=False, index=True)
    risk_preference: Mapped[str] = mapped_column(String(32), default="balanced", nullable=False)
    objective: Mapped[str] = mapped_column(String(32), default="maximize_stars", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    clan: Mapped["Clan"] = relationship("Clan", back_populates="wars")
    opponents: Mapped[List["Opponent"]] = relationship("Opponent", back_populates="war", cascade="all, delete-orphan")
    optimization_runs: Mapped[List["OptimizationRun"]] = relationship("OptimizationRun", back_populates="war", cascade="all, delete-orphan")
    assignments: Mapped[List["AttackAssignment"]] = relationship("AttackAssignment", back_populates="war", cascade="all, delete-orphan")
    attack_plans: Mapped[List["AttackPlan"]] = relationship("AttackPlan", back_populates="war", cascade="all, delete-orphan")
    attack_outcomes: Mapped[List["AttackOutcome"]] = relationship("AttackOutcome", back_populates="war", cascade="all, delete-orphan")
    ai_recommendations: Mapped[List["AIRecommendation"]] = relationship("AIRecommendation", back_populates="war", cascade="all, delete-orphan")


class Opponent(Base):
    __tablename__ = "opponents"
    __table_args__ = (
        UniqueConstraint("war_id", "map_position", name="uq_war_opponent_position"),
        CheckConstraint("town_hall_level >= 1 AND town_hall_level <= 17", name="ck_opponent_th_range"),
        CheckConstraint("stars_earned_against >= 0 AND stars_earned_against <= 3", name="ck_opponent_stars_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    war_id: Mapped[int] = mapped_column(ForeignKey("wars.id", ondelete="CASCADE"), nullable=False, index=True)
    map_position: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    base_tag: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    town_hall_level: Mapped[int] = mapped_column(Integer, nullable=False)
    defensive_strength: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    difficulty_rating: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    strategic_value: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    stars_earned_against: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    best_destruction_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    war: Mapped["War"] = relationship("War", back_populates="opponents")
    scouting: Mapped[Optional["BaseScoutingRecord"]] = relationship(
        "BaseScoutingRecord", back_populates="opponent", uselist=False, cascade="all, delete-orphan"
    )
    assignments: Mapped[List["AttackAssignment"]] = relationship("AttackAssignment", back_populates="opponent", cascade="all, delete-orphan")
    attack_plans: Mapped[List["AttackPlan"]] = relationship("AttackPlan", back_populates="opponent", cascade="all, delete-orphan")
    attack_outcomes: Mapped[List["AttackOutcome"]] = relationship("AttackOutcome", back_populates="opponent", cascade="all, delete-orphan")


class BaseScoutingRecord(Base):
    __tablename__ = "base_scouting_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    opponent_id: Mapped[int] = mapped_column(
        ForeignKey("opponents.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    layout_type: Mapped[str] = mapped_column(String(64), default="unknown", nullable=False)
    inferno_modes: Mapped[str] = mapped_column(String(64), default="unknown", nullable=False)
    eagle_artillery_exposed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    scattershot_exposed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    monolith_present: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    cc_troops_suspected: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    key_threats_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    weaknesses_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    scouting_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    scouted_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    opponent: Mapped["Opponent"] = relationship("Opponent", back_populates="scouting")


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    war_id: Mapped[int] = mapped_column(ForeignKey("wars.id", ondelete="CASCADE"), nullable=False, index=True)
    solver_used: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    objective_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    risk_preference: Mapped[str] = mapped_column(String(32), nullable=False)
    total_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    constraints_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    constraint_notes_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    unassigned_players_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    unassigned_targets_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    war: Mapped["War"] = relationship("War", back_populates="optimization_runs")
    assignments: Mapped[List["AttackAssignment"]] = relationship(
        "AttackAssignment", back_populates="optimization_run", cascade="all, delete-orphan"
    )


class AttackAssignment(Base):
    __tablename__ = "attack_assignments"
    __table_args__ = (
        UniqueConstraint("war_id", "player_id", "opponent_id", name="uq_war_player_opponent_assignment"),
        Index("ix_assignment_war_player", "war_id", "player_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    war_id: Mapped[int] = mapped_column(ForeignKey("wars.id", ondelete="CASCADE"), nullable=False, index=True)
    optimization_run_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("optimization_runs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True)
    opponent_id: Mapped[int] = mapped_column(ForeignKey("opponents.id", ondelete="CASCADE"), nullable=False, index=True)
    attack_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    expected_stars: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_success_prob: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    prob_source: Mapped[str] = mapped_column(String(64), default="heuristic_estimate", nullable=False)
    assignment_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    is_manual_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    war: Mapped["War"] = relationship("War", back_populates="assignments")
    optimization_run: Mapped[Optional["OptimizationRun"]] = relationship("OptimizationRun", back_populates="assignments")
    player: Mapped["Player"] = relationship("Player", back_populates="assignments")
    opponent: Mapped["Opponent"] = relationship("Opponent", back_populates="assignments")


class AttackPlan(Base):
    __tablename__ = "attack_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    war_id: Mapped[int] = mapped_column(ForeignKey("wars.id", ondelete="CASCADE"), nullable=False, index=True)
    opponent_id: Mapped[int] = mapped_column(ForeignKey("opponents.id", ondelete="CASCADE"), nullable=False, index=True)
    player_id: Mapped[Optional[int]] = mapped_column(ForeignKey("players.id", ondelete="SET NULL"), nullable=True, index=True)
    strategy_name: Mapped[str] = mapped_column(String(120), nullable=False)
    town_hall_level: Mapped[int] = mapped_column(Integer, nullable=False)
    available_troops_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    available_spells_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    hero_availability_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    scouting_summary: Mapped[str] = mapped_column(Text, nullable=False)
    phases_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    suitability_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    uncertainties_risks_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    data_provenance_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    war: Mapped["War"] = relationship("War", back_populates="attack_plans")
    opponent: Mapped["Opponent"] = relationship("Opponent", back_populates="attack_plans")
    player: Mapped[Optional["Player"]] = relationship("Player", back_populates="attack_plans")
    outcomes: Mapped[List["AttackOutcome"]] = relationship("AttackOutcome", back_populates="attack_plan")


class AttackOutcome(Base):
    __tablename__ = "attack_outcomes"
    __table_args__ = (
        CheckConstraint("stars_achieved >= 0 AND stars_achieved <= 3", name="ck_outcome_stars_range"),
        CheckConstraint("destruction_percentage >= 0.0 AND destruction_percentage <= 100.0", name="ck_outcome_pct_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    war_id: Mapped[int] = mapped_column(ForeignKey("wars.id", ondelete="CASCADE"), nullable=False, index=True)
    opponent_id: Mapped[int] = mapped_column(ForeignKey("opponents.id", ondelete="CASCADE"), nullable=False, index=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True)
    attack_plan_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("attack_plans.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assignment_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("attack_assignments.id", ondelete="SET NULL"), nullable=True, index=True
    )
    planned_strategy: Mapped[str] = mapped_column(String(120), nullable=False)
    actual_strategy: Mapped[str] = mapped_column(String(120), nullable=False)
    stars_achieved: Mapped[int] = mapped_column(Integer, nullable=False)
    destruction_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    outcome_status: Mapped[str] = mapped_column(String(32), nullable=False)
    execution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    plan_vs_actual_diff: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    war: Mapped["War"] = relationship("War", back_populates="attack_outcomes")
    opponent: Mapped["Opponent"] = relationship("Opponent", back_populates="attack_outcomes")
    player: Mapped["Player"] = relationship("Player", back_populates="attack_outcomes")
    attack_plan: Mapped[Optional["AttackPlan"]] = relationship("AttackPlan", back_populates="outcomes")


class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    war_id: Mapped[int] = mapped_column(ForeignKey("wars.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False)
    recommendation_type: Mapped[str] = mapped_column(String(64), nullable=False)
    structured_payload_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    provenance_summary_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    model_used: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    war: Mapped["War"] = relationship("War", back_populates="ai_recommendations")
