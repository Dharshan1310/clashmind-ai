import json
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, TypedDict, Type, TypeVar

from google import genai
from google.genai import types as genai_types
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ValidationError as PydanticValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.logging import logger
from app.db.models import (
    AIRecommendation,
    AttackAssignment,
    AttackOutcome,
    Opponent,
    Player,
    War,
)
from app.schemas.ai import (
    AllocationReviewOutput,
    OpponentAnalysisOutput,
    OpponentThreatItem,
    PerformanceEvalOutput,
    ProvenanceItem,
    StrategicCoordinatorOutput,
    StrategyGuidanceOutput,
    WarAnalysisOutput,
    WarRoomAnalyzeResponse,
)

T = TypeVar("T", bound=BaseModel)


class WarRoomState(TypedDict, total=False):
    war_context: Dict[str, Any]
    focus_question: Optional[str]
    ai_available: bool
    model_used: str
    error_message: Optional[str]
    war_analysis: WarAnalysisOutput
    opponent_analysis: OpponentAnalysisOutput
    allocation_review: AllocationReviewOutput
    strategy_guidance: StrategyGuidanceOutput
    performance_evaluation: PerformanceEvalOutput
    coordinator_summary: StrategicCoordinatorOutput


class GeminiStructuredClient:
    """Secure backend-only Gemini client with timeout, retry, rate-limit, and schema validation."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: Optional[genai.Client] = None
        if self.settings.ai_configured:
            self._client = genai.Client(api_key=self.settings.GEMINI_API_KEY)

    @property
    def is_available(self) -> bool:
        return self._client is not None

    def generate_structured(
        self,
        system_instruction: str,
        user_prompt: str,
        schema_cls: Type[T],
    ) -> T:
        if not self._client:
            raise RuntimeError("GEMINI_API_KEY is not configured.")

        last_err: Optional[Exception] = None
        retries = self.settings.AI_MAX_RETRIES
        timeout_s = self.settings.AI_TIMEOUT_SECONDS

        for attempt in range(retries + 1):
            try:
                def _call():
                    return self._client.models.generate_content(
                        model=self.settings.GEMINI_MODEL,
                        contents=user_prompt,
                        config=genai_types.GenerateContentConfig(
                            system_instruction=system_instruction,
                            response_mime_type="application/json",
                            response_schema=schema_cls,
                            temperature=0.2,
                        ),
                    )

                with ThreadPoolExecutor(max_workers=1) as pool:
                    future = pool.submit(_call)
                    response = future.result(timeout=timeout_s)

                raw_text = (response.text or "").strip()
                if not raw_text:
                    raise ValueError("Empty response returned from Gemini.")

                parsed_json = json.loads(raw_text)
                return schema_cls.model_validate(parsed_json)

            except FuturesTimeoutError as exc:
                last_err = TimeoutError(f"Gemini request timed out after {timeout_s}s.")
                logger.warning("Gemini timeout on attempt %d: %s", attempt + 1, exc)
            except (json.JSONDecodeError, PydanticValidationError, ValueError) as exc:
                last_err = ValueError(f"Malformed or schema-invalid AI response: {exc}")
                logger.warning("Gemini schema validation failed on attempt %d: %s", attempt + 1, exc)
            except Exception as exc:
                msg = str(exc).lower()
                if "429" in msg or "quota" in msg or "resource_exhausted" in msg or "rate" in msg:
                    last_err = RuntimeError(f"AI quota or rate-limit exceeded: {exc}")
                    logger.warning("Gemini rate limit on attempt %d", attempt + 1)
                    if attempt < retries:
                        time.sleep(min(2 ** attempt, 4))
                        continue
                else:
                    last_err = RuntimeError(f"Gemini API error: {exc}")
                    logger.error("Gemini unexpected error on attempt %d: %s", attempt + 1, exc)

            if attempt < retries:
                time.sleep(0.5 * (attempt + 1))

        assert last_err is not None
        raise last_err


def _build_war_context(db: Session, war_id: int) -> Dict[str, Any]:
    war = db.query(War).filter(War.id == war_id).first()
    if not war:
        raise NotFoundError("War", war_id)

    players = (
        db.query(Player)
        .filter(Player.clan_id == war.clan_id, Player.war_opt_in.is_(True))
        .order_by(Player.town_hall_level.desc())
        .all()
    )
    opponents = (
        db.query(Opponent)
        .filter(Opponent.war_id == war.id)
        .order_by(Opponent.map_position.asc())
        .all()
    )
    assignments = (
        db.query(AttackAssignment)
        .filter(AttackAssignment.war_id == war.id)
        .all()
    )
    outcomes = (
        db.query(AttackOutcome)
        .filter(AttackOutcome.war_id == war.id)
        .all()
    )

    player_map = {p.id: p for p in players}
    opp_map = {o.id: o for o in opponents}

    scouted_count = sum(1 for o in opponents if o.scouting is not None)
    scouting_coverage = round((scouted_count / len(opponents)) * 100.0, 1) if opponents else 0.0

    return {
        "war": {
            "id": war.id,
            "opponent_clan_name": war.opponent_clan_name,
            "war_size": war.war_size,
            "attacks_per_member": war.attacks_per_member,
            "status": war.status,
            "risk_preference": war.risk_preference,
            "objective": war.objective,
        },
        "roster": [
            {
                "id": p.id,
                "name": p.name,
                "th": p.town_hall_level,
                "hero_score": p.hero_strength_score,
                "offense_score": p.offense_score,
                "attacks_available": p.attacks_available,
            }
            for p in players
        ],
        "opponents": [
            {
                "id": o.id,
                "pos": o.map_position,
                "name": o.name,
                "th": o.town_hall_level,
                "defense": o.defensive_strength,
                "difficulty": o.difficulty_rating,
                "stars_against": o.stars_earned_against,
                "scouted": o.scouting is not None,
                "layout": o.scouting.layout_type if o.scouting else "unscouted",
                "threats": o.scouting.key_threats_json if o.scouting else [],
                "weaknesses": o.scouting.weaknesses_json if o.scouting else [],
            }
            for o in opponents
        ],
        "scouting_coverage_pct": scouting_coverage,
        "assignments": [
            {
                "player": player_map[a.player_id].name if a.player_id in player_map else str(a.player_id),
                "target_pos": opp_map[a.opponent_id].map_position if a.opponent_id in opp_map else a.opponent_id,
                "expected_stars": a.expected_stars,
                "prob": a.estimated_success_prob,
                "prob_source": a.prob_source,
                "status": a.status,
            }
            for a in assignments
        ],
        "outcomes": [
            {
                "planned": out.planned_strategy,
                "actual": out.actual_strategy,
                "stars": out.stars_achieved,
                "destruction": out.destruction_percentage,
            }
            for out in outcomes
        ],
    }


def _deterministic_baseline_outputs(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Compute strictly factual, non-AI baseline metrics from DB records."""
    roster = ctx["roster"]
    opponents = ctx["opponents"]
    outcomes = ctx["outcomes"]

    total_attacks = sum(p["attacks_available"] for p in roster)
    avg_th = round(sum(p["th"] for p in roster) / len(roster), 1) if roster else 0.0
    readiness = min(100.0, round((len(roster) / max(1, ctx["war"]["war_size"])) * 100.0, 1))

    unscouted_positions = [o["pos"] for o in opponents if not o["scouted"]][:5]
    top_threats = [
        OpponentThreatItem(
            opponent_position=o["pos"],
            opponent_name=o["name"],
            threat_level="critical" if o["difficulty"] >= 80 else ("high" if o["difficulty"] >= 60 else "medium"),
            key_defenses=o["threats"] or ([f"TH{o['th']} core defenses"] if o["th"] >= 12 else []),
            recommended_approach="Manual scouting required before committing primary hit." if not o["scouted"] else f"Target identified weaknesses: {', '.join(o['weaknesses']) or 'standard funnel'}",
        )
        for o in sorted(opponents, key=lambda x: (-x["difficulty"], x["pos"]))[:3]
    ]

    recorded_count = len(outcomes)
    avg_stars = round(sum(o["stars"] for o in outcomes) / recorded_count, 2) if recorded_count else None
    avg_dest = round(sum(o["destruction"] for o in outcomes) / recorded_count, 1) if recorded_count else None

    return {
        "war_analysis": WarAnalysisOutput(
            roster_readiness_score=readiness,
            remaining_attacks_total=total_attacks,
            key_strengths=[f"{len(roster)} opted-in attackers (avg TH {avg_th})"] if roster else [],
            critical_gaps=["No opted-in attackers recorded."] if not roster else (["Roster smaller than configured war size."] if len(roster) < ctx["war"]["war_size"] else []),
            situation_summary=f"Verified DB state: {len(roster)} players with {total_attacks} attacks remaining against {len(opponents)} enemy bases.",
        ),
        "opponent_analysis": OpponentAnalysisOutput(
            top_threats=top_threats,
            scouting_coverage_pct=ctx["scouting_coverage_pct"],
            unscouted_priority_positions=unscouted_positions,
        ),
        "allocation_review": AllocationReviewOutput(
            allocation_assessment=f"{len(ctx['assignments'])} assignments currently persisted in database.",
            risk_flags=["No assignments generated yet. Run the War Allocation Optimizer."] if not ctx["assignments"] else [],
            suggested_adjustments=[],
        ),
        "strategy_guidance": StrategyGuidanceOutput(
            priority_archetypes=[],
            spell_and_siege_notes=[],
            execution_warnings=["AI strategy synthesis unavailable until GEMINI_API_KEY is configured."],
        ),
        "performance_evaluation": PerformanceEvalOutput(
            recorded_attacks_count=recorded_count,
            average_stars=avg_stars,
            average_destruction_pct=avg_dest,
            evidence_summary=f"{recorded_count} actual attack outcome(s) recorded." if recorded_count else "No attack outcomes recorded yet; no historical performance claims can be made.",
            improvement_actions=[],
        ),
        "coordinator_summary": StrategicCoordinatorOutput(
            executive_brief="GEMINI_API_KEY is not configured. Showing verified database metrics and deterministic scouting/roster summary only.",
            immediate_next_actions=[
                "Configure GEMINI_API_KEY in backend .env to enable 6-agent Gemini synthesis.",
                "Run War Allocation Optimizer for mathematical attack assignments.",
            ],
            confidence_note="Deterministic database summary only (AI synthesis disabled).",
            provenance_items=[
                ProvenanceItem(claim=f"{len(roster)} roster members and {len(opponents)} opponents loaded from DB.", source_type="verified_game_data"),
                ProvenanceItem(claim=f"Scouting coverage is {ctx['scouting_coverage_pct']}%.", source_type="user_provided"),
            ],
        ),
    }


