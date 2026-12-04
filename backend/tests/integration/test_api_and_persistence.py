from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, get_db
from app.main import create_app


def test_auth_rbac_and_input_validation(client, leader_headers):
    # Unauthenticated request must return 401
    assert client.get("/api/v1/wars").status_code == 401

    # Register member role
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": "clanmember",
            "email": "member@test.local",
            "password": "StrongPassword123!",
            "role": "member",
        },
    )
    assert reg.status_code == 201
    member_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Member cannot create a clan (403)
    res_forbidden = client.post(
        "/api/v1/clans",
        json={"name": "Member Clan", "tag": "#MEM01", "clan_level": 5},
        headers=member_headers,
    )
    assert res_forbidden.status_code == 403

    # Leader creates clan, invalid war_size returns 422
    clan = client.post(
        "/api/v1/clans",
        json={"name": "Leader Clan", "tag": "#LEAD01", "clan_level": 10},
        headers=leader_headers,
    ).json()

    bad_war = client.post(
        "/api/v1/wars",
        json={"clan_id": clan["id"], "opponent_clan_name": "BadSize", "war_size": 7},
        headers=leader_headers,
    )
    assert bad_war.status_code == 422


def test_data_survives_app_restart(tmp_path):
    db_path = tmp_path / "restart_persist.db"
    url = f"sqlite:///{db_path}"
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _pragma(dbapi_conn, _):
        c = dbapi_conn.cursor()
        c.execute("PRAGMA foreign_keys=ON")
        c.close()

    from app.db import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    SessionMaker = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def _make_client():
        app = create_app()

        def _override():
            s = SessionMaker()
            try:
                yield s
            finally:
                s.close()

        app.dependency_overrides[get_db] = _override
        return TestClient(app)

    # First app instance: register & create clan
    with _make_client() as c1:
        reg = c1.post(
            "/api/v1/auth/register",
            json={
                "username": "persistuser",
                "email": "persist@test.local",
                "password": "StrongPassword123!",
                "role": "leader",
            },
        )
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        c1.post("/api/v1/clans", json={"name": "PersistClan", "tag": "#PER01"}, headers=headers)

    # Second app instance (simulating restart): verify data is still there
    with _make_client() as c2:
        login = c2.post(
            "/api/v1/auth/login",
            json={"username": "persistuser", "password": "StrongPassword123!"},
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        clans = c2.get("/api/v1/clans", headers=headers).json()
        assert len(clans) == 1
        assert clans[0]["name"] == "PersistClan"

    engine.dispose()


def test_manual_assignment_target_capacity_and_executed_guard(client, leader_headers):
    clan = client.post(
        "/api/v1/clans",
        json={"name": "Guard Clan", "tag": "#GRD01", "clan_level": 12},
        headers=leader_headers,
    ).json()
    p1 = client.post(
        f"/api/v1/clans/{clan['id']}/players",
        json={"name": "P1", "player_tag": "#GP1", "town_hall_level": 15},
        headers=leader_headers,
    ).json()
    war = client.post(
        "/api/v1/wars",
        json={"clan_id": clan["id"], "opponent_clan_name": "GuardEnemy", "war_size": 5},
        headers=leader_headers,
    ).json()
    o1 = client.post(
        f"/api/v1/wars/{war['id']}/opponents",
        json={"map_position": 1, "name": "DoneTarget", "town_hall_level": 15, "stars_earned_against": 3},
        headers=leader_headers,
    ).json()
    o2 = client.post(
        f"/api/v1/wars/{war['id']}/opponents",
        json={"map_position": 2, "name": "OpenTarget", "town_hall_level": 15, "stars_earned_against": 0},
        headers=leader_headers,
    ).json()

    # Assigning to a 3-starred target must fail with 422
    res_full = client.post(
        f"/api/v1/wars/{war['id']}/assignments",
        json={"player_id": p1["id"], "opponent_id": o1["id"], "attack_order": 1},
        headers=leader_headers,
    )
    assert res_full.status_code == 422

    # Valid assignment -> mark executed -> attempt to reassign target must fail with 422
    created = client.post(
        f"/api/v1/wars/{war['id']}/assignments",
        json={"player_id": p1["id"], "opponent_id": o2["id"], "attack_order": 1},
        headers=leader_headers,
    )
    assert created.status_code == 201
    aid = created.json()["id"]

    mark_exec = client.patch(
        f"/api/v1/assignments/{aid}",
        json={"status": "executed"},
        headers=leader_headers,
    )
    assert mark_exec.status_code == 200

    reassign = client.patch(
        f"/api/v1/assignments/{aid}",
        json={"opponent_id": o1["id"]},
        headers=leader_headers,
    )
    assert reassign.status_code == 422
