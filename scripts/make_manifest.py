"""Write MANIFEST.sha256 for all git-tracked files except the manifest itself."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    listed = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout.split(b"\0")
    paths = sorted(
        item.decode("utf-8")
        for item in listed
        if item and item.decode("utf-8") != "MANIFEST.sha256"
    )
    lines = []
    for relative in paths:
        file_path = ROOT / relative
        digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {relative}")
    (ROOT / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"manifest entries={len(lines)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
