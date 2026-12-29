"""Run the independent HarborOps verifier against a candidate.

The script copies workspace/ to a temporary directory, applies an optional
solution patch, and runs the hidden verifier with the real PostgreSQL test
database and a real headless Edge instance. It never edits the checkout.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "workspace"
VERIFIER = ROOT / "verifier"
SOLUTIONS = ROOT / "solutions"

PATCHES = {
    "baseline": None,
    "reference": SOLUTIONS / "reference.patch",
    "alternative": SOLUTIONS / "alternative.patch",
    "evade-1": SOLUTIONS / "evade-1.patch",
    "evade-2": SOLUTIONS / "evade-2.patch",
    "evade-3": SOLUTIONS / "evade-3.patch",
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


def version_of(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "not-installed"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--candidate",
        choices=sorted(PATCHES),
        default="baseline",
        help="Named candidate from solutions/ or the untouched baseline.",
    )
    parser.add_argument(
        "--patch",
        type=Path,
        help="Explicit patch path; overrides --candidate patch selection.",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="Keep the temporary candidate checkout for debugging.",
    )
    parser.add_argument(
        "pytest_args",
        nargs="*",
        help="Additional arguments passed to pytest after --.",
    )
    args = parser.parse_args()

    load_local_env()
    if not os.environ.get("DATABASE_URL"):
        print("DATABASE_URL is required", file=sys.stderr)
        return 2

    patch = args.patch.resolve() if args.patch else PATCHES[args.candidate]
    if patch and not patch.is_file():
        print(f"patch not found: {patch}", file=sys.stderr)
        return 2

    print(
        "verifier-environment "
        f"python={sys.version.split()[0]} "
        f"django={version_of('Django')} "
        f"psycopg={version_of('psycopg')} "
        f"pytest={version_of('pytest')} "
        f"pytest-django={version_of('pytest-django')} "
        f"playwright={version_of('playwright')} "
        f"pillow={version_of('Pillow')} "
        f"browser={os.environ.get('HARBOROPS_BROWSER_CHANNEL', 'msedge')}",
        flush=True,
    )

    temp_root = ROOT / ".tmp"
    temp_root.mkdir(exist_ok=True)
    temporary = Path(
        tempfile.mkdtemp(prefix=f"verify-{args.candidate}-", dir=temp_root)
    )
    app_dir = temporary / "app"
    try:
        shutil.copytree(
            WORKSPACE,
            app_dir,
            ignore=shutil.ignore_patterns(
                "__pycache__", "*.pyc", ".pytest_cache", "*.log"
            ),
        )
        if patch:
            subprocess.run(
                ["git", "apply", "--check", str(patch)],
                cwd=app_dir,
                check=True,
            )
            subprocess.run(["git", "apply", str(patch)], cwd=app_dir, check=True)
            print(f"applied-patch={patch.name}", flush=True)
        print(f"candidate={args.candidate} workspace={app_dir}", flush=True)

        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join([str(app_dir), str(ROOT)])
        env["DJANGO_SETTINGS_MODULE"] = "harborops.settings"
        env["HARBOROPS_WORKSPACE"] = str(app_dir)
        env.setdefault("PYTHONUTF8", "1")
        env.setdefault("PYTHONIOENCODING", "utf-8")
        command = [
            sys.executable,
            "-m",
            "pytest",
            str(VERIFIER),
            "-c",
            str(VERIFIER / "pytest.ini"),
            "--create-db",
            *args.pytest_args,
        ]
        completed = subprocess.run(command, cwd=ROOT, env=env)
        print(f"verifier-exit-code={completed.returncode}", flush=True)
        return completed.returncode
    finally:
        if args.keep_temp:
            print(f"kept-temp={temporary}", flush=True)
        else:
            shutil.rmtree(temporary, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
