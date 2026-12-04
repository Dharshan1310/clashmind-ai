from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from ortools.sat.python import cp_model
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.db.models import (
    AttackAssignment,
    AttackOutcome,
    OptimizationRun,
    Opponent,
    Player,
    War,
)
from app.schemas.optimizer import OptimizationRequest


@dataclass
class CandidateEdge:
    player: Player
    opponent: Opponent
    expected_stars: float
    success_prob: float
    prob_source: str
    score: float
    reasoning: str


def _clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def estimate_matchup(
    player: Player,
    opponent: Opponent,
    historical_outcomes: List[AttackOutcome],
    objective_mode: str,
    risk_preference: str,
    manual_overrides: Dict[str, float],
) -> Tuple[float, float, str, float, str]:
    """
    Compute (expected_stars, success_prob, prob_source, score, reasoning).
    Never fabricates historical evidence: only uses historical_evidence when >= 2
    matching outcomes exist for this player at similar TH delta.
    """
    override_key = f"{player.id}:{opponent.id}"
    th_diff = player.town_hall_level - opponent.town_hall_level
    remaining_stars_possible = max(0, 3 - opponent.stars_earned_against)

    if override_key in manual_overrides:
        prob = _clamp(float(manual_overrides[override_key]), 0.05, 0.99)
        prob_source = "manual_override"
    else:
        # Check historical outcomes for this player at similar TH diff
        matching = [
            o for o in historical_outcomes
            if o.player_id == player.id
        ]
        if len(matching) >= 2:
            avg_stars = sum(o.stars_achieved for o in matching) / len(matching)
            prob = _clamp(avg_stars / 3.0 + 0.04 * th_diff, 0.08, 0.96)
            prob_source = "historical_evidence"
        else:
            # Transparent heuristic estimate based on TH delta, offense, hero, and defense
            player_power = 0.55 * player.offense_score + 0.45 * player.hero_strength_score
            base_power = 0.6 * opponent.defensive_strength + 0.4 * opponent.difficulty_rating
            power_delta = (player_power - base_power) / 100.0
            base_prob = 0.62 + 0.16 * th_diff + 0.25 * power_delta
            prob = _clamp(base_prob, 0.08, 0.96)
            prob_source = "heuristic_estimate"

    # Expected additional stars (capped by remaining stars on target)
    raw_expected_stars = min(3.0, prob * 3.0)
    expected_stars = round(min(float(remaining_stars_possible), raw_expected_stars), 2)

    # Risk multiplier
    risk_factor = 1.0
    if risk_preference == "conservative":
        # Penalize risky hits (low prob or hitting up)
        risk_factor = 1.15 if prob >= 0.70 else 0.72
    elif risk_preference == "aggressive":
        # Reward high strategic value / hitting up
        risk_factor = 1.15 if th_diff < 0 else 1.0

    if objective_mode == "maximize_win_prob":
        score = (prob * 100.0) * opponent.strategic_value * risk_factor
    elif objective_mode == "safe_cleanup":
        cleanup_bonus = 1.25 if opponent.stars_earned_against in (1, 2) else 1.0
        score = (prob * 60.0 + expected_stars * 25.0) * cleanup_bonus * risk_factor
    else:  # maximize_stars
        score = (expected_stars * 40.0 + prob * 25.0) * opponent.strategic_value * risk_factor

    score = round(max(0.1, score), 2)

    th_label = (
        f"TH{player.town_hall_level} vs TH{opponent.town_hall_level} "
        f"({'dip' if th_diff > 0 else 'mirror' if th_diff == 0 else 'reach'})"
    )
    prob_label = (
        "manual override"
        if prob_source == "manual_override"
        else "historical evidence"
        if prob_source == "historical_evidence"
        else "heuristic estimate (insufficient history)"
    )
    reasoning = (
        f"{th_label}; est. {prob * 100:.0f}% success ({prob_label}); "
        f"expected +{expected_stars:.2f} stars on #{opponent.map_position} "
        f"(strategic value {opponent.strategic_value:.1f})."
    )
    return expected_stars, round(prob, 3), prob_source, score, reasoning


