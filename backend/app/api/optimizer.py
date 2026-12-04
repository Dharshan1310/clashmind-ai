from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_leader_or_coleader
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.db.database import get_db
from app.db.models import AttackAssignment, AttackOutcome, OptimizationRun, Opponent, Player, User, War
from app.schemas.optimizer import (
    AssignmentCreateRequest,
    AssignmentResponse,
    AssignmentUpdateRequest,
    OptimizationRequest,
    OptimizationRunResponse,
)
from app.services.optimizer_service import estimate_matchup, run_war_optimization

router = APIRouter(prefix="/api/v1", tags=["War Allocation Optimizer"])


def _enrich_assignment(a: AttackAssignment, db: Session) -> AssignmentResponse:
    player = db.query(Player).filter(Player.id == a.player_id).first()
    opp = db.query(Opponent).filter(Opponent.id == a.opponent_id).first()
    return AssignmentResponse(
        id=a.id,
        war_id=a.war_id,
        optimization_run_id=a.optimization_run_id,
        player_id=a.player_id,
        player_name=player.name if player else None,
        player_th=player.town_hall_level if player else None,
        opponent_id=a.opponent_id,
        opponent_name=opp.name if opp else None,
        opponent_position=opp.map_position if opp else None,
        opponent_th=opp.town_hall_level if opp else None,
        attack_order=a.attack_order,
        expected_stars=a.expected_stars,
        estimated_success_prob=a.estimated_success_prob,
        prob_source=a.prob_source,
        assignment_score=a.assignment_score,
        reasoning=a.reasoning,
        is_manual_override=a.is_manual_override,
        status=a.status,
        created_at=a.created_at,
    )


