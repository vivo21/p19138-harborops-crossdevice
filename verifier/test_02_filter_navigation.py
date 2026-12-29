from __future__ import annotations

import re
from urllib.parse import quote

from verifier.helpers import no_browser_errors, visible_orders


def disclosure_open(page) -> bool:
    return bool(
        page.locator("[data-filter-disclosure]").evaluate("(element) => element.open")
    )


def test_b_desktop_filter_is_visible_by_default(seeded_live, open_page):
    opened = open_page(seeded_live, "desktop")
    page = opened["page"]
    no_browser_errors(opened)
    assert disclosure_open(page)
    assert page.locator("#filter-q").is_visible()
    assert page.locator("#filter-status").is_visible()
    assert page.locator("#filter-priority").is_visible()
    assert page.get_by_role("button", name="应用筛选").is_visible()
    assert page.get_by_role("link", name="清除", exact=True).is_visible()


def test_b_phone_filter_toggle_and_submit(seeded_live, open_page):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    assert not disclosure_open(page)
    assert not page.locator("#filter-status").is_visible()
    page.locator("[data-filter-disclosure] summary").click()
    assert disclosure_open(page)
    assert page.locator("#filter-status").is_visible()
    page.select_option("#filter-status", "blocked")
    page.get_by_role("button", name="应用筛选").click()
    page.wait_for_url(re.compile(r".*status=blocked.*"))
    page.wait_for_load_state("networkidle")
    assert disclosure_open(page)
    assert visible_orders(page).count() == 6
    labels = page.locator(
        "[data-order-id]:visible [data-status-label]"
    ).all_inner_texts()
    assert labels == ["已阻断"] * 6
    active = page.locator(
        "[data-bottom-nav]:visible a[aria-current='page']"
    ).inner_text()
    assert active == "阻断"


def test_b_phone_filter_auto_opens_when_url_has_filter(seeded_live, open_page):
    opened = open_page(seeded_live, "phone", "/?status=blocked")
    page = opened["page"]
    no_browser_errors(opened)
    assert disclosure_open(page)
    assert page.locator("#filter-status").is_visible()
    assert page.locator("#filter-status").input_value() == "blocked"
    assert visible_orders(page).count() == 6


def test_b_bottom_nav_blocked_link_keeps_current_state(seeded_live, open_page):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    page.locator("[data-bottom-nav]:visible a", has_text="阻断").click()
    page.wait_for_url(re.compile(r".*status=blocked.*"))
    page.wait_for_load_state("networkidle")
    assert visible_orders(page).count() == 6
    assert page.locator(
        "[data-bottom-nav]:visible a[aria-current='page']"
    ).inner_text() == "阻断"
    assert page.locator("[data-order-id]:visible [data-status-label]").all_inner_texts() == [
        "已阻断"
    ] * 6


def test_b_empty_state_at_phone(seeded_live, open_page):
    opened = open_page(
        seeded_live, "phone", f"/?q={quote('没有这艘船')}"
    )
    page = opened["page"]
    no_browser_errors(opened)
    assert visible_orders(page).count() == 0
    assert page.get_by_text("没有符合条件的任务").is_visible()
    assert page.get_by_role("link", name="清除筛选").is_visible()
    assert page.locator("[data-filter-disclosure]").evaluate(
        "(element) => element.open"
    )


def test_b_pagination_preserves_query_and_changes_page(seeded_live, open_page):
    opened = open_page(seeded_live, "phone", "/?q=BP-261229")
    page = opened["page"]
    no_browser_errors(opened)
    first_page = page.locator("[data-order-id]:visible .ref").all_inner_texts()
    assert len(first_page) == 10
    next_link = page.locator("[aria-label='任务分页'] a[rel='next']")
    assert next_link.is_visible()
    next_link.click()
    page.wait_for_url(re.compile(r".*q=BP-261229.*page=2.*"))
    page.wait_for_load_state("networkidle")
    second_page = page.locator("[data-order-id]:visible .ref").all_inner_texts()
    assert len(second_page) == 10
    assert set(first_page).isdisjoint(second_page)
    assert "第 2 / 3 页" in page.locator(".page-status").inner_text()
