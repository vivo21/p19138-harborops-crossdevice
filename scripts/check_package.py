"""Audit the benchmark package's required artifacts and local invariants."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = [
    "TASK.md",
    "README.md",
    "AC_MATRIX.md",
    "EVIDENCE.md",
    "INDEPENDENT_REVIEW.md",
    "SOURCE_AND_LICENSE.md",
    "LICENSE",
    "LICENSE-DATA",
    "requirements.txt",
    "workspace/manage.py",
    "workspace/harborops/settings.py",
    "workspace/dispatch/models.py",
    "workspace/dispatch/views.py",
    "workspace/dispatch/services.py",
    "workspace/dispatch/templates/dispatch/list.html",
    "workspace/dispatch/static/dispatch/app.css",
    "workspace/dispatch/static/dispatch/app.js",
    "workspace/dispatch/management/commands/seed_demo.py",
    "workspace/dispatch/migrations/0001_initial.py",
    "workspace/dispatch/tests/test_baseline.py",
    "verifier/README.md",
    "verifier/conftest.py",
    "verifier/helpers.py",
    "verifier/test_01_layout.py",
    "verifier/test_02_filter_navigation.py",
    "verifier/test_03_dialog_focus.py",
    "verifier/test_04_transition_contract.py",
    "verifier/test_05_media_savedata.py",
    "verifier/test_06_compact_api.py",
    "verifier/test_07_regression.py",
    "verifier/test_08_accessibility.py",
    "solutions/reference.patch",
    "solutions/alternative.patch",
    "solutions/evade-1.patch",
    "solutions/evade-2.patch",
    "solutions/evade-3.patch",
    "solutions/README.md",
    "evidence/screenshots/manifest.json",
    "scripts/run_verifier.py",
    "scripts/capture_evidence.py",
    "scripts/collect_evidence.py",
    "scripts/run_visible_tests.py",
    "scripts/patch_utils.py",
    "scripts/record_environment.py",
    "scripts/make_manifest.py",
    "scripts/check_manifest.py",
    "evidence/environment.txt",
    "evidence/pip-freeze.txt",
]


def main() -> int:
    missing = [path for path in REQUIRED if not (ROOT / path).is_file()]
    if missing:
        print("missing:", *missing, sep="\n  ")
        return 1

    manifest = json.loads(
        (ROOT / "evidence/screenshots/manifest.json").read_text(encoding="utf-8")
    )
    screenshots = manifest["screenshots"]
    assert len(screenshots) >= 13
    hashes = set()
    for item in screenshots:
        path = ROOT / "evidence/screenshots" / item["file"]
        assert path.is_file(), path
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == item["sha256"], item["file"]
        hashes.add(digest)
        with Image.open(path) as image:
            assert image.size == (item["width"], item["height"]), item["file"]
        assert item["caption"] and item["covers_ac"]
    assert len(hashes) == len(screenshots)

    text_suffixes = {".md", ".py", ".html", ".css", ".js", ".txt", ".json", ".patch"}
    excluded_parts = {".git", ".venv", ".tmp", "__pycache__", ".pytest_cache"}
    key_pattern = re.compile(r"cph_[A-Za-z0-9_-]{12,}")
    banned_pattern = re.compile(r"占位|placeholder|lorem|TODO|TBD", re.IGNORECASE)
    scanned = 0
    banned_hits: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in text_suffixes:
            continue
        if excluded_parts.intersection(path.relative_to(ROOT).parts):
            continue
        if path.name == ".env.local":
            continue
        if path.resolve() == Path(__file__).resolve():
            continue
        scanned += 1
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert not key_pattern.search(text), f"API-key-like token in {path}"
        if banned_pattern.search(text):
            banned_hits.append(str(path.relative_to(ROOT)))
    assert banned_hits == [], f"banned tokens in {banned_hits}"
    print(
        f"required_files={len(REQUIRED)} screenshots={len(screenshots)} "
        f"distinct_hashes={len(hashes)} scanned_text_files={scanned} banned_tokens=0"
    )
    print("package-check=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
