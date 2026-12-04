from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.db.database import get_db
from app.db.models import (
    AIRecommendation,
    AttackAssignment,
    AttackOutcome,
    Opponent,
    Player,
    User,
    War,
)
from app.schemas.ai import (
    AIRecommendationRecordResponse,
    WarRoomAnalyzeRequest,
    WarRoomAnalyzeResponse,
)
from app.services.ai_war_room import analyze_war_room

router = APIRouter(prefix="/api/v1", tags=["AI War Room"])


@router.get("/wars/{war_id}/war-room/overview")
def get_war_room_overview(
    war_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    war = db.query(War).filter(War.id == war_id).first()
    if not war:
        raise NotFoundError("War", war_id)

    players = db.query(Player).filter(Player.clan_id == war.clan_id, Player.war_opt_in.is_(True)).all()
    opponents = db.query(Opponent).filter(Opponent.war_id == war_id).order_by(Opponent.map_position.asc()).all()
    assignments = db.query(AttackAssignment).filter(AttackAssignment.war_id == war_id).all()
    outcomes = db.query(AttackOutcome).filter(AttackOutcome.war_id == war_id).all()

    total_attacks_possible = len(players) * war.attacks_per_member
    attacks_remaining = sum(p.attacks_available for p in players)
    stars_earned = sum(o.stars_earned_against for o in opponents)
    max_possible_stars = len(opponents) * 3
    scouted_count = sum(1 for o in opponents if o.scouting is not None)

    settings = get_settings()
    return {
        "war_id": war.id,
        "opponent_clan_name": war.opponent_clan_name,
        "status": war.status,
        "war_size": war.war_size,
        "roster_count": len(players),
        "opponents_count": len(opponents),
        "attacks_remaining": attacks_remaining,
        "total_attacks_possible": total_attacks_possible,
        "stars_earned": stars_earned,
        "max_possible_stars": max_possible_stars,
        "scouting_coverage_pct": round((scouted_count / len(opponents)) * 100.0, 1) if opponents else 0.0,
        "planned_assignments_count": len(assignments),
        "recorded_outcomes_count": len(outcomes),
        "ai_configured": settings.ai_configured,
        "ai_model": settings.GEMINI_MODEL,
    }


@router.post("/wars/{war_id}/war-room/analyze", response_model=WarRoomAnalyzeResponse)
def run_war_room_analysis(
    war_id: int,
    payload: WarRoomAnalyzeRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return analyze_war_room(db, war_id, focus_question=payload.focus_question)


@router.get("/wars/{war_id}/war-room/recommendations", response_model=List[AIRecommendationRecordResponse])
def list_war_room_recommendations(
    war_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if not db.query(War).filter(War.id == war_id).first():
        raise NotFoundError("War", war_id)
    return (
        db.query(AIRecommendation)
        .filter(AIRecommendation.war_id == war_id)
        .order_by(AIRecommendation.id.desc())
        .limit(20)
        .all()
    )
