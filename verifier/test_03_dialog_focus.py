from __future__ import annotations

from verifier.helpers import (
    dialog_field,
    no_browser_errors,
    wait_for_dialog,
    wait_for_dialog_title,
)


def first_trigger(page):
    trigger = page.locator("[data-open-order]:visible").first
    order_id = trigger.get_attribute("data-open-order")
    assert order_id
    reference = page.locator(
        f"[data-order-id='{order_id}']:visible .ref"
    ).inner_text()
    return trigger, order_id, reference


def dialog_metrics(page) -> dict[str, float]:
    return page.locator("[data-order-dialog]").evaluate(
        "(dialog) => { const rect = dialog.getBoundingClientRect(); "
        "return {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom, "
        "width: rect.width, height: rect.height, "
        "viewportWidth: document.documentElement.clientWidth, "
        "viewportHeight: window.innerHeight}; }"
    )


def focus_is_inside_dialog(page) -> bool:
    return bool(
        page.evaluate(
            "() => { const dialog = document.querySelector('[data-order-dialog]'); "
            "return !!dialog && dialog.contains(document.activeElement); }"
        )
    )


def test_c_phone_dialog_is_fullscreen_with_complete_fields(seeded_live, open_page):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    trigger, order_id, reference = first_trigger(page)
    trigger.click()
    wait_for_dialog(page)
    wait_for_dialog_title(page, reference)
    page.wait_for_selector("[data-dialog-fields]:visible")
    assert dialog_field(page, "reference") == reference
    assert dialog_field(page, "vessel_name") == "岚舟 07"
    assert "A1" in dialog_field(page, "berth") and "东一泊" in dialog_field(page, "berth")
    assert "06:00" in dialog_field(page, "window") and "08:00" in dialog_field(page, "window")
    assert dialog_field(page, "status") == "待作业"
    assert dialog_field(page, "priority") == "紧急"
    assert dialog_field(page, "operator") == "林澈"
    assert "集装箱" in dialog_field(page, "cargo") and "620" in dialog_field(page, "cargo")
    assert dialog_field(page, "notes") == "优先靠泊；桥吊 3 号机已就位。"
    assert dialog_field(page, "version") == "1"
    metrics = dialog_metrics(page)
    assert metrics["width"] >= metrics["viewportWidth"] - 16
    assert metrics["height"] >= metrics["viewportHeight"] - 16
    assert metrics["left"] <= 8
    assert metrics["top"] <= 8
    assert metrics["viewportWidth"] - metrics["right"] <= 8
    assert metrics["viewportHeight"] - metrics["bottom"] <= 8
    page.wait_for_function(
        "() => { const d = document.querySelector('[data-order-dialog]'); "
        "return d && d.contains(document.activeElement); }"
    )
    assert focus_is_inside_dialog(page)


def test_c_desktop_dialog_is_right_sheet(seeded_live, open_page):
    opened = open_page(seeded_live, "desktop")
    page = opened["page"]
    no_browser_errors(opened)
    trigger, _order_id, reference = first_trigger(page)
    trigger.click()
    wait_for_dialog(page)
    wait_for_dialog_title(page, reference)
    page.wait_for_selector("[data-dialog-fields]:visible")
    metrics = dialog_metrics(page)
    assert 400 <= metrics["width"] <= 460
    assert metrics["right"] >= metrics["viewportWidth"] - 2
    assert metrics["height"] >= metrics["viewportHeight"] - 2
    assert metrics["left"] > metrics["viewportWidth"] * 0.5


def test_c_dialog_window_uses_asia_shanghai_in_utc_browser(seeded_live, open_page):
    opened = open_page(
        seeded_live,
        "phone",
        timezone_id="UTC",
    )
    page = opened["page"]
    no_browser_errors(opened)
    trigger, order_id, reference = first_trigger(page)
    list_text = page.locator(
        f"[data-order-id='{order_id}']:visible"
    ).inner_text()
    assert "06:00–08:00" in list_text
    trigger.click()
    wait_for_dialog(page)
    wait_for_dialog_title(page, reference)
    page.wait_for_selector("[data-dialog-fields]:visible")
    assert dialog_field(page, "window") == "06:00–08:00"


def test_c_dialog_read_failure_shows_error_without_stuck_loading(
    seeded_live, open_page
):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    trigger, order_id, _reference = first_trigger(page)
    page.route(
        f"**/api/orders/{order_id}/",
        lambda route: route.fulfill(
            status=500,
            content_type="application/json",
            body='{"error":"internal_error"}',
        ),
    )
    trigger.click()
    wait_for_dialog(page)
    page.wait_for_selector("[data-dialog-error]:visible")
    assert "读取任务失败，请稍后重试。" in page.locator(
        "[data-dialog-error]"
    ).inner_text()
    assert page.get_by_role("button", name="重新读取").is_visible()
    assert not page.locator("[data-dialog-loading]").is_visible()
    assert not page.locator("[data-dialog-fields]").is_visible()
    assert page.locator("[data-order-dialog]").evaluate(
        "(dialog) => dialog.open === true"
    )
    assert opened["page_errors"] == []


def test_c_unassigned_operator_and_multiline_notes(seeded_live, open_page):
    opened = open_page(seeded_live, "phone", "/?q=BP-261229-06")
    page = opened["page"]
    no_browser_errors(opened)
    trigger, order_id, reference = first_trigger(page)
    assert reference == "BP-261229-06"
    card_text = page.locator(
        f"[data-order-id='{order_id}']:visible"
    ).inner_text()
    assert "未分配" in card_text
    trigger.click()
    wait_for_dialog(page)
    wait_for_dialog_title(page, reference)
    page.wait_for_selector("[data-dialog-fields]:visible")
    assert dialog_field(page, "operator") == "未分配"
    notes = dialog_field(page, "notes")
    lines = notes.splitlines()
    assert len(lines) >= 4, notes
    assert "负责人待分配" in notes
    assert "若潮位超过警戒线" in notes
    assert len(notes) >= 80, len(notes)


def test_c_keyboard_focus_trap_escape_and_focus_return(seeded_live, open_page):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    trigger, order_id, reference = first_trigger(page)
    trigger.focus()
    page.keyboard.press("Enter")
    wait_for_dialog(page)
    wait_for_dialog_title(page, reference)
    page.wait_for_function(
        "() => { const d = document.querySelector('[data-order-dialog]'); "
        "return d && d.contains(document.activeElement); }"
    )
    for _ in range(12):
        page.keyboard.press("Tab")
        assert focus_is_inside_dialog(page)
    page.keyboard.press("Escape")
    page.wait_for_function(
        "() => { const d = document.querySelector('[data-order-dialog]'); return !d || d.open === false; }"
    )
    returned = page.evaluate(
        "() => document.activeElement && document.activeElement.getAttribute('data-open-order')"
    )
    assert returned == order_id


def test_c_close_button_returns_focus(seeded_live, open_page):
    opened = open_page(seeded_live, "tablet")
    page = opened["page"]
    no_browser_errors(opened)
    trigger, order_id, reference = first_trigger(page)
    trigger.click()
    wait_for_dialog(page)
    wait_for_dialog_title(page, reference)
    page.locator("[data-dialog-close]").click()
    page.wait_for_function(
        "() => { const d = document.querySelector('[data-order-dialog]'); return !d || d.open === false; }"
    )
    returned = page.evaluate(
        "() => document.activeElement && document.activeElement.getAttribute('data-open-order')"
    )
    assert returned == order_id
