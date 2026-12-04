import pytest

from app.core.exceptions import ValidationError
from app.db.models import AttackAssignment, AttackOutcome, Clan, Opponent, Player, War
from app.schemas.optimizer import OptimizationRequest
from app.services.optimizer_service import (
    CandidateEdge,
    run_war_optimization,
    validate_assignments,
)


def _setup_war_fixture(db):
    clan = Clan(name="Unit Clan", tag="#UNIT01", clan_level=12)
    db.add(clan)
    db.flush()

    p1 = Player(clan_id=clan.id, name="Alpha", player_tag="#A1", town_hall_level=16, hero_strength_score=90, offense_score=92, attacks_available=2)
    p2 = Player(clan_id=clan.id, name="Beta", player_tag="#B2", town_hall_level=15, hero_strength_score=78, offense_score=80, attacks_available=1)
    p3 = Player(clan_id=clan.id, name="ZeroAtk", player_tag="#Z3", town_hall_level=16, hero_strength_score=95, offense_score=95, attacks_available=0)
    db.add_all([p1, p2, p3])

    war = War(clan_id=clan.id, opponent_clan_name="Enemy Unit", war_size=5, attacks_per_member=2)
    db.add(war)
    db.flush()

    o1 = Opponent(war_id=war.id, map_position=1, name="Enemy1", town_hall_level=16, defensive_strength=88, difficulty_rating=86, strategic_value=1.5)
    o2 = Opponent(war_id=war.id, map_position=2, name="Enemy2", town_hall_level=15, defensive_strength=74, difficulty_rating=72, strategic_value=1.2)
    o3 = Opponent(war_id=war.id, map_position=3, name="DoneBase", town_hall_level=14, defensive_strength=60, difficulty_rating=60, strategic_value=1.0, stars_earned_against=3)
    db.add_all([o1, o2, o3])
    db.commit()
    return war, [p1, p2, p3], [o1, o2, o3]


def test_ortools_optimizer_respects_attack_and_target_capacity_and_no_duplicates(db):
    war, players, opponents = _setup_war_fixture(db)
    run = run_war_optimization(db, war.id, OptimizationRequest())

    assert run.solver_used == "ortools_cpsat"
    assert run.status in ("optimal", "feasible")
    assert run.constraints_valid is True

    pairs = [(a.player_id, a.opponent_id) for a in run.assignments]
    assert len(pairs) == len(set(pairs)), "Duplicate (player, opponent) assignments must never occur"

    # Attack capacity: Alpha <= 2, Beta <= 1, ZeroAtk == 0
    alpha_hits = sum(1 for a in run.assignments if a.player_id == players[0].id)
    beta_hits = sum(1 for a in run.assignments if a.player_id == players[1].id)
    zero_hits = sum(1 for a in run.assignments if a.player_id == players[2].id)
    assert alpha_hits <= 2
    assert beta_hits <= 1
    assert zero_hits == 0

    # DoneBase (3 stars already earned) must not be assigned
    assert all(a.opponent_id != opponents[2].id for a in run.assignments)


def test_target_capacity_limit_for_two_star_opponent(db):
    war, players, opponents = _setup_war_fixture(db)
    # Set Enemy2 to 2 stars earned -> max 1 planned attack allowed
    opponents[1].stars_earned_against = 2
    db.commit()

    run = run_war_optimization(db, war.id, OptimizationRequest())
    enemy2_hits = sum(1 for a in run.assignments if a.opponent_id == opponents[1].id)
    assert enemy2_hits <= 1


def test_manual_assignments_preserved_and_subtracted_from_capacity(db):
    war, players, opponents = _setup_war_fixture(db)
    # Alpha (attacks_available=2) manually assigned to Enemy1
    manual = AttackAssignment(
        war_id=war.id,
        player_id=players[0].id,
        opponent_id=opponents[0].id,
        attack_order=1,
        expected_stars=2.5,
        estimated_success_prob=0.85,
        prob_source="manual_override",
        assignment_score=90.0,
        reasoning="Leader manual assignment",
        is_manual_override=True,
        status="planned",
    )
    db.add(manual)
    db.commit()

    run = run_war_optimization(db, war.id, OptimizationRequest())
    all_war_assignments = db.query(AttackAssignment).filter(AttackAssignment.war_id == war.id).all()
    alpha_assignments = [a for a in all_war_assignments if a.player_id == players[0].id]

    # Manual assignment preserved, total for Alpha <= 2, no duplicate (Alpha, Enemy1)
    assert any(a.id == manual.id for a in all_war_assignments)
    assert len(alpha_assignments) <= 2
    pairs = [(a.player_id, a.opponent_id) for a in all_war_assignments]
    assert len(pairs) == len(set(pairs))
    assert run.constraints_valid is True


def test_previously_executed_attacks_preserved_and_not_reassigned(db):
    war, players, opponents = _setup_war_fixture(db)
    executed = AttackAssignment(
        war_id=war.id,
        player_id=players[0].id,
        opponent_id=opponents[0].id,
        attack_order=1,
        expected_stars=2.8,
        estimated_success_prob=0.90,
        prob_source="heuristic_estimate",
        assignment_score=95.0,
        reasoning="Already executed",
        is_manual_override=False,
        status="executed",
    )
    players[0].attacks_available = 1
    db.add(executed)
    db.commit()

    run = run_war_optimization(db, war.id, OptimizationRequest())
    all_war_assignments = db.query(AttackAssignment).filter(AttackAssignment.war_id == war.id).all()
    assert any(a.id == executed.id and a.status == "executed" for a in all_war_assignments)
    # Optimizer must not create a duplicate planned assignment for (Alpha, Enemy1)
    planned_same = [
        a for a in all_war_assignments
        if a.player_id == players[0].id and a.opponent_id == opponents[0].id and a.status == "planned"
    ]
    assert len(planned_same) == 0
    assert run.constraints_valid is True