@router.post("/wars/{war_id}/optimize", response_model=OptimizationRunResponse)
def optimize_war(
    war_id: int,
    payload: OptimizationRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    opt_run = run_war_optimization(db, war_id, payload)
    assignments = (
        db.query(AttackAssignment)
        .filter(AttackAssignment.war_id == war_id)
        .order_by(AttackAssignment.id.asc())
        .all()
    )
    return OptimizationRunResponse(
        id=opt_run.id,
        war_id=opt_run.war_id,
        solver_used=opt_run.solver_used,
        status=opt_run.status,
        objective_mode=opt_run.objective_mode,
        risk_preference=opt_run.risk_preference,
        total_score=opt_run.total_score,
        constraints_valid=opt_run.constraints_valid,
        constraint_notes_json=opt_run.constraint_notes_json,
        unassigned_players_json=opt_run.unassigned_players_json,
        unassigned_targets_json=opt_run.unassigned_targets_json,
        assignments=[_enrich_assignment(a, db) for a in assignments],
        created_at=opt_run.created_at,
    )


@router.get("/wars/{war_id}/optimization-runs", response_model=List[OptimizationRunResponse])
def list_optimization_runs(
    war_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if not db.query(War).filter(War.id == war_id).first():
        raise NotFoundError("War", war_id)
    runs = (
        db.query(OptimizationRun)
        .filter(OptimizationRun.war_id == war_id)
        .order_by(OptimizationRun.id.desc())
        .limit(10)
        .all()
    )
    return [
        OptimizationRunResponse(
            id=r.id,
            war_id=r.war_id,
            solver_used=r.solver_used,
            status=r.status,
            objective_mode=r.objective_mode,
            risk_preference=r.risk_preference,
            total_score=r.total_score,
            constraints_valid=r.constraints_valid,
            constraint_notes_json=r.constraint_notes_json,
            unassigned_players_json=r.unassigned_players_json,
            unassigned_targets_json=r.unassigned_targets_json,
            assignments=[_enrich_assignment(a, db) for a in r.assignments],
            created_at=r.created_at,
        )
        for r in runs
    ]


@router.get("/wars/{war_id}/assignments", response_model=List[AssignmentResponse])
def list_assignments(
    war_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if not db.query(War).filter(War.id == war_id).first():
        raise NotFoundError("War", war_id)
    assignments = (
        db.query(AttackAssignment)
        .filter(AttackAssignment.war_id == war_id)
        .order_by(AttackAssignment.id.asc())
        .all()
    )
    return [_enrich_assignment(a, db) for a in assignments]


@router.post("/wars/{war_id}/assignments", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
def create_manual_assignment(
    war_id: int,
    payload: AssignmentCreateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    war = db.query(War).filter(War.id == war_id).first()
    if not war:
        raise NotFoundError("War", war_id)
    player = db.query(Player).filter(Player.id == payload.player_id, Player.clan_id == war.clan_id).first()
    if not player:
        raise NotFoundError("Player", payload.player_id)
    opp = db.query(Opponent).filter(Opponent.id == payload.opponent_id, Opponent.war_id == war_id).first()
    if not opp:
        raise NotFoundError("Opponent", payload.opponent_id)

    duplicate = (
        db.query(AttackAssignment)
        .filter(
            AttackAssignment.war_id == war_id,
            AttackAssignment.player_id == payload.player_id,
            AttackAssignment.opponent_id == payload.opponent_id,
        )
        .first()
    )
    if duplicate:
        raise ConflictError("Duplicate assignment: this player is already assigned to this target.")

    existing_count = (
        db.query(AttackAssignment)
        .filter(
            AttackAssignment.war_id == war_id,
            AttackAssignment.player_id == payload.player_id,
            AttackAssignment.status != "cancelled",
        )
        .count()
    )
    if existing_count >= min(player.attacks_available, war.attacks_per_member):
        raise ValidationError("Player has reached their maximum available attacks for this war.")

    opp_max_hits = 0 if opp.stars_earned_against >= 3 else (1 if opp.stars_earned_against == 2 else 2)
    opp_existing_count = (
        db.query(AttackAssignment)
        .filter(
            AttackAssignment.war_id == war_id,
            AttackAssignment.opponent_id == payload.opponent_id,
            AttackAssignment.status == "planned",
        )
        .count()
    )
    if opp_existing_count >= opp_max_hits:
        raise ValidationError(
            f"Target #{opp.map_position} ({opp.name}) has reached its maximum planned attack capacity ({opp_max_hits})."
        )

    historical_outcomes = (
        db.query(AttackOutcome)
        .filter(AttackOutcome.player_id == player.id)
        .all()
    )

    exp_stars, prob, prob_src, score, auto_reason = estimate_matchup(
        player=player,
        opponent=opp,
        historical_outcomes=historical_outcomes,
        objective_mode=war.objective,
        risk_preference=war.risk_preference,
        manual_overrides={},
    )
    assignment = AttackAssignment(
        war_id=war_id,
        player_id=player.id,
        opponent_id=opp.id,
        attack_order=payload.attack_order,
        expected_stars=exp_stars,
        estimated_success_prob=prob,
        prob_source=prob_src,
        assignment_score=score,
        reasoning=payload.reasoning or auto_reason,
        is_manual_override=True,
        status="planned",
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return _enrich_assignment(assignment, db)


@router.patch("/assignments/{assignment_id}", response_model=AssignmentResponse)
def update_assignment(
    assignment_id: int,
    payload: AssignmentUpdateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    assignment = db.query(AttackAssignment).filter(AttackAssignment.id == assignment_id).first()
    if not assignment:
        raise NotFoundError("AttackAssignment", assignment_id)

    if assignment.status == "executed" and payload.opponent_id is not None and payload.opponent_id != assignment.opponent_id:
        raise ValidationError("Executed attacks cannot be reassigned to a different target.")

    if payload.opponent_id is not None and payload.opponent_id != assignment.opponent_id:
        opp = (
            db.query(Opponent)
            .filter(Opponent.id == payload.opponent_id, Opponent.war_id == assignment.war_id)
            .first()
        )
        if not opp:
            raise NotFoundError("Opponent", payload.opponent_id)
        opp_max_hits = 0 if opp.stars_earned_against >= 3 else (1 if opp.stars_earned_against == 2 else 2)
        opp_existing_count = (
            db.query(AttackAssignment)
            .filter(
                AttackAssignment.war_id == assignment.war_id,
                AttackAssignment.opponent_id == payload.opponent_id,
                AttackAssignment.status == "planned",
                AttackAssignment.id != assignment.id,
            )
            .count()
        )
        if opp_existing_count >= opp_max_hits:
            raise ValidationError(
                f"Target #{opp.map_position} ({opp.name}) has reached its maximum planned attack capacity ({opp_max_hits})."
            )
        dup = (
            db.query(AttackAssignment)
            .filter(
                AttackAssignment.war_id == assignment.war_id,
                AttackAssignment.player_id == assignment.player_id,
                AttackAssignment.opponent_id == payload.opponent_id,
                AttackAssignment.id != assignment.id,
            )
            .first()
        )
        if dup:
            raise ConflictError("Duplicate assignment: player already assigned to that opponent.")
        assignment.opponent_id = payload.opponent_id
        player = db.query(Player).filter(Player.id == assignment.player_id).first()
        war = db.query(War).filter(War.id == assignment.war_id).first()
        if player and war:
            historical_outcomes = (
                db.query(AttackOutcome)
                .filter(AttackOutcome.player_id == player.id)
                .all()
            )
            exp_stars, prob, prob_src, score, auto_reason = estimate_matchup(
                player=player,
                opponent=opp,
                historical_outcomes=historical_outcomes,
                objective_mode=war.objective,
                risk_preference=war.risk_preference,
                manual_overrides={},
            )
            assignment.expected_stars = exp_stars
            assignment.estimated_success_prob = prob
            assignment.prob_source = prob_src
            assignment.assignment_score = score
            if payload.reasoning is None:
                assignment.reasoning = f"[Manual Override] {auto_reason}"

    if payload.attack_order is not None:
        assignment.attack_order = payload.attack_order
    if payload.status is not None:
        assignment.status = payload.status
    if payload.reasoning is not None:
        assignment.reasoning = payload.reasoning

    assignment.is_manual_override = True
    db.commit()
    db.refresh(assignment)
    return _enrich_assignment(assignment, db)


@router.delete("/assignments/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    assignment = db.query(AttackAssignment).filter(AttackAssignment.id == assignment_id).first()
    if not assignment:
        raise NotFoundError("AttackAssignment", assignment_id)
    db.delete(assignment)
    db.commit()
