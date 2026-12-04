from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_leader_or_coleader
from app.core.config import get_settings
from app.core.exceptions import ConflictError
from app.db.database import get_db
from app.db.models import BaseScoutingRecord, Clan, Opponent, Player, User, War

router = APIRouter(prefix="/api/v1/settings", tags=["Settings & Development"])


@router.get("/status")
def get_system_status(_: User = Depends(get_current_user)):
    settings = get_settings()
    return {
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "ai_provider": "Google Gemini",
        "ai_model": settings.GEMINI_MODEL,
        "ai_configured": settings.ai_configured,
        "ai_timeout_seconds": settings.AI_TIMEOUT_SECONDS,
        "ai_max_retries": settings.AI_MAX_RETRIES,
        "database_backend": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
    }


@router.post("/seed-sample")
def seed_sample_war(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_leader_or_coleader),
):
    """Create clearly labeled sample data for local development and testing."""
    settings = get_settings()
    if settings.APP_ENV == "production":
        raise ConflictError("Sample data seeding is disabled in production.")

    existing = db.query(Clan).filter(Clan.tag == "#SAMPLE01").first()
    if existing:
        existing_war = db.query(War).filter(War.clan_id == existing.id).first()
        return {
            "message": "Sample clan and war already exist.",
            "clan_id": existing.id,
            "war_id": existing_war.id if existing_war else None,
            "sample_data": True,
        }

    clan = Clan(
        name="ClashMind Vanguard [SAMPLE]",
        tag="#SAMPLE01",
        clan_level=16,
        description="Sample development clan for testing optimizer and AI War Room.",
        owner_id=current_user.id,
    )
    db.add(clan)
    db.flush()

    sample_players = [
        ("Ares [Sample]", "#P101", 16, 235, 92.0, 94.0, 2),
        ("Valkyrie [Sample]", "#P102", 16, 220, 86.0, 88.0, 2),
        ("Kael [Sample]", "#P103", 15, 205, 80.0, 82.0, 2),
        ("Nova [Sample]", "#P104", 15, 195, 75.0, 79.0, 2),
        ("Orion [Sample]", "#P105", 14, 175, 68.0, 72.0, 2),
    ]
    for name, tag, th, exp, hero, off, atk in sample_players:
        db.add(
            Player(
                clan_id=clan.id,
                name=name,
                player_tag=tag,
                town_hall_level=th,
                experience_level=exp,
                hero_strength_score=hero,
                offense_score=off,
                war_opt_in=True,
                attacks_available=atk,
                notes="Sample development roster entry",
            )
        )

    war = War(
        clan_id=clan.id,
        opponent_clan_name="Iron Citadel [SAMPLE]",
        opponent_clan_tag="#OPP99",
        war_size=5,
        attacks_per_member=2,
        status="active",
        risk_preference="balanced",
        objective="maximize_stars",
    )
    db.add(war)
    db.flush()

    sample_opponents = [
        (1, "Citadel-1 [Sample]", 16, 91.0, 90.0, 1.5),
        (2, "Citadel-2 [Sample]", 16, 84.0, 82.0, 1.3),
        (3, "Citadel-3 [Sample]", 15, 78.0, 76.0, 1.2),
        (4, "Citadel-4 [Sample]", 15, 72.0, 70.0, 1.1),
        (5, "Citadel-5 [Sample]", 14, 64.0, 62.0, 1.0),
    ]
    for pos, name, th, def_s, diff, val in sample_opponents:
        opp = Opponent(
            war_id=war.id,
            map_position=pos,
            name=name,
            base_tag=f"#OPP{pos}",
            town_hall_level=th,
            defensive_strength=def_s,
            difficulty_rating=diff,
            strategic_value=val,
            notes="Sample enemy base",
        )
        db.add(opp)
        db.flush()
        if pos <= 2:
            db.add(
                BaseScoutingRecord(
                    opponent_id=opp.id,
                    layout_type="anti_3_star",
                    inferno_modes="2 multi, 1 single",
                    eagle_artillery_exposed=False,
                    scattershot_exposed=(pos == 2),
                    monolith_present=(th >= 15),
                    cc_troops_suspected="Ice Golem + Super Minions",
                    key_threats_json=["Monolith core", "Multi-Infernos"],
                    weaknesses_json=["Exposed air defense flank" if pos == 2 else "Queen Charge entry at 6 o'clock"],
                    scouting_notes="Sample manual scouting record.",
                    scouted_by=current_user.username,
                )
            )

    db.commit()
    return {
        "message": "Sample clan, 5-player roster, war, and 5 enemy bases created.",
        "clan_id": clan.id,
        "war_id": war.id,
        "sample_data": True,
    }