def test_town_hall_restriction_and_infeasible_matchups(db):
    clan = Clan(name="TH Gap Clan", tag="#THGAP1", clan_level=10)
    db.add(clan)
    db.flush()
    p = Player(clan_id=clan.id, name="LowTH", player_tag="#L1", town_hall_level=10, attacks_available=2)
    db.add(p)
    war = War(clan_id=clan.id, opponent_clan_name="HighTH Enemy", war_size=5, attacks_per_member=2)
    db.add(war)
    db.flush()
    o = Opponent(war_id=war.id, map_position=1, name="MaxTH16", town_hall_level=16)
    db.add(o)
    db.commit()

    # TH16 - TH10 = 6 > max_th_gap_up=2 -> infeasible
    with pytest.raises(ValidationError):
        run_war_optimization(db, war.id, OptimizationRequest(max_th_gap_up=2))


def test_independent_assignment_validation_catches_all_violations(db):
    war, players, opponents = _setup_war_fixture(db)
    p1, p2, _ = players
    o1, o2, _ = opponents

    bad_edges = [
        CandidateEdge(p1, o1, 2.5, 0.8, "heuristic_estimate", 80.0, "ok"),
        CandidateEdge(p1, o1, 2.5, 0.8, "heuristic_estimate", 80.0, "dup"),  # duplicate
        CandidateEdge(p1, o2, 2.5, 0.8, "heuristic_estimate", 80.0, "cap"),  # p1 has 3 > cap 2
    ]
    valid, notes = validate_assignments(
        bad_edges,
        player_caps={p1.id: 2, p2.id: 1},
        opp_caps={o1.id: 1, o2.id: 2},
        max_th_gap_up=2,
    )
    assert valid is False
    assert any("Duplicate" in n for n in notes)
    assert any("exceeded available attacks" in n for n in notes)
    assert any("exceeded target capacity" in n for n in notes)


def test_historical_probability_estimation_and_manual_override(db):
    war, players, opponents = _setup_war_fixture(db)
    p1 = players[0]
    o1, o2 = opponents[0], opponents[1]

    # Add 2 historical outcomes for p1 -> should trigger historical_evidence
    db.add_all([
        AttackOutcome(
            war_id=war.id, opponent_id=o1.id, player_id=p1.id,
            planned_strategy="Hybrid", actual_strategy="Hybrid",
            stars_achieved=3, destruction_percentage=100.0,
            outcome_status="three_star", plan_vs_actual_diff="Exact",
        ),
        AttackOutcome(
            war_id=war.id, opponent_id=o2.id, player_id=p1.id,
            planned_strategy="Hybrid", actual_strategy="Hybrid",
            stars_achieved=3, destruction_percentage=100.0,
            outcome_status="three_star", plan_vs_actual_diff="Exact",
        ),
    ])
    db.commit()

    override_key = f"{p1.id}:{o1.id}"
    run = run_war_optimization(
        db,
        war.id,
        OptimizationRequest(manual_probability_overrides={override_key: 0.77}),
    )
    sources = {(a.player_id, a.opponent_id): a.prob_source for a in run.assignments}
    assert sources[(p1.id, o1.id)] == "manual_override"
    assert sources[(p1.id, o2.id)] == "historical_evidence"


def test_deterministic_heuristic_fallback_is_labeled_heuristic(db):
    war, _, _ = _setup_war_fixture(db)
    run = run_war_optimization(db, war.id, OptimizationRequest(prefer_heuristic_fallback=True))
    assert run.solver_used == "deterministic_heuristic"
    assert run.status == "heuristic"
    assert run.constraints_valid is True
    assert len(run.assignments) > 0


def test_empty_roster_and_invalid_probability_override_rejected(db):
    clan = Clan(name="Empty Clan", tag="#EMPTY1", clan_level=5)
    db.add(clan)
    db.flush()
    war = War(clan_id=clan.id, opponent_clan_name="NoPlayers", war_size=5)
    db.add(war)
    db.commit()

    # Empty roster -> ValidationError
    with pytest.raises(ValidationError):
        run_war_optimization(db, war.id, OptimizationRequest())

    # Add player & opponent, test invalid manual_probability_overrides > 1.0
    p = Player(clan_id=clan.id, name="P1", player_tag="#P1", town_hall_level=15, attacks_available=2)
    o = Opponent(war_id=war.id, map_position=1, name="O1", town_hall_level=15)
    db.add_all([p, o])
    db.commit()

    with pytest.raises(ValidationError):
        run_war_optimization(
            db,
            war.id,
            OptimizationRequest(manual_probability_overrides={f"{p.id}:{o.id}": 1.5}),
        )


def test_independent_validator_rejects_th_gap_violation(db):
    war, players, opponents = _setup_war_fixture(db)
    low_p = Player(clan_id=war.clan_id, name="TH10", player_tag="#TH10", town_hall_level=10, attacks_available=2)
    db.add(low_p)
    db.commit()

    bad_edge = CandidateEdge(low_p, opponents[0], 0.5, 0.2, "heuristic_estimate", 10.0, "TH10 vs TH16")
    valid, notes = validate_assignments(
        [bad_edge],
        player_caps={low_p.id: 2},
        opp_caps={opponents[0].id: 2},
        max_th_gap_up=2,
    )
    assert valid is False
    assert any("TH gap violation" in n for n in notes)