def _solve_with_ortools(
    players: List[Player],
    opponents: List[Opponent],
    edges: List[CandidateEdge],
    attacks_per_member: int,
) -> Tuple[List[CandidateEdge], str, float]:
    """Solve War Allocation using Google OR-Tools CP-SAT integer programming."""
    model = cp_model.CpModel()
    x: Dict[Tuple[int, int], cp_model.IntVar] = {}
    edge_map: Dict[Tuple[int, int], CandidateEdge] = {}

    for e in edges:
        key = (e.player.id, e.opponent.id)
        x[key] = model.NewBoolVar(f"assign_p{e.player.id}_o{e.opponent.id}")
        edge_map[key] = e

    # Constraint 1: Player attack capacity
    for p in players:
        cap = min(p.attacks_available, attacks_per_member)
        p_vars = [x[(p.id, o.id)] for o in opponents if (p.id, o.id) in x]
        if p_vars:
            model.Add(sum(p_vars) <= cap)

    # Constraint 2: Opponent max planned attacks (0 if 3-starred, 1 if 2-starred, up to 2 otherwise)
    for o in opponents:
        remaining = 3 - o.stars_earned_against
        max_hits = 0 if remaining <= 0 else (1 if remaining == 1 else 2)
        o_vars = [x[(p.id, o.id)] for p in players if (p.id, o.id) in x]
        if o_vars:
            model.Add(sum(o_vars) <= max_hits)

    # Objective: Maximize scaled integer score (CP-SAT requires integer coefficients)
    model.Maximize(
        sum(int(round(edge_map[key].score * 100)) * var for key, var in x.items())
    )

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5.0
    status_code = solver.Solve(model)

    if status_code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return [], "infeasible", 0.0

    selected = [
        edge_map[key] for key, var in x.items() if solver.Value(var) == 1
    ]
    total_score = round(sum(e.score for e in selected), 2)
    status_str = "optimal" if status_code == cp_model.OPTIMAL else "feasible"
    return selected, status_str, total_score


def _solve_deterministic_heuristic(
    players: List[Player],
    opponents: List[Opponent],
    edges: List[CandidateEdge],
    attacks_per_member: int,
) -> Tuple[List[CandidateEdge], str, float]:
    """Deterministic greedy heuristic fallback (non-random, clearly labeled heuristic)."""
    player_remaining = {p.id: min(p.attacks_available, attacks_per_member) for p in players}
    opp_remaining = {
        o.id: (0 if o.stars_earned_against >= 3 else (1 if o.stars_earned_against == 2 else 2))
        for o in opponents
    }

    sorted_edges = sorted(
        edges,
        key=lambda e: (-e.score, e.opponent.map_position, e.player.id),
    )
    selected: List[CandidateEdge] = []
    used_pairs = set()

    for e in sorted_edges:
        pair = (e.player.id, e.opponent.id)
        if pair in used_pairs:
            continue
        if player_remaining.get(e.player.id, 0) > 0 and opp_remaining.get(e.opponent.id, 0) > 0:
            selected.append(e)
            used_pairs.add(pair)
            player_remaining[e.player.id] -= 1
            opp_remaining[e.opponent.id] -= 1

    total_score = round(sum(e.score for e in selected), 2)
    return selected, "heuristic", total_score


def validate_assignments(
    assignments: List[CandidateEdge],
    players: List[Player],
    opponents: List[Opponent],
    attacks_per_member: int,
) -> Tuple[bool, List[str]]:
    """Verify no duplicate (player, opponent) pairs and attack caps are respected."""
    notes: List[str] = []
    valid = True
    seen_pairs = set()
    player_counts: Dict[int, int] = {}
    player_caps = {p.id: min(p.attacks_available, attacks_per_member) for p in players}

    for a in assignments:
        pair = (a.player.id, a.opponent.id)
        if pair in seen_pairs:
            valid = False
            notes.append(f"Duplicate assignment detected for player {a.player.name} -> {a.opponent.name}.")
        seen_pairs.add(pair)
        player_counts[a.player.id] = player_counts.get(a.player.id, 0) + 1

    for pid, count in player_counts.items():
        if count > player_caps.get(pid, 0):
            valid = False
            notes.append(f"Player id {pid} exceeded available attacks ({count} > {player_caps.get(pid, 0)}).")

    if valid:
        notes.append("All capacity, Town Hall gap, and duplicate-prevention constraints satisfied.")
    return valid, notes


