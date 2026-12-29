from __future__ import annotations

import pytest

from verifier.helpers import (
    is_latin_enum_token,
    no_browser_errors,
    visible_orders,
)


def assert_no_horizontal_overflow(page) -> None:
    metrics = page.evaluate(
        "() => ({scrollWidth: document.documentElement.scrollWidth, "
        "bodyWidth: document.body.scrollWidth, innerWidth: window.innerWidth})"
    )
    assert metrics["scrollWidth"] <= metrics["innerWidth"] + 1, metrics
    assert metrics["bodyWidth"] <= metrics["innerWidth"] + 1, metrics


def test_a_desktop_table_and_sidebar(seeded_live, open_page):
    opened = open_page(seeded_live, "desktop")
    page = opened["page"]
    no_browser_errors(opened)
    assert_no_horizontal_overflow(page)
    assert page.locator("[data-sidebar]:visible").count() == 1
    assert page.locator("[data-order-table]:visible").count() == 1
    assert visible_orders(page).count() == 10
    headers = page.locator("[data-order-table] thead th").all_inner_texts()
    for expected in ("任务", "船舶 / 货种", "泊位", "作业窗口", "状态", "优先级", "负责人", "操作"):
        assert expected in headers

    first = visible_orders(page).first
    text = first.inner_text()
    for expected in (
        "BP-261229-01",
        "岚舟 07",
        "A1",
        "东一泊",
        "06:00–08:00",
        "待作业",
        "紧急",
        "林澈",
    ):
        assert expected in text, (expected, text)

    metrics = page.evaluate(
        "() => { const row = document.querySelector('[data-order-id]:not([hidden])'); "
        "return {display: getComputedStyle(row).display}; }"
    )
    assert metrics["display"] in {"table-row", "flex", "grid"}


def test_a_tablet_two_column_blocks_without_sidebar(seeded_live, open_page):
    opened = open_page(seeded_live, "tablet")
    page = opened["page"]
    no_browser_errors(opened)
    assert_no_horizontal_overflow(page)
    assert page.locator("[data-sidebar]:visible").count() == 0
    assert page.locator("[data-bottom-nav]:visible").count() == 0
    orders = visible_orders(page)
    assert orders.count() == 10
    first_display = orders.first.evaluate("(element) => getComputedStyle(element).display")
    assert first_display != "table-row"
    rects = orders.evaluate_all(
        "(elements) => elements.map((element) => { const rect = element.getBoundingClientRect(); "
        "return {x: rect.x, y: rect.y, width: rect.width, height: rect.height}; })"
    )
    paired = False
    for i, left in enumerate(rects):
        for right in rects[i + 1 :]:
            if abs(left["y"] - right["y"]) <= 4 and abs(left["x"] - right["x"]) > 40:
                paired = True
                break
        if paired:
            break
    assert paired, rects


def test_a_phone_single_column_and_bottom_nav(seeded_live, open_page):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    assert_no_horizontal_overflow(page)
    assert page.locator("[data-sidebar]:visible").count() == 0
    orders = visible_orders(page)
    assert orders.count() == 10
    rects = orders.evaluate_all(
        "(elements) => elements.map((element) => { const rect = element.getBoundingClientRect(); "
        "return {x: rect.x, y: rect.y, width: rect.width, height: rect.height}; })"
    )
    assert len({round(item["y"] / 2) for item in rects}) == len(rects), rects

    nav = page.locator("[data-bottom-nav]:visible")
    assert nav.count() == 1
    box = nav.bounding_box()
    assert box is not None and box["height"] >= 56
    assert box["y"] + box["height"] <= 844 + 1
    links = nav.locator("a[href]")
    assert links.all_inner_texts() == ["任务", "阻断", "已完成"]
    assert links.evaluate_all(
        "(elements) => elements.map((element) => element.getAttribute('href'))"
    ) == ["/", "/?status=blocked", "/?status=completed"]
    tasks_link = nav.locator("a[href='/']")
    assert tasks_link.get_attribute("aria-current") == "page"

    page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(150)
    nav_box = nav.bounding_box()
    pagination_box = page.locator("[aria-label='任务分页']").bounding_box()
    footer_box = page.locator(".page-foot").bounding_box()
    assert nav_box and pagination_box and footer_box
    assert pagination_box["y"] + pagination_box["height"] <= nav_box["y"]
    assert footer_box["y"] + footer_box["height"] <= nav_box["y"]


def test_a_visible_status_and_priority_are_localized(seeded_live, open_page):
    for viewport in ("desktop", "tablet", "phone"):
        opened = open_page(seeded_live, viewport)
        page = opened["page"]
        no_browser_errors(opened)
        visible_text = page.locator("body").inner_text().lower()
        assert not is_latin_enum_token(visible_text), (viewport, visible_text)
        for localized in ("待作业", "作业中", "已完成", "已阻断", "紧急", "常规"):
            assert localized in visible_text, (viewport, localized)
