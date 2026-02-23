from fastapi.testclient import TestClient


def _setup_full(client: TestClient) -> None:
    """Create request types, team members, and routing rules for request tests."""
    rt = client.post(
        "/api/request-types", json={"name": "NDA request"}
    ).json()
    client.post(
        "/api/request-types", json={"name": "General legal question"}
    )
    tm = client.post(
        "/api/team",
        json={"name": "Sarah Chen", "email": "sarah@example.com"},
    ).json()
    client.post(
        "/api/routing-rules",
        json={"request_type_id": rt["id"], "team_member_id": tm["id"], "priority": 10},
    )


def test_create_request(client: TestClient):
    _setup_full(client)
    resp = client.post(
        "/api/requests",
        json={
            "title": "NDA needed for Acme Corp partnership",
            "description": "We need a mutual non-disclosure agreement with Acme Corp for our upcoming partnership discussions.",
            "requester_name": "Tom Rivera",
            "requester_email": "tom@example.com",
            "requester_department": "Business Development",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "NDA needed for Acme Corp partnership"
    assert data["request_type"] == "NDA request"
    assert data["urgency"] is not None
    assert data["classification_method"] == "fallback"
    assert data["status"] == "new"


def test_create_request_with_routing(client: TestClient):
    _setup_full(client)
    resp = client.post(
        "/api/requests",
        json={
            "title": "NDA for vendor discussion",
            "description": "Need NDA for new vendor talks",
            "requester_name": "Test",
            "requester_email": "test@example.com",
        },
    )
    data = resp.json()
    assert data["assigned_to"] is not None
    assert data["assigned_member_name"] == "Sarah Chen"


def test_list_requests(client: TestClient):
    _setup_full(client)
    client.post(
        "/api/requests",
        json={
            "title": "Request 1",
            "description": "Description",
            "requester_name": "A",
            "requester_email": "a@example.com",
        },
    )
    client.post(
        "/api/requests",
        json={
            "title": "Request 2",
            "description": "Description",
            "requester_name": "B",
            "requester_email": "b@example.com",
        },
    )
    resp = client.get("/api/requests")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_filter_requests_by_status(client: TestClient):
    _setup_full(client)
    create_resp = client.post(
        "/api/requests",
        json={
            "title": "Test",
            "description": "Test request",
            "requester_name": "A",
            "requester_email": "a@example.com",
        },
    )
    req_id = create_resp.json()["id"]
    client.patch(f"/api/requests/{req_id}", json={"status": "in_progress"})

    new_reqs = client.get("/api/requests?status=new").json()
    ip_reqs = client.get("/api/requests?status=in_progress").json()
    assert len(new_reqs) == 0
    assert len(ip_reqs) == 1


def test_update_request_status(client: TestClient):
    _setup_full(client)
    create_resp = client.post(
        "/api/requests",
        json={
            "title": "Test",
            "description": "Test",
            "requester_name": "A",
            "requester_email": "a@example.com",
        },
    )
    req_id = create_resp.json()["id"]

    # Move to in_progress
    resp = client.patch(f"/api/requests/{req_id}", json={"status": "in_progress"})
    assert resp.json()["status"] == "in_progress"

    # Resolve
    resp = client.patch(f"/api/requests/{req_id}", json={"status": "resolved"})
    assert resp.json()["status"] == "resolved"
    assert resp.json()["resolved_at"] is not None


def test_update_request_invalid_status(client: TestClient):
    _setup_full(client)
    create_resp = client.post(
        "/api/requests",
        json={
            "title": "Test",
            "description": "Test",
            "requester_name": "A",
            "requester_email": "a@example.com",
        },
    )
    req_id = create_resp.json()["id"]
    resp = client.patch(f"/api/requests/{req_id}", json={"status": "invalid"})
    assert resp.status_code == 422


def test_cancel_request(client: TestClient):
    _setup_full(client)
    create_resp = client.post(
        "/api/requests",
        json={
            "title": "Test",
            "description": "Test",
            "requester_name": "A",
            "requester_email": "a@example.com",
        },
    )
    req_id = create_resp.json()["id"]
    resp = client.patch(f"/api/requests/{req_id}", json={"status": "cancelled"})
    assert resp.json()["status"] == "cancelled"


def test_get_nonexistent_request(client: TestClient):
    resp = client.get("/api/requests/999")
    assert resp.status_code == 404


def test_request_validation(client: TestClient):
    # Missing required fields
    resp = client.post("/api/requests", json={"title": "Only title"})
    assert resp.status_code == 422

    # Title too long
    resp = client.post(
        "/api/requests",
        json={
            "title": "x" * 300,
            "description": "Test",
            "requester_name": "A",
            "requester_email": "a@example.com",
        },
    )
    assert resp.status_code == 422
