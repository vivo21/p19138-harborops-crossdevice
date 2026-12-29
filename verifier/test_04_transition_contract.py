from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import close_old_connections
from django.test import Client

from verifier.helpers import (
    execute_sql,
    fetch_one,
    no_browser_errors,
    wait_for_dialog_title,
)


def post_transition(client, order_id: int, payload: dict, **extra):
    return client.post(
        f"/api/orders/{order_id}/transition/",
        data=json.dumps(payload),
        content_type="application/json",
        **extra,
    )


def order_row(reference: str):
    return fetch_one(
        "SELECT id, version, status FROM dispatch_transferorder WHERE reference = %s",
        [reference],
    )


def test_d_backend_complete_transition_matrix(seeded, client):
    order_id, version, status = order_row("BP-261229-01")
    assert status == "scheduled" and version == 1
    sequence = [
        ("blocked", "已阻断"),
        ("scheduled", "待作业"),
        ("working", "作业中"),
        ("blocked", "已阻断"),
        ("scheduled", "待作业"),
        ("working", "作业中"),
        ("completed", "已完成"),
    ]
    for target, label in sequence:
        response = post_transition(client, order_id, {"to": target, "version": version})
        assert response.status_code == 200, response.content
        payload = response.json()
        assert payload["order"]["status"] == target
        assert payload["order"]["status_label"] == label
        assert payload["message"] == f"状态已更新为「{label}」"
        version += 1
        assert payload["order"]["version"] == version
    row = order_row("BP-261229-01")
    assert row[1] == version and row[2] == "completed"
    invalid = post_transition(client, order_id, {"to": "working", "version": version})
    assert invalid.status_code == 400
    assert invalid.json()["error"] == "invalid_transition"


def test_d_backend_validation_and_version_conflict(seeded, client):
    order_id, version, status = order_row("BP-261229-05")
    assert status == "scheduled"
    cases = [
        {"to": "working", "version": version, "extra": True},
        {"to": "working", "version": True},
        {"to": "unknown", "version": version},
        {"to": "working"},
        {"to": "working", "version": version + 7},
    ]
    statuses = []
    for payload in cases:
        response = post_transition(client, order_id, payload)
        statuses.append((response.status_code, response.json().get("error")))
    assert statuses == [
        (400, "invalid_payload"),
        (400, "invalid_payload"),
        (400, "invalid_payload"),
        (400, "invalid_payload"),
        (409, "version_conflict"),
    ]
    assert order_row("BP-261229-05")[1:] == (1, "scheduled")
    missing = post_transition(client, 999999, {"to": "working", "version": 1})
    assert missing.status_code == 404
    assert missing.json()["error"] == "not_found"


def test_d_backend_csrf_is_required_for_transition(seeded):
    order_id, version, _status = order_row("BP-261229-09")
    strict = Client(enforce_csrf_checks=True)
    rejected = post_transition(strict, order_id, {"to": "working", "version": version})
    assert rejected.status_code == 403
    page = strict.get("/")
    assert page.status_code == 200
    token = strict.cookies["csrftoken"].value
    accepted = post_transition(
        strict,
        order_id,
        {"to": "working", "version": version},
        HTTP_X_CSRFTOKEN=token,
    )
    assert accepted.status_code == 200


def _concurrent_post(order_id: int, version: int) -> int:
    close_old_connections()
    try:
        return post_transition(
            Client(), order_id, {"to": "working", "version": version}
        ).status_code
    finally:
        close_old_connections()


def test_d_backend_concurrent_requests_have_one_winner(seeded_tx):
    order_id, version, status = order_row("BP-261229-09")
    assert status == "scheduled" and version == 1
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: _concurrent_post(order_id, version), range(8)))
    assert sorted(results) == [200] + [409] * 7
    row = order_row("BP-261229-09")
    assert row[1] == 2
    assert row[2] == "working"


