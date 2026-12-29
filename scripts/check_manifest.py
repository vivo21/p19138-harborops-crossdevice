"""Verify MANIFEST.sha256 against the current checkout."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    manifest = ROOT / "MANIFEST.sha256"
    checked = 0
    bad: list[str] = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        path = ROOT / relative
        if not path.is_file():
            bad.append(f"missing {relative}")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            bad.append(f"hash {relative}")
        checked += 1
    print(f"checked={checked} bad={len(bad)}")
    for item in bad:
        print(item)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
