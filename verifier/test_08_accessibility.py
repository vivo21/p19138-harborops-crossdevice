from __future__ import annotations

from verifier.helpers import no_browser_errors, wait_for_dialog_title


def test_g_phone_touch_targets_outside_and_inside_dialog(seeded_live, open_page):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    page.locator("[data-filter-disclosure] summary").click()
    measurements = page.locator("a[href], button, summary, input, select").evaluate_all(
        """(elements) => elements.flatMap((element) => {
          const style = getComputedStyle(element);
          const rect = element.getBoundingClientRect();
          if (style.display === 'none' || style.visibility === 'hidden' || rect.width === 0 || rect.height === 0) return [];
          if (rect.bottom <= 0 || rect.top >= window.innerHeight || rect.right <= 0 || rect.left >= window.innerWidth) return [];
          return [{tag: element.tagName, text: (element.innerText || element.getAttribute('aria-label') || element.name || '').trim().slice(0, 40), width: rect.width, height: rect.height}];
        })"""
    )
    assert measurements
    too_small = [
        item for item in measurements if item["width"] < 44 or item["height"] < 44
    ]
    assert too_small == [], too_small

    page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(120)
    bottom_measurements = page.locator(
        "a[href], button, summary, input, select"
    ).evaluate_all(
        """(elements) => elements.flatMap((element) => {
          const style = getComputedStyle(element);
          const rect = element.getBoundingClientRect();
          if (style.display === 'none' || style.visibility === 'hidden' || rect.width === 0 || rect.height === 0) return [];
          if (rect.bottom <= 0 || rect.top >= window.innerHeight || rect.right <= 0 || rect.left >= window.innerWidth) return [];
          return [{tag: element.tagName, text: (element.innerText || element.getAttribute('aria-label') || element.name || '').trim().slice(0, 40), width: rect.width, height: rect.height}];
        })"""
    )
    assert any(item["text"] in {"上一页", "下一页"} for item in bottom_measurements)
    too_small_bottom = [
        item
        for item in bottom_measurements
        if item["width"] < 44 or item["height"] < 44
    ]
    assert too_small_bottom == [], too_small_bottom
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(80)

    trigger = page.locator("[data-open-order]:visible").first
    order_id = trigger.get_attribute("data-open-order")
    reference = page.locator(
        f"[data-order-id='{order_id}']:visible .ref"
    ).inner_text()
    trigger.click()
    wait_for_dialog_title(page, reference)
    page.wait_for_selector("[data-dialog-fields]:visible")
    dialog_measurements = page.locator(
        "[data-order-dialog] a[href], [data-order-dialog] button, "
        "[data-order-dialog] input, [data-order-dialog] select"
    ).evaluate_all(
        """(elements) => elements.flatMap((element) => {
          const style = getComputedStyle(element);
          const rect = element.getBoundingClientRect();
          if (style.display === 'none' || style.visibility === 'hidden' || rect.width === 0 || rect.height === 0) return [];
          return [{text: (element.innerText || element.getAttribute('aria-label') || '').trim(), width: rect.width, height: rect.height}];
        })"""
    )
    too_small_dialog = [
        item for item in dialog_measurements if item["width"] < 44 or item["height"] < 44
    ]
    assert too_small_dialog == [], too_small_dialog


def test_g_keyboard_focus_has_visible_outline(seeded_live, open_page):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    trigger = page.locator("[data-open-order]:visible").first
    trigger.focus()
    page.keyboard.press("Tab")
    page.keyboard.press("Shift+Tab")
    assert page.evaluate(
        "() => document.activeElement && document.activeElement.hasAttribute('data-open-order')"
    )
    style = trigger.evaluate(
        """(element) => { const style = getComputedStyle(element); return {
          focusVisible: element.matches(':focus-visible'),
          outlineStyle: style.outlineStyle,
          outlineWidth: parseFloat(style.outlineWidth),
          boxShadow: style.boxShadow
        }; }"""
    )
    assert style["focusVisible"] is True, style
    has_outline = style["outlineStyle"] != "none" and style["outlineWidth"] >= 2
    has_shadow = style["boxShadow"] not in {"none", ""}
    assert has_outline or has_shadow, style


def test_g_form_controls_have_accessible_names(seeded_live, open_page):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    page.locator("[data-filter-disclosure] summary").click()
    for selector in ("#filter-q", "#filter-status", "#filter-priority"):
        locator = page.locator(selector)
        assert locator.is_visible()
        name = locator.evaluate(
            """(element) => {
              if (element.getAttribute('aria-label')) return element.getAttribute('aria-label');
              if (element.id) { const label = document.querySelector(`label[for="${element.id}"]`); if (label) return label.textContent.trim(); }
              const wrapping = element.closest('label'); return wrapping ? wrapping.textContent.trim() : '';
            }"""
        )
        assert name, selector
    assert page.locator("[data-bottom-nav]:visible").get_attribute("aria-label")
    assert page.locator("[aria-label='任务分页']").count() == 1
    assert page.locator("[data-order-dialog]").get_attribute("aria-labelledby")
