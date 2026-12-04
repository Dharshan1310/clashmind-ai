from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.db.database import get_db
from app.db.models import AttackOutcome, AttackPlan, User, War
from app.schemas.strategy import (
    AttackOutcomeCreateRequest,
    AttackOutcomeResponse,
    AttackPlanCreateRequest,
    AttackPlanResponse,
    PerformanceAnalyticsResponse,
)
from app.services.strategy_service import (
    STRATEGY_CATALOG,
    generate_attack_plan,
    get_performance_analytics,
    record_attack_outcome,
)

router = APIRouter(prefix="/api/v1", tags=["Attack Strategy Planner"])


@router.get("/strategy/catalog")
def get_strategy_catalog(_: User = Depends(get_current_user)):
    return [
        {"name": name, **meta}
        for name, meta in STRATEGY_CATALOG.items()
    ]


@router.post("/wars/{war_id}/strategy/plans", response_model=AttackPlanResponse, status_code=status.HTTP_201_CREATED)
def create_attack_plan(
    war_id: int,
    payload: AttackPlanCreateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return generate_attack_plan(db, war_id, payload)


@router.get("/wars/{war_id}/strategy/plans", response_model=List[AttackPlanResponse])
def list_attack_plans(
    war_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if not db.query(War).filter(War.id == war_id).first():
        raise NotFoundError("War", war_id)
    return (
        db.query(AttackPlan)
        .filter(AttackPlan.war_id == war_id)
        .order_by(AttackPlan.id.desc())
        .all()
    )


@router.post("/wars/{war_id}/strategy/outcomes", response_model=AttackOutcomeResponse, status_code=status.HTTP_201_CREATED)
def create_attack_outcome(
    war_id: int,
    payload: AttackOutcomeCreateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return record_attack_outcome(db, war_id, payload)


@router.get("/wars/{war_id}/strategy/outcomes", response_model=List[AttackOutcomeResponse])
def list_attack_outcomes(
    war_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if not db.query(War).filter(War.id == war_id).first():
        raise NotFoundError("War", war_id)
    return (
        db.query(AttackOutcome)
        .filter(AttackOutcome.war_id == war_id)
        .order_by(AttackOutcome.id.desc())
        .all()
    )


@router.get("/strategy/analytics", response_model=PerformanceAnalyticsResponse)
def read_performance_analytics(
    war_id: Optional[int] = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return get_performance_analytics(db, war_id=war_id)
