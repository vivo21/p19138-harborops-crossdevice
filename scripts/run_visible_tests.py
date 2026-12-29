"""Run each candidate's workspace-visible tests from a temporary copy."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from patch_utils import apply_patch_with_assertions

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "workspace"
SOLUTIONS = ROOT / "solutions"
RUNS = ROOT / "evidence" / "runs"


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


def run(candidate: str) -> int:
    patch = None if candidate == "baseline" else SOLUTIONS / f"{candidate}.patch"
    with tempfile.TemporaryDirectory(prefix=f"visible-{candidate}-") as raw:
        app = Path(raw) / "app"
        shutil.copytree(
            WORKSPACE,
            app,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
        )
        if patch:
            apply_patch_with_assertions(candidate, patch, app)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(app)
        env["DJANGO_SETTINGS_MODULE"] = "harborops.settings"
        env.setdefault("PYTHONUTF8", "1")
        env.setdefault("PYTHONIOENCODING", "utf-8")
        completed = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--create-db"],
            cwd=app,
            env=env,
            text=True,
            capture_output=True,
            encoding="utf-8",
        )
        RUNS.mkdir(parents=True, exist_ok=True)
        output = (
            f"candidate={candidate}\n"
            "command=workspace visible pytest -q --create-db\n"
            f"returncode={completed.returncode}\n\n"
            + completed.stdout
            + completed.stderr
        )
        (RUNS / f"visible-{candidate}.txt").write_text(output, encoding="utf-8")
        print(f"visible {candidate}: rc={completed.returncode}")
        return completed.returncode


def main() -> int:
    load_local_env()
    candidates = sys.argv[1:] or ["baseline", "reference", "alternative"]
    codes = [run(candidate) for candidate in candidates]
    return 0 if not any(codes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
