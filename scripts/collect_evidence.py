"""Run all named candidates and save raw verifier / visible-test outputs."""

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
CANDIDATES = ("baseline", "reference", "alternative", "evade-1", "evade-2", "evade-3")
VISIBLE = ("baseline", "reference", "alternative")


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


def run_visible(candidate: str) -> None:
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
        command = [sys.executable, "-m", "pytest", "-q", "--create-db"]
        completed = subprocess.run(
            command, cwd=app, env=env, text=True, capture_output=True, encoding="utf-8"
        )
        output = (
            f"candidate={candidate}\n"
            "command=workspace visible pytest -q --create-db\n"
            f"returncode={completed.returncode}\n\n"
            + completed.stdout
            + completed.stderr
        )
        (RUNS / f"visible-{candidate}.txt").write_text(output, encoding="utf-8")
        print(
            f"visible {candidate}: rc={completed.returncode} "
            f"file=evidence/runs/visible-{candidate}.txt",
            flush=True,
        )


def main() -> int:
    load_local_env()
    RUNS.mkdir(parents=True, exist_ok=True)
    for candidate in CANDIDATES:
        command = [
            sys.executable,
            str(ROOT / "scripts" / "run_verifier.py"),
            "--candidate",
            candidate,
            "--",
            "-q",
            "--tb=line",
        ]
        completed = subprocess.run(
            command, cwd=ROOT, text=True, capture_output=True, encoding="utf-8"
        )
        output = (
            f"candidate={candidate}\n"
            "command=scripts/run_verifier.py --candidate "
            f"{candidate} -- -q --tb=line\n"
            f"returncode={completed.returncode}\n\n"
            + completed.stdout
            + completed.stderr
        )
        (RUNS / f"verifier-{candidate}.txt").write_text(output, encoding="utf-8")
        print(
            f"verifier {candidate}: rc={completed.returncode} "
            f"file=evidence/runs/verifier-{candidate}.txt",
            flush=True,
        )
    for candidate in VISIBLE:
        run_visible(candidate)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
