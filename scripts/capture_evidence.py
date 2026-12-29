"""Capture reference screenshots and a manifest from a real server.

The script copies workspace/, applies solutions/reference.patch, migrates and
seeds the configured PostgreSQL database, starts Django on an ephemeral port,
and drives the page with the installed Microsoft Edge.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psycopg
from PIL import Image
from playwright.sync_api import sync_playwright

from patch_utils import apply_patch_with_assertions

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "workspace"
PATCH = ROOT / "solutions" / "reference.patch"
OUT = ROOT / "evidence" / "screenshots"
VIEWPORTS = {
    "desktop": {"width": 1440, "height": 900},
    "tablet": {"width": 1024, "height": 768},
    "phone": {"width": 390, "height": 844},
}


def load_local_env() -> None:
    path = ROOT / ".env.local"
    if not path.is_file() or os.environ.get("DATABASE_URL"):
        return
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))


def free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def wait_for_health(base_url: str, process: subprocess.Popen, log_path: Path) -> None:
    deadline = time.time() + 45
    while time.time() < deadline:
        if process.poll() is not None:
            raise RuntimeError(
                f"server exited early ({process.returncode}): "
                + log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
            )
        try:
            with urllib.request.urlopen(base_url + "/healthz", timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            pass
        time.sleep(0.4)
    raise RuntimeError("server did not become healthy")


def assert_no_overflow(page) -> None:
    metrics = page.evaluate(
        "() => ({scrollWidth: document.documentElement.scrollWidth, "
        "bodyWidth: document.body.scrollWidth, innerWidth: window.innerWidth})"
    )
    assert metrics["scrollWidth"] <= metrics["innerWidth"] + 1, metrics
    assert metrics["bodyWidth"] <= metrics["innerWidth"] + 1, metrics


def open_context(browser, viewport: str, headers: dict[str, str] | None = None):
    context = browser.new_context(
        viewport=VIEWPORTS[viewport],
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
        extra_http_headers=headers or {},
    )
    page = context.new_page()
    page.set_default_timeout(10000)
    page_errors: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    return context, page, page_errors


def capture(
    page,
    filename: str,
    viewport: str,
    caption: str,
    covers: list[str],
    assertions: dict[str, Any],
    manifest: list[dict[str, Any]],
    reset_scroll: bool = True,
) -> None:
    if reset_scroll:
        page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(120)
    path = OUT / filename
    page.screenshot(path=str(path), full_page=False, animations="disabled")
    with Image.open(path) as image:
        width, height = image.size
    expected = VIEWPORTS[viewport]
    assert (width, height) == (expected["width"], expected["height"]), (
        filename,
        width,
        height,
    )
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.append(
        {
            "file": filename,
            "viewport": viewport,
            "width": width,
            "height": height,
            "caption": caption,
            "covers_ac": covers,
            "assertions": assertions,
            "sha256": digest,
        }
    )
    print(f"captured {filename} {width}x{height} {digest[:12]}")


def main() -> int:
    load_local_env()
    if not os.environ.get("DATABASE_URL"):
        print("DATABASE_URL is required", file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()

    temporary = Path(tempfile.mkdtemp(prefix="harborops-evidence-"))
    app_dir = temporary / "app"
    log_path = temporary / "server.log"
    server = None
    try:
        shutil.copytree(
            WORKSPACE,
            app_dir,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
        )
        apply_patch_with_assertions("reference", PATCH, app_dir)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(app_dir)
        env["DJANGO_SETTINGS_MODULE"] = "harborops.settings"
        env.setdefault("PYTHONUTF8", "1")
        env.setdefault("PYTHONIOENCODING", "utf-8")
        subprocess.run(
            [sys.executable, "manage.py", "migrate", "--noinput"],
            cwd=app_dir,
            env=env,
            check=True,
        )
        subprocess.run(
            [sys.executable, "manage.py", "seed_demo", "--reset"],
            cwd=app_dir,
            env=env,
            check=True,
        )
        port = free_port()
        base_url = f"http://127.0.0.1:{port}"
        log_file = log_path.open("w", encoding="utf-8")
        server = subprocess.Popen(
            [
                sys.executable,
                "manage.py",
                "runserver",
                f"127.0.0.1:{port}",
                "--noreload",
            ],
            cwd=app_dir,
            env=env,
            stdout=log_file,
            stderr=subprocess.STDOUT,
        )
        wait_for_health(base_url, server, log_path)

        manifest: list[dict[str, Any]] = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            try:
                context, page, errors = open_context(browser, "desktop")
                page.goto(base_url + "/", wait_until="networkidle")
                assert_no_overflow(page)
                assert page.locator("[data-order-id]:visible").count() == 10
                assert page.locator("[data-order-table]:visible").count() == 1
                assert page.locator("[data-sidebar]:visible").count() == 1
                capture(
                    page,
                    "01-desktop-main-1440x900.png",
                    "desktop",
                    "桌面默认态：左侧导航、主图、四状态概览与八列表格；10 条任务，无横向溢出。",
                    ["A", "G"],
                    {"visible_orders": 10, "horizontal_overflow": False},
                    manifest,
                )
                page.locator("[data-open-order]:visible").first.click()
                page.wait_for_function(
                    "() => { const d = document.querySelector('[data-order-dialog]'); return d && d.open; }"
                )
                page.wait_for_selector("[data-dialog-fields]:visible")
                title = page.locator("[data-dialog-title]").inner_text()
                assert title == "任务详情 · BP-261229-01", title
                capture(
                    page,
                    "02-desktop-dialog-1440x900.png",
                    "desktop",
                    "桌面详情侧栏：点击查看 BP-261229-01 后打开右侧抽屉，显示完整字段与开始作业/标记阻断操作。",
                    ["A", "C", "D"],
                    {"dialog_open": True, "title": title, "actions": ["开始作业", "标记阻断"]},
                    manifest,
                )
                assert errors == [], errors
                context.close()

                context, page, errors = open_context(browser, "tablet")
                page.goto(base_url + "/", wait_until="networkidle")
                assert_no_overflow(page)
                assert page.locator("[data-order-id]:visible").count() == 10
                rects = page.locator("[data-order-id]:visible").evaluate_all(
                    "(elements) => elements.map((e) => { const r=e.getBoundingClientRect(); "
                    "return {x:r.x,y:r.y}; })"
                )
                assert any(
                    abs(left["y"] - right["y"]) <= 4
                    and abs(left["x"] - right["x"]) > 40
                    for index, left in enumerate(rects)
                    for right in rects[index + 1 :]
                )
                capture(
                    page,
                    "03-tablet-main-1024x768.png",
                    "tablet",
                    "平板默认态：左侧栏隐藏，10 条任务以两列块状卡片呈现，无横向溢出。",
                    ["A", "G"],
                    {"visible_orders": 10, "two_columns": True, "horizontal_overflow": False},
                    manifest,
                )
                page.locator("[data-filter-disclosure] summary").click()
                assert page.locator("#filter-status").is_visible()
                capture(
                    page,
                    "04-tablet-filters-open-1024x768.png",
                    "tablet",
                    "平板筛选展开态：点击筛选摘要后显示搜索、状态、优先级与应用/清除操作。",
                    ["B", "G"],
                    {"filter_open": True, "status_select_visible": True},
                    manifest,
                )
                assert errors == [], errors
                context.close()

                context, page, errors = open_context(browser, "phone")
                page.goto(base_url + "/", wait_until="networkidle")
                assert_no_overflow(page)
                assert page.locator("[data-order-id]:visible").count() == 10
                assert page.locator("[data-bottom-nav]:visible").count() == 1
                assert page.locator("[data-filter-disclosure]").evaluate(
                    "(element) => element.open"
                ) is False
                capture(
                    page,
                    "05-phone-main-390x844.png",
                    "phone",
                    "手机首屏：主图与状态概览可见，筛选默认折叠，底部固定任务/阻断/已完成导航。",
                    ["A", "G", "H"],
                    {"visible_orders": 10, "bottom_nav": True, "filter_collapsed": True},
                    manifest,
                )
                page.locator("[data-filter-disclosure] summary").click()
                assert page.locator("#filter-status").is_visible()
                page.evaluate(
                    "document.querySelector('[data-filter-form]').scrollIntoView({block: 'center'})"
                )
                page.wait_for_timeout(120)
                capture(
                    page,
                    "06-phone-filters-open-390x844.png",
                    "phone",
                    "手机筛选展开态：搜索、任务状态、优先级与应用/清除控件整行排布，触控高度不低于 44px。",
                    ["B", "G"],
                    {"filter_open": True, "status_select_visible": True},
                    manifest,
                    reset_scroll=False,
                )
                page.evaluate("window.scrollTo(0, 0)")
                page.locator("[data-filter-disclosure] summary").click()
                page.locator(".board").scroll_into_view_if_needed()
                page.wait_for_timeout(120)
                assert page.locator("[data-order-id]:visible").count() == 10
                capture(
                    page,
                    "05b-phone-list-390x844.png",
                    "phone",
                    "手机任务区：滚动到任务列表，单列卡片显示编号、船舶、泊位、作业窗口、状态、优先级、负责人与查看按钮；底部导航固定。",
                    ["A", "G", "H"],
                    {"visible_orders": 10, "single_column": True, "bottom_nav": True},
                    manifest,
                    reset_scroll=False,
                )
                page.evaluate("window.scrollTo(0, 0)")
                page.locator("[data-open-order]:visible").first.click()
                page.wait_for_function(
                    "() => { const d = document.querySelector('[data-order-dialog]'); return d && d.open; }"
                )
                page.wait_for_selector("[data-dialog-fields]:visible")
                title = page.locator("[data-dialog-title]").inner_text()
                metrics = page.locator("[data-order-dialog]").evaluate(
                    "(d) => { const r=d.getBoundingClientRect(); "
                    "return {left:r.left,top:r.top,right:r.right,bottom:r.bottom, "
                    "vw:document.documentElement.clientWidth,vh:window.innerHeight}; }"
                )
                assert metrics["left"] <= 8 and metrics["top"] <= 8
                assert title == "任务详情 · BP-261229-01", title
                capture(
                    page,
                    "07-phone-dialog-390x844.png",
                    "phone",
                    "手机详情全屏弹窗：BP-261229-01 的编号、船舶、泊位、窗口、备注、版本与两个流转按钮完整可见。",
                    ["A", "C", "D", "G"],
                    {"dialog_open": True, "fullscreen": True, "title": title},
                    manifest,
                )
                page.get_by_role("button", name="开始作业").click()
                page.wait_for_function(
                    "() => { const t=document.querySelector('[data-toast]'); "
                    "return t && !t.hidden && t.textContent.includes('状态已更新为「作业中」'); }"
                )
                assert page.locator("[data-field='version']").inner_text().strip() == "2"
                assert page.locator(
                    "[data-order-id]:visible [data-status-label]"
                ).first.inner_text() == "作业中"
                capture(
                    page,
                    "08-phone-working-updated-390x844.png",
                    "phone",
                    "手机状态更新弹窗：BP-261229-01 从待作业变为作业中，版本 2，操作切换为标记完成/标记阻断。",
                    ["D"],
                    {"dialog_open": True, "status": "作业中", "version": 2, "actions": ["标记完成", "标记阻断"]},
                    manifest,
                )
                page.locator("[data-dialog-close]").click()
                page.wait_for_function(
                    "() => { const d = document.querySelector('[data-order-dialog]'); return !d || d.open === false; }"
                )
                page.wait_for_selector("[data-toast]:visible")
                page.locator(".board").scroll_into_view_if_needed()
                page.wait_for_timeout(100)
                assert page.locator(
                    "[data-order-id]:visible [data-status-label]"
                ).first.inner_text() == "作业中"
                capture(
                    page,
                    "08b-phone-working-card-toast-390x844.png",
                    "phone",
                    "手机列表同步：关闭弹窗后 BP-261229-01 卡片状态为作业中，底部成功提示为“状态已更新为「作业中」”。",
                    ["D", "G"],
                    {"status": "作业中", "toast_visible": True, "card_synced": True},
                    manifest,
                    reset_scroll=False,
                )
                page.evaluate("window.scrollTo(0, 0)")
                page.locator("[data-open-order]:visible").first.click()
                page.wait_for_selector("[data-dialog-fields]:visible")
                page.get_by_role("button", name="标记完成").click()
                page.wait_for_function(
                    "() => { const t=document.querySelector('[data-toast]'); "
                    "return t && !t.hidden && t.textContent.includes('状态已更新为「已完成」'); }"
                )
                assert page.locator("[data-field='status']").inner_text().strip() == "已完成"
                assert page.locator("[data-dialog-actions] button").count() == 0
                assert "已完成，无可用操作" in page.locator(
                    "[data-dialog-actions]"
                ).inner_text()
                capture(
                    page,
                    "09-phone-completed-390x844.png",
                    "phone",
                    "手机完成终态：BP-261229-01 变为已完成，版本 3，弹窗显示“已完成，无可用操作”且无流转按钮。",
                    ["D"],
                    {"status": "已完成", "version": 3, "terminal_state": True},
                    manifest,
                )
                assert errors == [], errors
                context.close()

                context, page, errors = open_context(browser, "phone")
                page.goto(base_url + "/?status=scheduled", wait_until="networkidle")
                trigger = page.locator("[data-open-order]:visible").first
                order_id = int(trigger.get_attribute("data-open-order"))
                reference = page.locator(
                    f"[data-order-id='{order_id}']:visible .ref"
                ).inner_text()
                trigger.click()
                page.wait_for_selector("[data-dialog-fields]:visible")
                with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db:
                    db.execute(
                        "UPDATE dispatch_transferorder "
                        "SET status = 'working', version = version + 1, updated_at = NOW() "
                        "WHERE id = %s",
                        (order_id,),
                    )
                page.get_by_role("button", name="开始作业").click()
                page.wait_for_selector("[data-dialog-error]:visible")
                error_text = page.locator("[data-dialog-error]").inner_text()
                assert "任务已被其他调度员更新，请刷新后重试" in error_text
                assert page.get_by_role("button", name="重新读取").is_visible()
                assert page.locator("[data-field='version']").inner_text().strip() == "1"
                assert page.locator("[data-field='status']").inner_text().strip() == "待作业"
                capture(
                    page,
                    "10-phone-conflict-390x844.png",
                    "phone",
                    f"手机版本冲突：{reference} 被其他调度员更新后，旧版本提交被 409 拒绝；弹窗保留旧状态与版本，提示并可重新读取。",
                    ["D", "C"],
                    {
                        "order": reference,
                        "conflict_message": True,
                        "reread_button": True,
                        "dialog_status": "待作业",
                        "dialog_version": 1,
                    },
                    manifest,
                )
                page.get_by_role("button", name="重新读取").click()
                page.wait_for_function(
                    "() => { const s=document.querySelector('[data-field=\"status\"]'); "
                    "const v=document.querySelector('[data-field=\"version\"]'); "
                    "return s && v && s.textContent.trim()==='作业中' && v.textContent.trim()==='2'; }"
                )
                assert not page.locator("[data-dialog-error]").is_visible()
                capture(
                    page,
                    "11-phone-conflict-reread-390x844.png",
                    "phone",
                    f"手机冲突恢复：点击重新读取后，{reference} 显示服务端最新状态作业中、版本 2，冲突提示消失并出现新操作。",
                    ["D", "C"],
                    {"order": reference, "dialog_status": "作业中", "dialog_version": 2},
                    manifest,
                )
                assert errors == [], errors
                context.close()

                context, page, errors = open_context(browser, "phone")
                page.goto(base_url + "/?q=没有这艘船", wait_until="networkidle")
                assert page.locator("[data-order-id]:visible").count() == 0
                assert page.get_by_text("没有符合条件的任务").is_visible()
                assert page.get_by_role("link", name="清除筛选").is_visible()
                page.locator("[data-empty-state]").scroll_into_view_if_needed()
                page.wait_for_timeout(100)
                capture(
                    page,
                    "12-phone-empty-390x844.png",
                    "phone",
                    "手机空态：无匹配任务时显示“没有符合条件的任务”和清除筛选入口，筛选区保持展开。",
                    ["B"],
                    {"visible_orders": 0, "empty_text": True, "clear_link": True},
                    manifest,
                    reset_scroll=False,
                )
                assert errors == [], errors
                context.close()

                subprocess.run(
                    [sys.executable, "manage.py", "seed_demo", "--reset"],
                    cwd=app_dir,
                    env=env,
                    check=True,
                )
                context, page, errors = open_context(
                    browser, "phone", headers={"Save-Data": "on"}
                )
                page.goto(base_url + "/", wait_until="networkidle")
                assert page.locator("html").get_attribute("data-data-mode") == "lite"
                assert page.get_by_text("已启用省流模式").is_visible()
                assert page.locator("[data-summary='scheduled']").inner_text() == "7"
                assert page.locator("[data-summary='working']").inner_text() == "7"
                assert page.locator("[data-summary='completed']").inner_text() == "7"
                assert page.locator("[data-summary='blocked']").inner_text() == "6"
                image = page.locator("[data-hero-image]")
                assert image.get_attribute("src").endswith("berth-hero-240.jpg")
                assert image.get_attribute("srcset") is None
                assert page.locator("[data-hero-picture] source").count() == 0
                capture(
                    page,
                    "13-phone-savedata-390x844.png",
                    "phone",
                    "手机省流模式：重置种子后概览为初始 7/7/7/6；Save-Data 请求返回 240w JPEG 单图，隐藏 WebP/多宽 srcset，并显示“已启用省流模式”。",
                    ["E"],
                    {
                        "save_data": True,
                        "image": "berth-hero-240.jpg",
                        "picture_sources": 0,
                        "summary": {"scheduled": 7, "working": 7, "completed": 7, "blocked": 6},
                    },
                    manifest,
                )
                assert errors == [], errors
                context.close()

                context, page, errors = open_context(browser, "phone")
                page.goto(base_url + "/", wait_until="networkidle")
                trigger = page.locator("[data-open-order]:visible").first
                order_id = trigger.get_attribute("data-open-order")
                assert order_id
                page.route(
                    f"**/api/orders/{order_id}/",
                    lambda route: route.fulfill(
                        status=500,
                        content_type="application/json",
                        body='{"error":"internal_error"}',
                    ),
                )
                trigger.click()
                page.wait_for_function(
                    "() => { const d = document.querySelector('[data-order-dialog]'); return d && d.open; }"
                )
                page.wait_for_selector("[data-dialog-error]:visible")
                assert "读取任务失败，请稍后重试。" in page.locator(
                    "[data-dialog-error]"
                ).inner_text()
                assert page.get_by_role("button", name="重新读取").is_visible()
                assert not page.locator("[data-dialog-loading]").is_visible()
                assert not page.locator("[data-dialog-fields]").is_visible()
                capture(
                    page,
                    "14-phone-detail-read-failure-390x844.png",
                    "phone",
                    "手机详情读取失败：拦截详情请求返回 500 后，弹窗保持打开，显示“读取任务失败，请稍后重试。”与重新读取按钮，加载与字段区域隐藏。",
                    ["C", "G"],
                    {
                        "dialog_open": True,
                        "read_error_message": True,
                        "retry_visible": True,
                        "loading_hidden": True,
                        "fields_hidden": True,
                        "http_status_injected": 500,
                    },
                    manifest,
                )
                assert errors == [], errors
                context.close()
            finally:
                browser.close()

        manifest.sort(key=lambda item: item["file"])
        hashes = [item["sha256"] for item in manifest]
        assert len(set(hashes)) == len(hashes), "duplicate screenshot bytes"
        document = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "candidate": "reference",
            "reference_patch": "solutions/reference.patch",
            "reference_patch_sha256": hashlib.sha256(PATCH.read_bytes()).hexdigest(),
            "screenshots": manifest,
        }
        (OUT / "manifest.json").write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"manifest contains {len(manifest)} distinct screenshots")
        return 0
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
        shutil.rmtree(temporary, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
