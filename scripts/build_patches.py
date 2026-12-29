"""Build solution patches from baseline workspace + overlay files."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "workspace"
OVERLAYS = ROOT / "solutions" / "overlays"
OUT = ROOT / "solutions"


def run(args: list[str], cwd: Path) -> None:
    subprocess.run(args, cwd=cwd, check=True)


def build(name: str) -> Path:
    overlay = OVERLAYS / name
    if not overlay.is_dir():
        raise FileNotFoundError(overlay)
    with tempfile.TemporaryDirectory(prefix=f"harborops-patch-{name}-") as raw:
        temporary = Path(raw)
        target = temporary / "app"
        shutil.copytree(
            WORKSPACE,
            target,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
        )
        run(["git", "init", "-q"], target)
        run(["git", "config", "user.name", "HarborOps Benchmark"], target)
        run(["git", "config", "user.email", "benchmark@example.invalid"], target)
        run(["git", "config", "core.autocrlf", "false"], target)
        run(["git", "add", "-A"], target)
        run(["git", "commit", "-q", "-m", "baseline"], target)
        shutil.copytree(overlay, target, dirs_exist_ok=True)
        run(["git", "add", "-A"], target)
        patch = subprocess.run(
            ["git", "diff", "--cached", "--binary"],
            cwd=target,
            check=True,
            capture_output=True,
        ).stdout
        output = OUT / f"{name}.patch"
        output.write_bytes(patch)
        print(f"{name}: {len(patch)} bytes -> {output.relative_to(ROOT)}")
        return output


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("reference", "alternative", "evade-1", "evade-2", "evade-3"):
        build(name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
