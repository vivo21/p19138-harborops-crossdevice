from __future__ import annotations

import re

from verifier.helpers import no_browser_errors, visible_orders


def test_g_summary_counts_and_combined_filters(seeded, client):
    home = client.get("/")
    assert home.status_code == 200
    html = home.content.decode()
    for status, count in (
        ("scheduled", 7),
        ("working", 7),
        ("completed", 7),
        ("blocked", 6),
    ):
        assert f'data-summary="{status}">{count}<' in html

    cases = [
        ({"q": "远岫", "per_page": 20}, {"BP-261229-06", "BP-261229-27"}),
        ({"q": "澄云", "per_page": 20}, {"BP-261229-02", "BP-261229-19"}),
        ({"q": "BP-261229-03"}, {"BP-261229-03"}),
        ({"q": "东一泊", "per_page": 20}, {
            "BP-261229-01",
            "BP-261229-07",
            "BP-261229-14",
            "BP-261229-21",
            "BP-261229-27",
        }),
        ({"q": "林澈", "per_page": 20}, {
            "BP-261229-01",
            "BP-261229-07",
            "BP-261229-12",
            "BP-261229-18",
            "BP-261229-23",
        }),
        ({"q": "罐温"}, {"BP-261229-08"}),
        ({"status": "blocked", "priority": "urgent"}, {"BP-261229-08"}),
    ]
    for params, expected in cases:
        response = client.get("/api/orders/", params)
        assert response.status_code == 200, params
        payload = response.json()
        assert {item["reference"] for item in payload["items"]} == expected, params
        assert payload["total"] == len(expected), params


def test_g_order_pagination_and_detail_contract(seeded, client):
    response = client.get("/api/orders/")
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"items", "page", "pages", "total", "per_page"}
    assert [item["reference"][-2:] for item in payload["items"]] == [
        "01",
        "06",
        "08",
        "13",
        "15",
        "21",
        "02",
        "03",
        "04",
        "05",
    ]
    third = client.get("/api/orders/", {"page": 3})
    assert third.status_code == 200
    assert len(third.json()["items"]) == 7
    assert third.json()["page"] == 3
    assert client.get("/api/orders/", {"page": 4}).status_code == 400
    assert client.get("/api/orders/", {"q": "x" * 81}).status_code == 400

    order = payload["items"][0]
    detail = client.get(f"/api/orders/{order['id']}/")
    assert detail.status_code == 200
    full = detail.json()
    assert full["reference"] == "BP-261229-01"
    assert full["operator"]["display_name"] == "林澈"
    assert full["notes"] == "优先靠泊；桥吊 3 号机已就位。"
    assert full["transition_url"].endswith(f"/api/orders/{order['id']}/transition/")
    missing = client.get("/api/orders/999999/")
    assert missing.status_code == 404
    assert missing.json()["error"] == "not_found"


def test_g_healthz(seeded, client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_h_no_javascript_still_lists_and_filters(seeded_live, open_page):
    opened = open_page(seeded_live, "phone", java_script_enabled=False)
    page = opened["page"]
    no_browser_errors(opened)
    assert page.locator("html").get_attribute("lang") == "zh-CN"
    assert visible_orders(page).count() == 10
    assert page.locator("[data-filter-disclosure]").evaluate(
        "(element) => element.open"
    )
    assert page.locator("#filter-status").is_visible()
    page.select_option("#filter-status", "blocked")
    page.get_by_role("button", name="应用筛选").click()
    page.wait_for_url(re.compile(r".*status=blocked.*"))
    page.wait_for_load_state("networkidle")
    assert visible_orders(page).count() == 6
    labels = page.locator(
        "[data-order-id]:visible [data-status-label]"
    ).all_inner_texts()
    assert labels == ["已阻断"] * 6
