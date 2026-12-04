from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.db.models import (
    AttackAssignment,
    AttackOutcome,
    AttackPlan,
    Opponent,
    Player,
    War,
)
from app.schemas.strategy import (
    AttackOutcomeCreateRequest,
    AttackPlanCreateRequest,
    PerformanceAnalyticsResponse,
    StrategyPerformanceStats,
)


STRATEGY_CATALOG: Dict[str, Dict] = {
    "Queen Charge Hybrid": {
        "min_th": 10,
        "core_troops": ["Healer", "Hog Rider", "Miner"],
        "core_spells": ["Rage", "Heal"],
        "difficulty": "High",
        "best_against": ["multi_inferno", "anti_3_star", "spread_core"],
        "weak_against": ["single_inferno_cluster", "exposed_queen_bait"],
    },
    "Zap Dragon": {
        "min_th": 7,
        "core_troops": ["Dragon", "Balloon"],
        "core_spells": ["Lightning", "Rage"],
        "difficulty": "Low",
        "best_against": ["zap_value_air_defense", "compact_core"],
        "weak_against": ["spread_air_defenses", "single_inferno"],
    },
    "LavaLoon (LaLo)": {
        "min_th": 9,
        "core_troops": ["Lava Hound", "Balloon"],
        "core_spells": ["Haste", "Rage", "Freeze"],
        "difficulty": "High",
        "best_against": ["anti_3_star", "island_base", "predictable_pathing"],
        "weak_against": ["multi_inferno", "high_splash_core"],
    },
    "Root Rider Smash": {
        "min_th": 15,
        "core_troops": ["Root Rider", "Valkyrie", "Apprentice Warden"],
        "core_spells": ["Rage", "Overgrowth", "Freeze"],
        "difficulty": "Medium",
        "best_against": ["compartmentalized", "monolith_core", "multi_inferno"],
        "weak_against": ["ring_base"],
    },
    "Electro Dragon Spam": {
        "min_th": 11,
        "core_troops": ["Electro Dragon", "Balloon"],
        "core_spells": ["Rage", "Freeze"],
        "difficulty": "Low-Medium",
        "best_against": ["compact_core", "chain_value"],
        "weak_against": ["anti_edrag_2_tile_gap", "single_inferno"],
    },
    "Super Archer Blimp Hydra": {
        "min_th": 13,
        "core_troops": ["Dragon", "Dragon Rider", "Balloon"],
        "core_spells": ["Invisibility", "Clone", "Rage"],
        "difficulty": "Medium-High",
        "best_against": ["dense_core", "eagle_and_cc_grouped"],
        "weak_against": ["tornado_trap_core", "poison_tower_core"],
    },
}


