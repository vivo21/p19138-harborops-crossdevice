import json
import re

import pytest
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext

from dispatch.models import TransferOrder


@pytest.fixture
def seeded(db):
    call_command("seed_demo", verbosity=0)


@pytest.mark.django_db
def test_home_lists_first_page(seeded, client):
    response = client.get("/")
    assert response.status_code == 200
    html = response.content.decode()
    assert "今日驳运任务" in html
    assert len(re.findall(r'<tr[^>]*data-order-id="', html)) == 10
    assert "BP-261229-01" in html
    assert 'data-hero-picture' in html


@pytest.mark.django_db
def test_status_filter_and_summary(seeded, client):
    response = client.get("/", {"status": "blocked"})
    assert response.status_code == 200
    html = response.content.decode()
    assert len(re.findall(r'<tr[^>]*data-order-id="', html)) == 6
    assert "已阻断" in html
    assert 'data-summary="blocked">6<' in html


@pytest.mark.django_db
def test_api_default_contract_and_urgent_order(seeded, client):
    response = client.get("/api/orders/", {"per_page": 5})
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"items", "page", "pages", "total", "per_page"}
    assert payload["total"] == 27
    assert payload["pages"] == 6
    assert [item["reference"][-2:] for item in payload["items"]] == [
        "01",
        "06",
        "08",
        "13",
        "15",
    ]
    assert payload["items"][0]["priority"] == "urgent"
    assert payload["items"][0]["status_label"] == "待作业"
    assert payload["items"][0]["berth_name"] == "东一泊"


@pytest.mark.django_db
def test_api_rejects_unknown_status_and_page(seeded, client):
    assert client.get("/api/orders/", {"status": "unknown"}).status_code == 400
    assert client.get("/api/orders/", {"page": "not-a-number"}).status_code == 400
    assert client.get("/api/orders/", {"per_page": 51}).status_code == 400


@pytest.mark.django_db
def test_transition_happy_path_increments_version(seeded, client):
    order = TransferOrder.objects.get(reference="BP-261229-01")
    response = client.post(
        f"/api/orders/{order.pk}/transition/",
        data=json.dumps({"to": "working", "version": order.version}),
        content_type="application/json",
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["order"]["status"] == "working"
    assert payload["order"]["version"] == 2
    assert payload["message"] == "状态已更新为「作业中」"
    order.refresh_from_db()
    assert order.status == "working"
    assert order.version == 2


@pytest.mark.django_db
def test_transition_stale_version_is_conflict(seeded, client):
    order = TransferOrder.objects.get(reference="BP-261229-01")
    response = client.post(
        f"/api/orders/{order.pk}/transition/",
        data=json.dumps({"to": "working", "version": order.version + 4}),
        content_type="application/json",
    )
    assert response.status_code == 409
    assert response.json()["error"] == "version_conflict"
    order.refresh_from_db()
    assert order.status == "scheduled"
    assert order.version == 1


@pytest.mark.django_db
def test_transition_rejects_completed_order(seeded, client):
    order = TransferOrder.objects.get(reference="BP-261229-03")
    response = client.post(
        f"/api/orders/{order.pk}/transition/",
        data=json.dumps({"to": "working", "version": order.version}),
        content_type="application/json",
    )
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_transition"


@pytest.mark.django_db
def test_invalid_json_is_rejected(seeded, client):
    order = TransferOrder.objects.get(reference="BP-261229-01")
    response = client.post(
        f"/api/orders/{order.pk}/transition/",
        data="{not-json",
        content_type="application/json",
    )
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_payload"


@pytest.mark.django_db
def test_healthz_checks_database(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


@pytest.mark.django_db
def test_home_query_budget(seeded, client):
    with CaptureQueriesContext(connection) as captured:
        response = client.get("/")
    assert response.status_code == 200
    assert len(captured) <= 4
