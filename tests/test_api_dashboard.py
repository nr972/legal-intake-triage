from fastapi.testclient import TestClient


def test_stats_empty(client: TestClient):
    resp = client.get("/api/dashboard/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_requests"] == 0
    assert data["queue_depth"] == 0


def test_stats_with_data(seeded_client: TestClient):
    resp = seeded_client.get("/api/dashboard/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_requests"] > 0
    assert data["queue_depth"] >= 0
    assert "new" in data["by_status"] or "resolved" in data["by_status"]


def test_volume_by_type_empty(client: TestClient):
    resp = client.get("/api/dashboard/volume-by-type")
    assert resp.status_code == 200
    assert resp.json() == []


def test_volume_by_type_with_data(seeded_client: TestClient):
    resp = seeded_client.get("/api/dashboard/volume-by-type")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) > 0
    assert all("request_type" in item and "count" in item for item in data)


def test_cycle_times_empty(client: TestClient):
    resp = client.get("/api/dashboard/cycle-times")
    assert resp.status_code == 200
    assert resp.json() == []


def test_cycle_times_with_data(seeded_client: TestClient):
    resp = seeded_client.get("/api/dashboard/cycle-times")
    assert resp.status_code == 200
    data = resp.json()
    # Seeded data has resolved requests, so cycle times should be computed
    assert len(data) > 0
    for item in data:
        assert "request_type" in item
        assert "avg_hours" in item
        assert item["avg_hours"] >= 0
        assert "count" in item
        assert item["count"] > 0
