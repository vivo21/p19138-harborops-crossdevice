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