def _build_war_room_graph(client: GeminiStructuredClient):
    """Build LangGraph StateGraph orchestrating the 6 distinct War Room agents."""

    def war_analysis_node(state: WarRoomState) -> WarRoomState:
        ctx = state["war_context"]
        prompt = (
            f"Analyze our clan war readiness from this verified context:\n"
            f"War: {json.dumps(ctx['war'])}\nRoster: {json.dumps(ctx['roster'])}\n"
            "Do not invent missing players. Distinguish facts from estimates."
        )
        out = client.generate_structured(
            system_instruction="You are the War Analysis Agent for ClashMind AI. Evaluate roster readiness, attack availability, and gaps strictly from provided data.",
            user_prompt=prompt,
            schema_cls=WarAnalysisOutput,
        )
        return {"war_analysis": out}

    def opponent_analysis_node(state: WarRoomState) -> WarRoomState:
        ctx = state["war_context"]
        prompt = (
            f"Analyze enemy bases and scouting coverage:\n"
            f"Opponents: {json.dumps(ctx['opponents'])}\n"
            f"Scouting coverage: {ctx['scouting_coverage_pct']}%\n"
            "Identify top defensive threats and unscouted priority positions."
        )
        out = client.generate_structured(
            system_instruction="You are the Opponent Analysis Agent for ClashMind AI. Identify defensive threats and scouting gaps without inventing unseen base details.",
            user_prompt=prompt,
            schema_cls=OpponentAnalysisOutput,
        )
        return {"opponent_analysis": out}

    def allocation_recommendation_node(state: WarRoomState) -> WarRoomState:
        ctx = state["war_context"]
        prompt = (
            f"Review current war assignments and risk preference ({ctx['war']['risk_preference']}):\n"
            f"Assignments: {json.dumps(ctx['assignments'])}\n"
            f"Roster count: {len(ctx['roster'])}, Opponents count: {len(ctx['opponents'])}."
        )
        out = client.generate_structured(
            system_instruction="You are the Allocation Recommendation Agent. Critique assignment balance, risk flags, and manual adjustment ideas.",
            user_prompt=prompt,
            schema_cls=AllocationReviewOutput,
        )
        return {"allocation_review": out}

    def attack_strategy_node(state: WarRoomState) -> WarRoomState:
        ctx = state["war_context"]
        prompt = (
            f"Recommend high-level attack archetypes and spell/siege notes for these enemy bases:\n"
            f"Opponents: {json.dumps(ctx['opponents'][:8])}\n"
            f"Focus question: {state.get('focus_question') or 'None'}"
        )
        out = client.generate_structured(
            system_instruction="You are the Attack Strategy Agent. Provide Town-Hall-appropriate strategy archetypes and execution warnings.",
            user_prompt=prompt,
            schema_cls=StrategyGuidanceOutput,
        )
        return {"strategy_guidance": out}

    def performance_evaluation_node(state: WarRoomState) -> WarRoomState:
        ctx = state["war_context"]
        prompt = (
            f"Evaluate recorded attack outcomes (never fabricate outcomes if empty):\n"
            f"Outcomes: {json.dumps(ctx['outcomes'])}"
        )
        out = client.generate_structured(
            system_instruction="You are the Performance Evaluation Agent. Summarize actual recorded attack outcomes and concrete improvement actions.",
            user_prompt=prompt,
            schema_cls=PerformanceEvalOutput,
        )
        return {"performance_evaluation": out}

    def strategic_coordinator_node(state: WarRoomState) -> WarRoomState:
        summary_input = {
            "war_analysis": state["war_analysis"].model_dump(),
            "opponent_analysis": state["opponent_analysis"].model_dump(),
            "allocation_review": state["allocation_review"].model_dump(),
            "strategy_guidance": state["strategy_guidance"].model_dump(),
            "performance_evaluation": state["performance_evaluation"].model_dump(),
            "focus_question": state.get("focus_question"),
        }
        out = client.generate_structured(
            system_instruction=(
                "You are the Strategic Coordinator Agent. Synthesize the 5 specialist agents into an executive brief, "
                "immediate next actions, confidence note, and provenance_items tagging each key claim as "
                "verified_game_data, user_provided, calculated_estimate, or ai_generated_suggestion."
            ),
            user_prompt=json.dumps(summary_input),
            schema_cls=StrategicCoordinatorOutput,
        )
        return {"coordinator_summary": out}

    graph = StateGraph(WarRoomState)
    graph.add_node("war_analysis_agent", war_analysis_node)
    graph.add_node("opponent_analysis_agent", opponent_analysis_node)
    graph.add_node("allocation_recommendation_agent", allocation_recommendation_node)
    graph.add_node("attack_strategy_agent", attack_strategy_node)
    graph.add_node("performance_evaluation_agent", performance_evaluation_node)
    graph.add_node("strategic_coordinator_agent", strategic_coordinator_node)

    graph.add_edge(START, "war_analysis_agent")
    graph.add_edge("war_analysis_agent", "opponent_analysis_agent")
    graph.add_edge("opponent_analysis_agent", "allocation_recommendation_agent")
    graph.add_edge("allocation_recommendation_agent", "attack_strategy_agent")
    graph.add_edge("attack_strategy_agent", "performance_evaluation_agent")
    graph.add_edge("performance_evaluation_agent", "strategic_coordinator_agent")
    graph.add_edge("strategic_coordinator_agent", END)

    return graph.compile()