def generate_attack_plan(
    db: Session,
    war_id: int,
    req: AttackPlanCreateRequest,
) -> AttackPlan:
    war = db.query(War).filter(War.id == war_id).first()
    if not war:
        raise NotFoundError("War", war_id)

    opponent = (
        db.query(Opponent)
        .filter(Opponent.id == req.opponent_id, Opponent.war_id == war_id)
        .first()
    )
    if not opponent:
        raise NotFoundError("Opponent", req.opponent_id)

    player: Optional[Player] = None
    if req.player_id is not None:
        player = db.query(Player).filter(Player.id == req.player_id).first()
        if not player:
            raise NotFoundError("Player", req.player_id)

    catalog_entry = STRATEGY_CATALOG.get(req.strategy_name)
    scouting = opponent.scouting

    uncertainties: List[str] = [
        "Trap locations (Giant Bombs, Seeking Air Mines, Tornado Trap) are hidden and cannot be verified prior to attack."
    ]
    if scouting is None and not req.manual_scouting_notes:
        uncertainties.append(
            "No manual base scouting record was supplied; plan relies only on Town Hall level and general strategy principles."
        )
    elif scouting and not scouting.cc_troops_suspected:
        uncertainties.append("Enemy Clan Castle defending troops are unknown.")

    th_gap = opponent.town_hall_level - req.town_hall_level
    if th_gap >= 2:
        uncertainties.append(
            f"Significant Town Hall disadvantage (Attacker TH{req.town_hall_level} vs Defender TH{opponent.town_hall_level}); 3-star probability is low."
        )

    troops_lower = {t.strip().lower() for t in req.available_troops}
    spells_lower = {s.strip().lower() for s in req.available_spells}
    missing_troops: List[str] = []
    missing_spells: List[str] = []

    if catalog_entry:
        if req.town_hall_level < catalog_entry["min_th"]:
            uncertainties.append(
                f"{req.strategy_name} typically requires TH{catalog_entry['min_th']}+ (attacker is TH{req.town_hall_level})."
            )
        if troops_lower:
            missing_troops = [
                t for t in catalog_entry["core_troops"] if t.lower() not in troops_lower
            ]
        if spells_lower:
            missing_spells = [
                s for s in catalog_entry["core_spells"] if s.lower() not in spells_lower
            ]
        if missing_troops:
            uncertainties.append(f"Missing core troops for {req.strategy_name}: {', '.join(missing_troops)}.")
        if missing_spells:
            uncertainties.append(f"Missing core spells for {req.strategy_name}: {', '.join(missing_spells)}.")

    if len(req.hero_availability) < 2 and req.town_hall_level >= 9:
        uncertainties.append("Fewer than 2 heroes marked available; funneling and core push power will be reduced.")

    # Build suitability explanation
    scouting_parts = []
    if scouting:
        scouting_parts.append(
            f"Layout: {scouting.layout_type}, Infernos: {scouting.inferno_modes}, "
            f"Threats: {', '.join(scouting.key_threats_json) or 'none listed'}, "
            f"Weaknesses: {', '.join(scouting.weaknesses_json) or 'none listed'}."
        )
    if req.manual_scouting_notes:
        scouting_parts.append(f"Manual notes: {req.manual_scouting_notes}")
    scouting_summary = " ".join(scouting_parts) or "No manual scouting details provided."

    difficulty = catalog_entry["difficulty"] if catalog_entry else "Custom"
    suitability = (
        f"Strategy '{req.strategy_name}' (Execution difficulty: {difficulty}) evaluated for "
        f"TH{req.town_hall_level} attacker vs #{opponent.map_position} {opponent.name} (TH{opponent.town_hall_level}). "
    )
    if not missing_troops and not missing_spells and th_gap <= 0:
        suitability += "Town Hall compatibility and troop/spell availability align well with this approach."
    else:
        suitability += "Compatibility caveats exist — review the uncertainties and risks list before committing."

    phases = [
        {
            "phase_number": 1,
            "phase_name": "Funnel & Initial Scouting Check",
            "objective": "Establish clean pathing edges and trigger outer traps/CC if reachable.",
            "troops_and_spells": req.available_troops[:2] + req.hero_availability[:1],
            "timing_seconds": "0:00 - 0:40",
        },
        {
            "phase_number": 2,
            "phase_name": "Main Push & Core Breach",
            "objective": f"Drive core army into high-threat defenses ({', '.join(scouting.key_threats_json) if scouting and scouting.key_threats_json else 'Town Hall & Eagle/Infernos'}).",
            "troops_and_spells": req.available_troops + req.available_spells[:2],
            "timing_seconds": "0:40 - 1:50",
        },
        {
            "phase_number": 3,
            "phase_name": "Spell Support & Cleanup",
            "objective": "Protect surviving main army through backend defenses and deploy cleanup troops.",
            "troops_and_spells": req.available_spells[2:] + req.hero_availability[1:],
            "timing_seconds": "1:50 - 3:00",
        },
    ]

    provenance = {
        "opponent_th_and_position": "verified_game_data",
        "scouting_characteristics": "user_provided",
        "troop_and_spell_inventory": "user_provided",
        "strategy_phases_and_risks": "calculated_estimate",
    }

    plan = AttackPlan(
        war_id=war_id,
        opponent_id=opponent.id,
        player_id=player.id if player else None,
        strategy_name=req.strategy_name,
        town_hall_level=req.town_hall_level,
        available_troops_json=req.available_troops,
        available_spells_json=req.available_spells,
        hero_availability_json=req.hero_availability,
        scouting_summary=scouting_summary,
        phases_json=phases,
        suitability_explanation=suitability,
        uncertainties_risks_json=uncertainties,
        data_provenance_json=provenance,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


def record_attack_outcome(
    db: Session,
    war_id: int,
    req: AttackOutcomeCreateRequest,
) -> AttackOutcome:
    war = db.query(War).filter(War.id == war_id).first()
    if not war:
        raise NotFoundError("War", war_id)

    opponent = (
        db.query(Opponent)
        .filter(Opponent.id == req.opponent_id, Opponent.war_id == war_id)
        .first()
    )
    if not opponent:
        raise NotFoundError("Opponent", req.opponent_id)

    player = db.query(Player).filter(Player.id == req.player_id).first()
    if not player:
        raise NotFoundError("Player", req.player_id)

    if req.stars_achieved == 3 and req.destruction_percentage < 100.0:
        raise ValidationError("A 3-star attack must have 100.0% destruction.")

    status_map = {3: "three_star", 2: "two_star", 1: "one_star", 0: "zero_star"}
    outcome_status = status_map[req.stars_achieved]

    if req.planned_strategy.strip().lower() == req.actual_strategy.strip().lower():
        diff_text = f"Executed planned strategy '{req.planned_strategy}' -> {req.stars_achieved}★ ({req.destruction_percentage:.1f}%)."
    else:
        diff_text = (
            f"Deviated from plan: planned '{req.planned_strategy}', executed '{req.actual_strategy}' "
            f"-> {req.stars_achieved}★ ({req.destruction_percentage:.1f}%)."
        )

    outcome = AttackOutcome(
        war_id=war_id,
        opponent_id=opponent.id,
        player_id=player.id,
        attack_plan_id=req.attack_plan_id,
        assignment_id=req.assignment_id,
        planned_strategy=req.planned_strategy,
        actual_strategy=req.actual_strategy,
        stars_achieved=req.stars_achieved,
        destruction_percentage=req.destruction_percentage,
        outcome_status=outcome_status,
        execution_notes=req.execution_notes,
        plan_vs_actual_diff=diff_text,
    )
    db.add(outcome)

    # Update opponent's best stars/destruction
    if req.stars_achieved > opponent.stars_earned_against:
        opponent.stars_earned_against = req.stars_achieved
    if req.destruction_percentage > opponent.best_destruction_pct:
        opponent.best_destruction_pct = req.destruction_percentage

    # Decrement player's remaining attacks if > 0
    if player.attacks_available > 0:
        player.attacks_available -= 1

    # Mark matching assignment as executed if provided or matching pair
    if req.assignment_id:
        assignment = (
            db.query(AttackAssignment)
            .filter(AttackAssignment.id == req.assignment_id, AttackAssignment.war_id == war_id)
            .first()
        )
        if assignment:
            assignment.status = "executed"
    else:
        matching_assignment = (
            db.query(AttackAssignment)
            .filter(
                AttackAssignment.war_id == war_id,
                AttackAssignment.player_id == player.id,
                AttackAssignment.opponent_id == opponent.id,
                AttackAssignment.status == "planned",
            )
            .first()
        )
        if matching_assignment:
            matching_assignment.status = "executed"

    db.commit()
    db.refresh(outcome)
    return outcome


def get_performance_analytics(
    db: Session,
    war_id: Optional[int] = None,
) -> PerformanceAnalyticsResponse:
    query = db.query(AttackOutcome)
    if war_id is not None:
        query = query.filter(AttackOutcome.war_id == war_id)
    outcomes = query.all()

    total = len(outcomes)
    if total == 0:
        return PerformanceAnalyticsResponse(
            total_outcomes=0,
            avg_stars=None,
            avg_destruction_pct=None,
            three_star_count=0,
            two_star_count=0,
            one_star_count=0,
            zero_star_count=0,
            plan_adherence_rate=None,
            strategy_breakdown=[],
            data_note="No attack outcomes recorded yet. Record real attack results to populate analytics.",
        )

    avg_stars = round(sum(o.stars_achieved for o in outcomes) / total, 2)
    avg_dest = round(sum(o.destruction_percentage for o in outcomes) / total, 1)
    three = sum(1 for o in outcomes if o.stars_achieved == 3)
    two = sum(1 for o in outcomes if o.stars_achieved == 2)
    one = sum(1 for o in outcomes if o.stars_achieved == 1)
    zero = sum(1 for o in outcomes if o.stars_achieved == 0)
    adhered = sum(
        1 for o in outcomes if o.planned_strategy.strip().lower() == o.actual_strategy.strip().lower()
    )
    adherence_rate = round((adhered / total) * 100.0, 1)

    grouped: Dict[str, List[AttackOutcome]] = {}
    for o in outcomes:
        grouped.setdefault(o.actual_strategy, []).append(o)

    breakdown = [
        StrategyPerformanceStats(
            strategy_name=strat,
            attempts=len(items),
            avg_stars=round(sum(i.stars_achieved for i in items) / len(items), 2),
            avg_destruction_pct=round(sum(i.destruction_percentage for i in items) / len(items), 1),
            three_star_rate=round(
                (sum(1 for i in items if i.stars_achieved == 3) / len(items)) * 100.0, 1
            ),
        )
        for strat, items in sorted(grouped.items(), key=lambda kv: -len(kv[1]))
    ]

    return PerformanceAnalyticsResponse(
        total_outcomes=total,
        avg_stars=avg_stars,
        avg_destruction_pct=avg_dest,
        three_star_count=three,
        two_star_count=two,
        one_star_count=one,
        zero_star_count=zero,
        plan_adherence_rate=adherence_rate,
        strategy_breakdown=breakdown,
        data_note=f"Computed strictly from {total} recorded attack outcome(s) in database.",
    )
