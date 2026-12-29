"""Print reproducible toolchain and service versions without credentials."""

from __future__ import annotations

import importlib.metadata
import os
import platform
import subprocess
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent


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


def version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "not-installed"


def main() -> int:
    load_local_env()
    print(f"python={sys.version.split()[0]}")
    print(f"platform={platform.platform()}")
    for package in (
        "Django",
        "psycopg",
        "psycopg-binary",
        "pytest",
        "pytest-django",
        "playwright",
        "Pillow",
        "asgiref",
        "sqlparse",
    ):
        print(f"{package}={version(package)}")
    git = subprocess.run(
        ["git", "--version"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    print(f"git={git.stdout.strip()}")
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("postgresql=UNKNOWN (DATABASE_URL missing)")
        return 2
    with psycopg.connect(database_url) as connection:
        row = connection.execute("SELECT version()").fetchone()
        print(f"postgresql_server={row[0]}")
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            channel=os.environ.get("HARBOROPS_BROWSER_CHANNEL", "msedge"),
            headless=True,
        )
        print(f"edge_version={browser.version}")
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
