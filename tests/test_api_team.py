from fastapi.testclient import TestClient


def test_create_team_member(client: TestClient):
    resp = client.post(
        "/api/team",
        json={
            "name": "Sarah Chen",
            "email": "sarah@example.com",
            "specialties": ["Contract review"],
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Sarah Chen"
    assert data["email"] == "sarah@example.com"
    assert data["specialties"] == ["Contract review"]
    assert data["is_active"] is True


def test_create_duplicate_email(client: TestClient):
    client.post("/api/team", json={"name": "A", "email": "a@example.com"})
    resp = client.post("/api/team", json={"name": "B", "email": "a@example.com"})
    assert resp.status_code == 409


def test_list_team_members(client: TestClient):
    client.post("/api/team", json={"name": "A", "email": "a@example.com"})
    client.post("/api/team", json={"name": "B", "email": "b@example.com"})
    resp = client.get("/api/team")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_update_team_member(client: TestClient):
    create_resp = client.post(
        "/api/team", json={"name": "Old Name", "email": "test@example.com"}
    )
    member_id = create_resp.json()["id"]
    resp = client.patch(f"/api/team/{member_id}", json={"name": "New Name"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "New Name"


def test_soft_delete_team_member(client: TestClient):
    create_resp = client.post(
        "/api/team", json={"name": "Delete Me", "email": "del@example.com"}
    )
    member_id = create_resp.json()["id"]
    resp = client.delete(f"/api/team/{member_id}")
    assert resp.status_code == 204

    get_resp = client.get(f"/api/team/{member_id}")
    assert get_resp.json()["is_active"] is False


def test_invalid_email(client: TestClient):
    resp = client.post(
        "/api/team", json={"name": "Test", "email": "not-an-email"}
    )
    assert resp.status_code == 422