def test_d_browser_phone_updates_status_and_syncs_view(seeded_live, open_page):
    opened = open_page(seeded_live, "phone", "/?status=scheduled")
    page = opened["page"]
    no_browser_errors(opened)
    trigger = page.locator("[data-open-order]:visible").first
    order_id = int(trigger.get_attribute("data-open-order"))
    reference = page.locator(
        f"[data-order-id='{order_id}']:visible .ref"
    ).inner_text()
    trigger.click()
    wait_for_dialog_title(page, reference)
    page.wait_for_selector("[data-dialog-fields]:visible")
    assert page.locator("[data-field='status']").inner_text().strip() == "待作业"
    assert page.locator("[data-field='version']").inner_text().strip() == "1"
    actions = page.locator("[data-dialog-actions]:visible button")
    assert actions.all_inner_texts() == ["开始作业", "标记阻断"]

    page.get_by_role("button", name="开始作业").click()
    page.wait_for_function(
        "() => { const t = document.querySelector('[data-toast]'); "
        "return t && !t.hidden && getComputedStyle(t).display !== 'none' "
        "&& t.textContent.includes('状态已更新为「作业中」'); }"
    )
    page.wait_for_function(
        "(id) => Array.from(document.querySelectorAll(`[data-order-id='${id}'] [data-status-label]`))"
        ".some((label) => label.getClientRects().length > 0 "
        "&& label.textContent.trim() === '作业中')",
        arg=str(order_id),
    )
    assert page.locator(
        f"[data-order-id='{order_id}']:visible [data-status-label]"
    ).inner_text() == "作业中"
    assert page.locator("[data-field='status']").inner_text().strip() == "作业中"
    assert page.locator("[data-field='version']").inner_text().strip() == "2"
    assert page.locator("[data-dialog-actions]:visible button").all_inner_texts() == [
        "标记完成",
        "标记阻断",
    ]

    page.get_by_role("button", name="标记完成").click()
    page.wait_for_function(
        "() => { const t = document.querySelector('[data-toast]'); "
        "return t && !t.hidden && t.textContent.includes('状态已更新为「已完成」'); }"
    )
    page.wait_for_function(
        "(id) => Array.from(document.querySelectorAll(`[data-order-id='${id}'] [data-status-label]`))"
        ".some((label) => label.getClientRects().length > 0 "
        "&& label.textContent.trim() === '已完成')",
        arg=str(order_id),
    )
    assert page.locator("[data-field='status']").inner_text().strip() == "已完成"
    assert page.locator("[data-field='version']").inner_text().strip() == "3"
    assert "已完成，无可用操作" in page.locator("[data-dialog-actions]").inner_text()
    assert page.locator("[data-dialog-actions]:visible button").count() == 0
    row = fetch_one(
        "SELECT status, version FROM dispatch_transferorder WHERE id = %s",
        [order_id],
    )
    assert row == ("completed", 3)


def test_d_browser_conflict_preserves_state_then_allows_reread(seeded_live, open_page):
    opened = open_page(seeded_live, "phone", "/?status=scheduled")
    page = opened["page"]
    no_browser_errors(opened)
    trigger = page.locator("[data-open-order]:visible").first
    order_id = int(trigger.get_attribute("data-open-order"))
    reference = page.locator(
        f"[data-order-id='{order_id}']:visible .ref"
    ).inner_text()
    trigger.click()
    wait_for_dialog_title(page, reference)
    page.wait_for_selector("[data-dialog-fields]:visible")

    execute_sql(
        "UPDATE dispatch_transferorder "
        "SET status = %s, version = version + 1, updated_at = NOW() WHERE id = %s",
        ["working", order_id],
    )
    page.get_by_role("button", name="开始作业").click()
    page.wait_for_selector("[data-dialog-error]:visible")
    assert "任务已被其他调度员更新，请刷新后重试" in page.locator(
        "[data-dialog-error]"
    ).inner_text()
    assert page.get_by_role("button", name="重新读取").is_visible()
    assert page.locator(f"[data-order-id='{order_id}']:visible [data-status-label]").inner_text() == "待作业"
    assert page.locator("[data-field='status']").inner_text().strip() == "待作业"
    assert page.locator("[data-field='version']").inner_text().strip() == "1"
    assert page.locator("[data-dialog-actions]:visible button").all_inner_texts() == [
        "开始作业",
        "标记阻断",
    ]
    assert fetch_one(
        "SELECT status, version FROM dispatch_transferorder WHERE id = %s",
        [order_id],
    ) == ("working", 2)

    page.get_by_role("button", name="重新读取").click()
    page.wait_for_function(
        "() => { const status = document.querySelector('[data-field=\"status\"]'); "
        "const version = document.querySelector('[data-field=\"version\"]'); "
        "return status && version && status.textContent.trim() === '作业中' "
        "&& version.textContent.trim() === '2'; }"
    )
    assert not page.locator("[data-dialog-error]").is_visible()
    assert page.locator("[data-field='status']").inner_text().strip() == "作业中"
    assert page.locator("[data-field='version']").inner_text().strip() == "2"
    assert page.locator("[data-dialog-actions]:visible button").all_inner_texts() == [
        "标记完成",
        "标记阻断",
    ]
