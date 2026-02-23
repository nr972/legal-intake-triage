from fastapi.testclient import TestClient


def _setup_type_and_member(client: TestClient) -> tuple[int, int]:
    """Helper to create a request type and team member for routing tests."""
    rt = client.post(
        "/api/request-types", json={"name": "Contract review"}
    ).json()
    tm = client.post(
        "/api/team",
        json={"name": "Sarah Chen", "email": "sarah@example.com"},
    ).json()
    return rt["id"], tm["id"]


def test_create_routing_rule(client: TestClient):
    rt_id, tm_id = _setup_type_and_member(client)
    resp = client.post(
        "/api/routing-rules",
        json={"request_type_id": rt_id, "team_member_id": tm_id, "priority": 10},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["request_type_id"] == rt_id
    assert data["team_member_id"] == tm_id
    assert data["priority"] == 10
    assert data["request_type_name"] == "Contract review"
    assert data["team_member_name"] == "Sarah Chen"


def test_create_routing_rule_invalid_type(client: TestClient):
    tm = client.post(
        "/api/team", json={"name": "Test", "email": "t@example.com"}
    ).json()
    resp = client.post(
        "/api/routing-rules",
        json={"request_type_id": 999, "team_member_id": tm["id"]},
    )
    assert resp.status_code == 404


def test_list_routing_rules(client: TestClient):
    rt_id, tm_id = _setup_type_and_member(client)
    client.post(
        "/api/routing-rules",
        json={"request_type_id": rt_id, "team_member_id": tm_id},
    )
    resp = client.get("/api/routing-rules")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_update_routing_rule(client: TestClient):
    rt_id, tm_id = _setup_type_and_member(client)
    create_resp = client.post(
        "/api/routing-rules",
        json={"request_type_id": rt_id, "team_member_id": tm_id, "priority": 5},
    )
    rule_id = create_resp.json()["id"]
    resp = client.put(
        f"/api/routing-rules/{rule_id}", json={"priority": 20}
    )
    assert resp.status_code == 200
    assert resp.json()["priority"] == 20


def test_delete_routing_rule(client: TestClient):
    rt_id, tm_id = _setup_type_and_member(client)
    create_resp = client.post(
        "/api/routing-rules",
        json={"request_type_id": rt_id, "team_member_id": tm_id},
    )
    rule_id = create_resp.json()["id"]
    resp = client.delete(f"/api/routing-rules/{rule_id}")
    assert resp.status_code == 204

    # Verify it's gone
    list_resp = client.get("/api/routing-rules")
    assert len(list_resp.json()) == 0
