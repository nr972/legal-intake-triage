from fastapi.testclient import TestClient


def test_create_request_type(client: TestClient):
    resp = client.post(
        "/api/request-types",
        json={"name": "Contract review", "description": "Review contracts"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Contract review"
    assert data["is_active"] is True


def test_create_duplicate_request_type(client: TestClient):
    client.post("/api/request-types", json={"name": "NDA request"})
    resp = client.post("/api/request-types", json={"name": "NDA request"})
    assert resp.status_code == 409


def test_list_request_types(client: TestClient):
    client.post("/api/request-types", json={"name": "Type A"})
    client.post("/api/request-types", json={"name": "Type B"})
    resp = client.get("/api/request-types")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_list_request_types_active_only(client: TestClient):
    resp1 = client.post("/api/request-types", json={"name": "Active"})
    resp2 = client.post("/api/request-types", json={"name": "Inactive"})
    client.patch(f"/api/request-types/{resp2.json()['id']}", json={"is_active": False})

    active = client.get("/api/request-types?active_only=true").json()
    all_types = client.get("/api/request-types?active_only=false").json()
    assert len(active) == 1
    assert len(all_types) == 2


def test_get_request_type(client: TestClient):
    create_resp = client.post("/api/request-types", json={"name": "Test"})
    rt_id = create_resp.json()["id"]
    resp = client.get(f"/api/request-types/{rt_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test"


def test_get_nonexistent_request_type(client: TestClient):
    resp = client.get("/api/request-types/999")
    assert resp.status_code == 404


def test_update_request_type(client: TestClient):
    create_resp = client.post("/api/request-types", json={"name": "Old Name"})
    rt_id = create_resp.json()["id"]
    resp = client.patch(f"/api/request-types/{rt_id}", json={"name": "New Name"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "New Name"


def test_delete_request_type_soft_deletes(client: TestClient):
    create_resp = client.post("/api/request-types", json={"name": "To Delete"})
    rt_id = create_resp.json()["id"]
    resp = client.delete(f"/api/request-types/{rt_id}")
    assert resp.status_code == 204

    # Still exists but inactive
    get_resp = client.get(f"/api/request-types/{rt_id}")
    assert get_resp.json()["is_active"] is False
