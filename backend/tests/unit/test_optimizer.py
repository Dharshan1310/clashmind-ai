from app.db.models import Clan, Opponent, Player, War
from app.schemas.optimizer import OptimizationRequest
from app.services.optimizer_service import run_war_optimization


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


def test_ortools_optimizer_respects_constraints_and_no_duplicates(db):
    war, players, opponents = _setup_war_fixture(db)
    run = run_war_optimization(db, war.id, OptimizationRequest())

    assert run.solver_used == "ortools_cpsat"
    assert run.status in ("optimal", "feasible")
    assert run.constraints_valid is True

    pairs = [(a.player_id, a.opponent_id) for a in run.assignments]
    assert len(pairs) == len(set(pairs)), "Duplicate (player, opponent) assignments must never occur"

    # ZeroAtk (attacks_available=0) must not be assigned
    zero_id = players[2].id
    assert all(a.player_id != zero_id for a in run.assignments)

    # DoneBase (3 stars already earned) must not be assigned
    done_id = opponents[2].id
    assert all(a.opponent_id != done_id for a in run.assignments)

    # Without historical data, prob_source must honestly be heuristic_estimate
    assert all(a.prob_source == "heuristic_estimate" for a in run.assignments)


def test_deterministic_heuristic_fallback_is_labeled_heuristic(db):
    war, _, _ = _setup_war_fixture(db)
    run = run_war_optimization(db, war.id, OptimizationRequest(prefer_heuristic_fallback=True))
    assert run.solver_used == "deterministic_heuristic"
    assert run.status == "heuristic"
    assert run.constraints_valid is True
    assert len(run.assignments) > 0