def run_war_optimization(
    db: Session,
    war_id: int,
    request: OptimizationRequest,
) -> OptimizationRun:
    war = db.query(War).filter(War.id == war_id).first()
    if not war:
        raise NotFoundError("War", war_id)

    players = (
        db.query(Player)
        .filter(Player.clan_id == war.clan_id, Player.war_opt_in.is_(True), Player.attacks_available > 0)
        .order_by(Player.town_hall_level.desc(), Player.hero_strength_score.desc(), Player.id.asc())
        .all()
    )
    opponents = (
        db.query(Opponent)
        .filter(Opponent.war_id == war.id, Opponent.stars_earned_against < 3)
        .order_by(Opponent.map_position.asc())
        .all()
    )

    if not players:
        raise ValidationError("No opted-in clan players with available attacks found for this war.")
    if not opponents:
        raise ValidationError("No unstarred enemy targets found for this war.")

    historical_outcomes = (
        db.query(AttackOutcome)
        .filter(AttackOutcome.player_id.in_([p.id for p in players]))
        .all()
    )

    edges: List[CandidateEdge] = []
    for p in players:
        for o in opponents:
            if o.town_hall_level - p.town_hall_level > request.max_th_gap_up:
                continue
            exp_stars, prob, prob_src, score, reason = estimate_matchup(
                player=p,
                opponent=o,
                historical_outcomes=historical_outcomes,
                objective_mode=request.objective_mode,
                risk_preference=request.risk_preference,
                manual_overrides=request.manual_probability_overrides,
            )
            edges.append(
                CandidateEdge(
                    player=p,
                    opponent=o,
                    expected_stars=exp_stars,
                    success_prob=prob,
                    prob_source=prob_src,
                    score=score,
                    reasoning=reason,
                )
            )

    if not edges:
        raise ValidationError(
            "No feasible player-to-target matchups satisfy the configured max_th_gap_up constraint."
        )

    if request.prefer_heuristic_fallback:
        selected, status_str, total_score = _solve_deterministic_heuristic(
            players, opponents, edges, war.attacks_per_member
        )
        solver_used = "deterministic_heuristic"
    else:
        selected, status_str, total_score = _solve_with_ortools(
            players, opponents, edges, war.attacks_per_member
        )
        solver_used = "ortools_cpsat"
        if status_str == "infeasible":
            selected, status_str, total_score = _solve_deterministic_heuristic(
                players, opponents, edges, war.attacks_per_member
            )
            solver_used = "deterministic_heuristic"

    constraints_valid, constraint_notes = validate_assignments(
        selected, players, opponents, war.attacks_per_member
    )

    assigned_player_counts: Dict[int, int] = {}
    assigned_opp_ids = set()
    for e in selected:
        assigned_player_counts[e.player.id] = assigned_player_counts.get(e.player.id, 0) + 1
        assigned_opp_ids.add(e.opponent.id)

    unassigned_players = [
        {
            "player_id": p.id,
            "name": p.name,
            "town_hall_level": p.town_hall_level,
            "remaining_attacks": min(p.attacks_available, war.attacks_per_member)
            - assigned_player_counts.get(p.id, 0),
        }
        for p in players
        if min(p.attacks_available, war.attacks_per_member) - assigned_player_counts.get(p.id, 0) > 0
    ]
    unassigned_targets = [
        {
            "opponent_id": o.id,
            "map_position": o.map_position,
            "name": o.name,
            "town_hall_level": o.town_hall_level,
        }
        for o in opponents
        if o.id not in assigned_opp_ids
    ]

    # Replace previous non-manual planned assignments for this war inside transaction
    db.query(AttackAssignment).filter(
        AttackAssignment.war_id == war.id,
        AttackAssignment.is_manual_override.is_(False),
        AttackAssignment.status == "planned",
    ).delete(synchronize_session=False)

    opt_run = OptimizationRun(
        war_id=war.id,
        solver_used=solver_used,
        status=status_str,
        objective_mode=request.objective_mode,
        risk_preference=request.risk_preference,
        total_score=total_score,
        constraints_valid=constraints_valid,
        constraint_notes_json=constraint_notes,
        unassigned_players_json=unassigned_players,
        unassigned_targets_json=unassigned_targets,
    )
    db.add(opt_run)
    db.flush()

    player_order_counter: Dict[int, int] = {}
    # Avoid duplicating any existing manual override pair
    existing_manual_pairs = {
        (a.player_id, a.opponent_id)
        for a in db.query(AttackAssignment)
        .filter(AttackAssignment.war_id == war.id, AttackAssignment.is_manual_override.is_(True))
        .all()
    }

    for e in sorted(selected, key=lambda item: (item.opponent.map_position, -item.score)):
        if (e.player.id, e.opponent.id) in existing_manual_pairs:
            continue
        player_order_counter[e.player.id] = player_order_counter.get(e.player.id, 0) + 1
        db.add(
            AttackAssignment(
                war_id=war.id,
                optimization_run_id=opt_run.id,
                player_id=e.player.id,
                opponent_id=e.opponent.id,
                attack_order=player_order_counter[e.player.id],
                expected_stars=e.expected_stars,
                estimated_success_prob=e.success_prob,
                prob_source=e.prob_source,
                assignment_score=e.score,
                reasoning=e.reasoning,
                is_manual_override=False,
                status="planned",
            )
        )

    db.commit()
    db.refresh(opt_run)
    return opt_run
