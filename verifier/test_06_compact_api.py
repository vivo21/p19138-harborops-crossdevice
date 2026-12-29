from __future__ import annotations

from django.db import connection
from django.test.utils import CaptureQueriesContext

from verifier.helpers import execute_sql

EXPECTED_COMPACT_KEYS = {
    "id",
    "reference",
    "vessel_name",
    "berth_code",
    "window_start",
    "window_end",
    "status",
    "status_label",
    "priority",
    "priority_label",
    "operator_name",
    "version",
    "detail_url",
}


def test_f_compact_shape_field_trimming_and_order(seeded, client):
    response = client.get("/api/orders/", {"surface": "field"})
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"items", "page", "pages", "total", "per_page", "surface"}
    assert payload["surface"] == "field"
    assert payload["total"] == 27
    assert payload["pages"] == 3
    assert len(payload["items"]) == 10
    for item in payload["items"]:
        assert set(item) == EXPECTED_COMPACT_KEYS
        assert "notes" not in item
        assert "cargo_description" not in item
        assert "berth_name" not in item
        assert "operator" not in item
        assert "updated_at" not in item
        assert "transition_url" not in item
        assert item["detail_url"].endswith(f"/api/orders/{item['id']}/")
    assert [item["reference"][-2:] for item in payload["items"][:6]] == [
        "01",
        "06",
        "08",
        "13",
        "15",
        "21",
    ]
    assert all(item["priority"] == "urgent" for item in payload["items"][:6])


def test_f_compact_filters_validation_and_same_results(seeded, client):
    full = client.get("/api/orders/", {"status": "blocked", "per_page": 20}).json()
    compact = client.get(
        "/api/orders/", {"surface": "field", "status": "blocked", "per_page": 20}
    ).json()
    assert [item["id"] for item in compact["items"]] == [
        item["id"] for item in full["items"]
    ]
    assert compact["total"] == full["total"] == 6
    combined = client.get(
        "/api/orders/",
        {"surface": "field", "status": "blocked", "priority": "urgent"},
    ).json()
    assert combined["total"] == 1
    assert combined["items"][0]["reference"].endswith("-08")
    for params in (
        {"surface": "unknown"},
        {"surface": "field", "status": "unknown"},
        {"surface": "field", "per_page": 0},
        {"surface": "field", "page": 99},
    ):
        error = client.get("/api/orders/", params)
        assert error.status_code == 400, (params, error.status_code)
        assert error.json()["error"] in {"invalid_query", "out_of_range"}


def test_f_compact_etag_conditional_and_invalidation(seeded, client):
    url = "/api/orders/?surface=field"
    first = client.get(url)
    assert first.status_code == 200
    etag = first["ETag"]
    assert etag.startswith('"') and etag.endswith('"') and len(etag) > 10
    assert first["Cache-Control"] == "private, no-cache"
    assert "accept" in first["Vary"].lower()

    cached = client.get(url, HTTP_IF_NONE_MATCH=etag)
    assert cached.status_code == 304
    assert cached.content == b""

    other_page = client.get(
        "/api/orders/?surface=field&page=2", HTTP_IF_NONE_MATCH=etag
    )
    assert other_page.status_code == 200
    assert other_page["ETag"] != etag

    execute_sql(
        "UPDATE dispatch_transferorder SET status = 'working', version = version + 1, "
        "updated_at = NOW() WHERE reference = 'BP-261229-01'"
    )
    changed = client.get(url, HTTP_IF_NONE_MATCH=etag)
    assert changed.status_code == 200
    assert changed["ETag"] != etag
    payload = changed.json()
    assert payload["items"][0]["version"] == 2
    assert payload["items"][0]["status"] == "working"


def test_f_query_budget_and_no_n_plus_one(seeded, client):
    with CaptureQueriesContext(connection) as home_queries:
        response = client.get("/")
    assert response.status_code == 200
    assert len(home_queries) <= 6, len(home_queries)

    with CaptureQueriesContext(connection) as full_queries:
        response = client.get("/api/orders/", {"per_page": 10})
    assert response.status_code == 200
    assert len(full_queries) <= 4, len(full_queries)

    with CaptureQueriesContext(connection) as compact_ten:
        response = client.get("/api/orders/", {"surface": "field", "per_page": 10})
    assert response.status_code == 200
    assert len(compact_ten) <= 4, len(compact_ten)

    with CaptureQueriesContext(connection) as compact_fifty:
        response = client.get("/api/orders/", {"surface": "field", "per_page": 50})
    assert response.status_code == 200
    assert len(compact_fifty) <= 4, len(compact_fifty)
    assert len(compact_fifty) <= len(compact_ten) + 1
