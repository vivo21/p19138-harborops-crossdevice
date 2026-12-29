from __future__ import annotations

import os
from typing import Any

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

import pytest
from django.core.management import call_command
from playwright.sync_api import sync_playwright

VIEWPORTS: dict[str, dict[str, int]] = {
    "desktop": {"width": 1440, "height": 900},
    "tablet": {"width": 1024, "height": 768},
    "phone": {"width": 390, "height": 844},
}


@pytest.fixture
def seeded(db):
    call_command("seed_demo", "--reset", verbosity=0)
    return None


@pytest.fixture
def seeded_live(transactional_db, live_server):
    call_command("seed_demo", "--reset", verbosity=0)
    return live_server


@pytest.fixture
def seeded_tx(transactional_db):
    call_command("seed_demo", "--reset", verbosity=0)
    return None


@pytest.fixture(scope="session")
def browser():
    channel = os.environ.get("HARBOROPS_BROWSER_CHANNEL", "msedge")
    executable = os.environ.get("HARBOROPS_BROWSER_EXECUTABLE")
    with sync_playwright() as playwright:
        options: dict[str, Any] = {"headless": True}
        if executable:
            options["executable_path"] = executable
        else:
            options["channel"] = channel
        instance = playwright.chromium.launch(**options)
        yield instance
        instance.close()


@pytest.fixture
def open_page(browser):
    contexts = []

    def _open(
        server,
        viewport: str = "phone",
        path: str = "/",
        *,
        headers: dict[str, str] | None = None,
        java_script_enabled: bool = True,
        reduced_motion: str | None = None,
        timezone_id: str = "Asia/Shanghai",
    ):
        context_options: dict[str, Any] = {
            "viewport": VIEWPORTS[viewport],
            "locale": "zh-CN",
            "timezone_id": timezone_id,
            "java_script_enabled": java_script_enabled,
            "extra_http_headers": headers or {},
        }
        if reduced_motion:
            context_options["reduced_motion"] = reduced_motion
        context = browser.new_context(**context_options)
        contexts.append(context)
        page = context.new_page()
        page.set_default_timeout(10000)
        page_errors: list[str] = []
        console_errors: list[str] = []
        failed_responses: list[tuple[int, str]] = []

        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.on(
            "console",
            lambda message: (
                console_errors.append(message.text)
                if message.type == "error" and "favicon" not in message.text.lower()
                else None
            ),
        )
        page.on(
            "response",
            lambda response: (
                failed_responses.append((response.status, response.url))
                if response.status >= 400
                else None
            ),
        )
        page.goto(server.url + path, wait_until="networkidle")
        return {
            "page": page,
            "context": context,
            "page_errors": page_errors,
            "console_errors": console_errors,
            "failed_responses": failed_responses,
        }

    yield _open
    for context in contexts:
        context.close()
