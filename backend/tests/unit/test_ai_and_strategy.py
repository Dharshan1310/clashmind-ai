import pytest
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.db.models import Clan, Opponent, Player, War
from app.schemas.ai import WarAnalysisOutput
from app.schemas.strategy import AttackOutcomeCreateRequest, AttackPlanCreateRequest
from app.services.ai_war_room import GeminiStructuredClient, analyze_war_room
from app.services.strategy_service import generate_attack_plan, get_performance_analytics, record_attack_outcome


def test_password_hashing_and_jwt_roundtrip():
    hashed = hash_password("SecretWarPass!99")
    assert hashed != "SecretWarPass!99"
    assert verify_password("SecretWarPass!99", hashed) is True
    assert verify_password("WrongPass", hashed) is False

    token = create_access_token("commander", role="leader")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "commander"
    assert payload["role"] == "leader"


def test_ai_war_room_unconfigured_returns_honest_unavailable(db):
    clan = Clan(name="NoKey Clan", tag="#NOKEY1", clan_level=10)
    db.add(clan)
    db.flush()
    war = War(clan_id=clan.id, opponent_clan_name="TestOpp", war_size=5)
    db.add(war)
    db.commit()

    res = analyze_war_room(db, war.id)
    assert res.ai_available is False
    assert res.status == "unavailable"
    assert "GEMINI_API_KEY" in (res.error_message or "")


def test_ai_war_room_handles_provider_failure_gracefully(db):
    clan = Clan(name="FailAI Clan", tag="#FAILAI", clan_level=10)
    db.add(clan)
    db.flush()
    war = War(clan_id=clan.id, opponent_clan_name="TestOpp", war_size=5)
    db.add(war)
    db.commit()

    class FailingClient(GeminiStructuredClient):
        @property
        def is_available(self) -> bool:
            return True

        def generate_structured(self, system_instruction, user_prompt, schema_cls):
            raise TimeoutError("Simulated Gemini timeout")

    res = analyze_war_room(db, war.id, client_override=FailingClient())
    assert res.ai_available is True
    assert res.status == "error"
    assert "Simulated Gemini timeout" in (res.error_message or "")


def test_ai_schema_validation_rejects_out_of_range():
    with pytest.raises(Exception):
        WarAnalysisOutput(
            roster_readiness_score=150.0,  # invalid > 100
            remaining_attacks_total=5,
            situation_summary="Invalid",
        )


def test_strategy_plan_and_real_outcome_analytics(db):
    clan = Clan(name="Strat Clan", tag="#STRAT1", clan_level=12)
    db.add(clan)
    db.flush()
    p = Player(clan_id=clan.id, name="Attacker1", player_tag="#P1", town_hall_level=15)
    db.add(p)
    war = War(clan_id=clan.id, opponent_clan_name="EnemyStrat", war_size=5)
    db.add(war)
    db.flush()
    opp = Opponent(war_id=war.id, map_position=1, name="Target1", town_hall_level=15)
    db.add(opp)
    db.commit()

    # Before outcomes: analytics must be empty, never fabricated
    empty_stats = get_performance_analytics(db, war_id=war.id)
    assert empty_stats.total_outcomes == 0
    assert empty_stats.avg_stars is None

    plan = generate_attack_plan(
        db,
        war.id,
        AttackPlanCreateRequest(
            opponent_id=opp.id,
            player_id=p.id,
            town_hall_level=15,
            strategy_name="Queen Charge Hybrid",
            available_troops=["Healer", "Hog Rider", "Miner"],
            available_spells=["Rage", "Heal"],
            hero_availability=["Archer Queen", "Grand Warden"],
        ),
    )
    assert len(plan.phases_json) == 3
    assert len(plan.uncertainties_risks_json) >= 1

    outcome = record_attack_outcome(
        db,
        war.id,
        AttackOutcomeCreateRequest(
            opponent_id=opp.id,
            player_id=p.id,
            attack_plan_id=plan.id,
            planned_strategy="Queen Charge Hybrid",
            actual_strategy="Queen Charge Hybrid",
            stars_achieved=3,
            destruction_percentage=100.0,
        ),
    )
    assert outcome.outcome_status == "three_star"

    stats = get_performance_analytics(db, war_id=war.id)
    assert stats.total_outcomes == 1
    assert stats.avg_stars == 3.0
    assert stats.plan_adherence_rate == 100.0