def analyze_war_room(
    db: Session,
    war_id: int,
    focus_question: Optional[str] = None,
    client_override: Optional[GeminiStructuredClient] = None,
) -> WarRoomAnalyzeResponse:
    settings = get_settings()
    war_context = _build_war_context(db, war_id)
    baseline = _deterministic_baseline_outputs(war_context)
    client = client_override or GeminiStructuredClient()
    now = datetime.now(timezone.utc)

    if not client.is_available:
        rec = AIRecommendation(
            war_id=war_id,
            agent_name="strategic_coordinator_agent",
            recommendation_type="war_room_brief",
            structured_payload_json=baseline["coordinator_summary"].model_dump(),
            provenance_summary_json={"ai_available": False},
            model_used=settings.GEMINI_MODEL,
            status="unavailable",
            error_message="GEMINI_API_KEY is not configured on the backend.",
        )
        db.add(rec)
        db.commit()
        return WarRoomAnalyzeResponse(
            war_id=war_id,
            ai_available=False,
            model_used=settings.GEMINI_MODEL,
            status="unavailable",
            error_message="GEMINI_API_KEY is not configured on the backend. Non-AI war room analytics remain active.",
            war_analysis=baseline["war_analysis"],
            opponent_analysis=baseline["opponent_analysis"],
            allocation_review=baseline["allocation_review"],
            strategy_guidance=baseline["strategy_guidance"],
            performance_evaluation=baseline["performance_evaluation"],
            coordinator_summary=baseline["coordinator_summary"],
            created_at=now,
        )

    try:
        compiled = _build_war_room_graph(client)
        final_state = compiled.invoke(
            {
                "war_context": war_context,
                "focus_question": focus_question,
                "ai_available": True,
                "model_used": settings.GEMINI_MODEL,
            }
        )
        rec = AIRecommendation(
            war_id=war_id,
            agent_name="strategic_coordinator_agent",
            recommendation_type="war_room_brief",
            structured_payload_json=final_state["coordinator_summary"].model_dump(),
            provenance_summary_json={
                "items": [p.model_dump() for p in final_state["coordinator_summary"].provenance_items]
            },
            model_used=settings.GEMINI_MODEL,
            status="generated",
            error_message=None,
        )
        db.add(rec)
        db.commit()
        return WarRoomAnalyzeResponse(
            war_id=war_id,
            ai_available=True,
            model_used=settings.GEMINI_MODEL,
            status="completed",
            error_message=None,
            war_analysis=final_state["war_analysis"],
            opponent_analysis=final_state["opponent_analysis"],
            allocation_review=final_state["allocation_review"],
            strategy_guidance=final_state["strategy_guidance"],
            performance_evaluation=final_state["performance_evaluation"],
            coordinator_summary=final_state["coordinator_summary"],
            created_at=now,
        )
    except Exception as exc:
        err_msg = str(exc)
        logger.error("AI War Room orchestration failed for war %d: %s", war_id, err_msg)
        rec = AIRecommendation(
            war_id=war_id,
            agent_name="strategic_coordinator_agent",
            recommendation_type="war_room_brief",
            structured_payload_json=baseline["coordinator_summary"].model_dump(),
            provenance_summary_json={"ai_available": True, "fallback_to_deterministic": True},
            model_used=settings.GEMINI_MODEL,
            status="failed",
            error_message=err_msg,
        )
        db.add(rec)
        db.commit()
        return WarRoomAnalyzeResponse(
            war_id=war_id,
            ai_available=True,
            model_used=settings.GEMINI_MODEL,
            status="error",
            error_message=f"AI analysis failed ({err_msg}). Showing verified database metrics instead.",
            war_analysis=baseline["war_analysis"],
            opponent_analysis=baseline["opponent_analysis"],
            allocation_review=baseline["allocation_review"],
            strategy_guidance=baseline["strategy_guidance"],
            performance_evaluation=baseline["performance_evaluation"],
            coordinator_summary=baseline["coordinator_summary"],
            created_at=now,
        )
