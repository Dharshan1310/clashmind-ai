from typing import List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_leader_or_coleader
from app.core.exceptions import ConflictError, NotFoundError
from app.db.database import get_db
from app.db.models import BaseScoutingRecord, Clan, Opponent, Player, User, War
from app.schemas.war import (
    BaseScoutingResponse,
    BaseScoutingUpsert,
    ClanCreate,
    ClanResponse,
    OpponentCreate,
    OpponentResponse,
    OpponentUpdate,
    PlayerCreate,
    PlayerResponse,
    PlayerUpdate,
    WarCreate,
    WarDetailResponse,
    WarResponse,
    WarUpdate,
)

router = APIRouter(prefix="/api/v1", tags=["Clans, Roster & Wars"])


# --- Clans ---
@router.post("/clans", response_model=ClanResponse, status_code=status.HTTP_201_CREATED)
def create_clan(
    payload: ClanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_leader_or_coleader),
):
    if db.query(Clan).filter(Clan.tag == payload.tag).first():
        raise ConflictError(f"Clan with tag '{payload.tag}' already exists.")
    clan = Clan(**payload.model_dump(), owner_id=current_user.id)
    db.add(clan)
    db.commit()
    db.refresh(clan)
    return clan


@router.get("/clans", response_model=List[ClanResponse])
def list_clans(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.query(Clan).order_by(Clan.id.desc()).offset(skip).limit(limit).all()


# --- Players ---
@router.post("/clans/{clan_id}/players", response_model=PlayerResponse, status_code=status.HTTP_201_CREATED)
def add_player(
    clan_id: int,
    payload: PlayerCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    if not db.query(Clan).filter(Clan.id == clan_id).first():
        raise NotFoundError("Clan", clan_id)
    if (
        db.query(Player)
        .filter(Player.clan_id == clan_id, Player.player_tag == payload.player_tag)
        .first()
    ):
        raise ConflictError(f"Player with tag '{payload.player_tag}' already exists in clan.")
    player = Player(clan_id=clan_id, **payload.model_dump())
    db.add(player)
    db.commit()
    db.refresh(player)
    return player


@router.get("/clans/{clan_id}/players", response_model=List[PlayerResponse])
def list_players(
    clan_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if not db.query(Clan).filter(Clan.id == clan_id).first():
        raise NotFoundError("Clan", clan_id)
    return (
        db.query(Player)
        .filter(Player.clan_id == clan_id)
        .order_by(Player.town_hall_level.desc(), Player.hero_strength_score.desc())
        .all()
    )


@router.patch("/players/{player_id}", response_model=PlayerResponse)
def update_player(
    player_id: int,
    payload: PlayerUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise NotFoundError("Player", player_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(player, k, v)
    db.commit()
    db.refresh(player)
    return player


@router.delete("/players/{player_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_player(
    player_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise NotFoundError("Player", player_id)
    db.delete(player)
    db.commit()


# --- Wars ---
@router.post("/wars", response_model=WarResponse, status_code=status.HTTP_201_CREATED)
def create_war(
    payload: WarCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    if not db.query(Clan).filter(Clan.id == payload.clan_id).first():
        raise NotFoundError("Clan", payload.clan_id)
    war = War(**payload.model_dump())
    db.add(war)
    db.commit()
    db.refresh(war)
    return war


@router.get("/wars", response_model=List[WarResponse])
def list_wars(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.query(War).order_by(War.id.desc()).offset(skip).limit(limit).all()


@router.get("/wars/{war_id}", response_model=WarDetailResponse)
def get_war(
    war_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    war = db.query(War).filter(War.id == war_id).first()
    if not war:
        raise NotFoundError("War", war_id)
    players = (
        db.query(Player)
        .filter(Player.clan_id == war.clan_id)
        .order_by(Player.town_hall_level.desc(), Player.hero_strength_score.desc())
        .all()
    )
    opponents = (
        db.query(Opponent)
        .filter(Opponent.war_id == war.id)
        .order_by(Opponent.map_position.asc())
        .all()
    )
    return WarDetailResponse(
        **WarResponse.model_validate(war).model_dump(),
        clan=ClanResponse.model_validate(war.clan),
        players=[PlayerResponse.model_validate(p) for p in players],
        opponents=[OpponentResponse.model_validate(o) for o in opponents],
    )


@router.patch("/wars/{war_id}", response_model=WarResponse)
def update_war(
    war_id: int,
    payload: WarUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    war = db.query(War).filter(War.id == war_id).first()
    if not war:
        raise NotFoundError("War", war_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(war, k, v)
    db.commit()
    db.refresh(war)
    return war


@router.delete("/wars/{war_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_war(
    war_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    war = db.query(War).filter(War.id == war_id).first()
    if not war:
        raise NotFoundError("War", war_id)
    db.delete(war)
    db.commit()


# --- Opponents & Scouting ---
@router.post("/wars/{war_id}/opponents", response_model=OpponentResponse, status_code=status.HTTP_201_CREATED)
def add_opponent(
    war_id: int,
    payload: OpponentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    if not db.query(War).filter(War.id == war_id).first():
        raise NotFoundError("War", war_id)
    if (
        db.query(Opponent)
        .filter(Opponent.war_id == war_id, Opponent.map_position == payload.map_position)
        .first()
    ):
        raise ConflictError(f"Opponent at map position #{payload.map_position} already exists in this war.")
    opponent = Opponent(war_id=war_id, **payload.model_dump())
    db.add(opponent)
    db.commit()
    db.refresh(opponent)
    return opponent


@router.get("/wars/{war_id}/opponents", response_model=List[OpponentResponse])
def list_opponents(
    war_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if not db.query(War).filter(War.id == war_id).first():
        raise NotFoundError("War", war_id)
    return (
        db.query(Opponent)
        .filter(Opponent.war_id == war_id)
        .order_by(Opponent.map_position.asc())
        .all()
    )


@router.patch("/opponents/{opponent_id}", response_model=OpponentResponse)
def update_opponent(
    opponent_id: int,
    payload: OpponentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    opp = db.query(Opponent).filter(Opponent.id == opponent_id).first()
    if not opp:
        raise NotFoundError("Opponent", opponent_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(opp, k, v)
    db.commit()
    db.refresh(opp)
    return opp


@router.delete("/opponents/{opponent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_opponent(
    opponent_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_leader_or_coleader),
):
    opp = db.query(Opponent).filter(Opponent.id == opponent_id).first()
    if not opp:
        raise NotFoundError("Opponent", opponent_id)
    db.delete(opp)
    db.commit()


@router.put("/opponents/{opponent_id}/scouting", response_model=BaseScoutingResponse)
def upsert_scouting(
    opponent_id: int,
    payload: BaseScoutingUpsert,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    opp = db.query(Opponent).filter(Opponent.id == opponent_id).first()
    if not opp:
        raise NotFoundError("Opponent", opponent_id)
    scouting = db.query(BaseScoutingRecord).filter(BaseScoutingRecord.opponent_id == opponent_id).first()
    data = payload.model_dump()
    if not data.get("scouted_by"):
        data["scouted_by"] = current_user.username
    if scouting:
        for k, v in data.items():
            setattr(scouting, k, v)
    else:
        scouting = BaseScoutingRecord(opponent_id=opponent_id, **data)
        db.add(scouting)
    db.commit()
    db.refresh(scouting)
    return scouting
