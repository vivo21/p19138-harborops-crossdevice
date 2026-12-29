from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

from django.db import connection


class TagCollector(HTMLParser):
    def __init__(self, tag_name: str):
        super().__init__(convert_charrefs=True)
        self.tag_name = tag_name
        self.tags: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == self.tag_name:
            self.tags.append(dict(attrs))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)


def collect_tags(html: str, tag_name: str) -> list[dict[str, str | None]]:
    parser = TagCollector(tag_name)
    parser.feed(html)
    return parser.tags


def srcset_widths(value: str) -> dict[int, str]:
    result: dict[int, str] = {}
    for part in value.split(","):
        fields = part.strip().split()
        if len(fields) >= 2 and fields[-1].endswith("w"):
            result[int(fields[-1][:-1])] = fields[0]
    return result


def visible_orders(page):
    return page.locator("[data-order-id]:visible")


def visible_ids(page) -> list[str]:
    return page.locator("[data-order-id]:visible").evaluate_all(
        "(elements) => elements.map((element) => element.getAttribute('data-order-id'))"
    )


def wait_for_dialog(page) -> None:
    page.wait_for_function(
        "() => { const d = document.querySelector('[data-order-dialog]'); return d && d.open === true; }"
    )


def wait_for_dialog_title(page, reference: str) -> None:
    page.wait_for_function(
        "(reference) => { const t = document.querySelector('[data-dialog-title]'); "
        "return t && t.textContent.includes('任务详情 · ' + reference); }",
        arg=reference,
    )


def dialog_field(page, name: str) -> str:
    return page.locator(f'[data-field="{name}"]').inner_text().strip()


def execute_sql(sql: str, params: list[Any] | tuple[Any, ...] | None = None) -> None:
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])


def fetch_one(sql: str, params: list[Any] | tuple[Any, ...] | None = None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])
        return cursor.fetchone()


def path_of(url: str) -> str:
    parsed = urlparse(url)
    return parsed.path


def no_browser_errors(opened: dict[str, Any]) -> None:
    assert opened["page_errors"] == [], f"uncaught page errors: {opened['page_errors']}"
    assert opened["console_errors"] == [], f"console errors: {opened['console_errors']}"
    assert opened["failed_responses"] == [], f"failed responses: {opened['failed_responses']}"


def is_latin_enum_token(text: str) -> bool:
    return bool(re.search(r"\b(?:scheduled|working|completed|blocked|urgent|normal)\b", text))
