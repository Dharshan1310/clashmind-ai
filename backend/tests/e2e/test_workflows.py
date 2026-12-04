def test_workflow_a_b_c_end_to_end_and_persistence(client, leader_headers):
    # 1. Create Clan & War (Workflow A)
    clan_res = client.post(
        "/api/v1/clans",
        json={"name": "E2E Vanguard", "tag": "#E2ECLAN", "clan_level": 15},
        headers=leader_headers,
    )
    assert clan_res.status_code == 201
    clan_id = clan_res.json()["id"]

    p1 = client.post(
        f"/api/v1/clans/{clan_id}/players",
        json={"name": "ChiefOne", "player_tag": "#C1", "town_hall_level": 16, "hero_strength_score": 90, "offense_score": 90},
        headers=leader_headers,
    )
    assert p1.status_code == 201
    player_id = p1.json()["id"]

    war_res = client.post(
        "/api/v1/wars",
        json={"clan_id": clan_id, "opponent_clan_name": "E2E Rivals", "war_size": 5},
        headers=leader_headers,
    )
    assert war_res.status_code == 201
    war_id = war_res.json()["id"]

    opp_res = client.post(
        f"/api/v1/wars/{war_id}/opponents",
        json={"map_position": 1, "name": "Rival-1", "town_hall_level": 16, "defensive_strength": 85, "difficulty_rating": 84},
        headers=leader_headers,
    )
    assert opp_res.status_code == 201
    opp_id = opp_res.json()["id"]

    # Run Optimizer
    opt_res = client.post(
        f"/api/v1/wars/{war_id}/optimize",
        json={"objective_mode": "maximize_stars", "risk_preference": "balanced"},
        headers=leader_headers,
    )
    assert opt_res.status_code == 200
    opt_data = opt_res.json()
    assert opt_data["constraints_valid"] is True
    assert len(opt_data["assignments"]) == 1
    assignment_id = opt_data["assignments"][0]["id"]

    # Duplicate manual assignment must be rejected with 409 Conflict
    dup_res = client.post(
        f"/api/v1/wars/{war_id}/assignments",
        json={"player_id": player_id, "opponent_id": opp_id, "attack_order": 2},
        headers=leader_headers,
    )
    assert dup_res.status_code == 409

    # 2. Workflow B: AI War Room (without API key -> honest unavailable + verified metrics)
    wr_res = client.post(
        f"/api/v1/wars/{war_id}/war-room/analyze",
        json={"focus_question": "What is our readiness?"},
        headers=leader_headers,
    )
    assert wr_res.status_code == 200
    wr_data = wr_res.json()
    assert wr_data["ai_available"] is False
    assert wr_data["status"] == "unavailable"
    assert wr_data["war_analysis"]["remaining_attacks_total"] == 2

    # 3. Workflow C: Scouting -> Attack Plan -> Record Outcome -> Review Analytics
    scout_res = client.put(
        f"/api/v1/opponents/{opp_id}/scouting",
        json={"layout_type": "anti_3_star", "inferno_modes": "2 multi, 1 single", "key_threats_json": ["Monolith"]},
        headers=leader_headers,
    )
    assert scout_res.status_code == 200

    plan_res = client.post(
        f"/api/v1/wars/{war_id}/strategy/plans",
        json={
            "opponent_id": opp_id,
            "player_id": player_id,
            "town_hall_level": 16,
            "strategy_name": "Root Rider Smash",
            "available_troops": ["Root Rider", "Valkyrie", "Apprentice Warden"],
            "available_spells": ["Rage", "Overgrowth", "Freeze"],
            "hero_availability": ["Barbarian King", "Archer Queen", "Grand Warden", "Royal Champion"],
        },
        headers=leader_headers,
    )
    assert plan_res.status_code == 201
    plan_id = plan_res.json()["id"]

    out_res = client.post(
        f"/api/v1/wars/{war_id}/strategy/outcomes",
        json={
            "opponent_id": opp_id,
            "player_id": player_id,
            "attack_plan_id": plan_id,
            "assignment_id": assignment_id,
            "planned_strategy": "Root Rider Smash",
            "actual_strategy": "Root Rider Smash",
            "stars_achieved": 3,
            "destruction_percentage": 100.0,
        },
        headers=leader_headers,
    )
    assert out_res.status_code == 201

    analytics_res = client.get(f"/api/v1/strategy/analytics?war_id={war_id}", headers=leader_headers)
    assert analytics_res.status_code == 200
    assert analytics_res.json()["total_outcomes"] == 1
    assert analytics_res.json()["avg_stars"] == 3.0

    # Verify health endpoint
    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "healthy"
