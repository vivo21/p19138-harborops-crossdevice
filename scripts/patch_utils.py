"""Apply a candidate patch outside Git and fail loudly if it was not applied."""

from __future__ import annotations

import subprocess
from pathlib import Path

REQUIRED_MARKERS: dict[str, dict[str, tuple[str, ...]]] = {
    "reference": {
        "dispatch/views.py": ("allow_compact=True",),
        "dispatch/templates/dispatch/list.html": ("data-bottom-nav",),
        "dispatch/static/dispatch/app.css": ("Cross-device layer",),
        "dispatch/static/dispatch/app.js": ('timeZone: "Asia/Shanghai"',),
    },
    "alternative": {
        "dispatch/views.py": ("fingerprint_parts",),
        "dispatch/templates/dispatch/list.html": ("data-bottom-nav",),
        "dispatch/static/dispatch/app.css": ("Alternative implementation",),
        "dispatch/static/dispatch/app.js": ('timeZone: "Asia/Shanghai"',),
    },
    "evade-1": {
        "dispatch/views.py": ("allow_compact=True",),
        "dispatch/templates/dispatch/list.html": ("data-bottom-nav",),
        "dispatch/static/dispatch/app.js": ('timeZone: "Asia/Shanghai"',),
    },
    "evade-2": {
        "dispatch/views.py": ('data_mode = "full"',),
        "dispatch/templates/dispatch/list.html": ("data-hero-image",),
        "dispatch/static/dispatch/app.css": ("Cross-device layer",),
        "dispatch/static/dispatch/app.js": ('timeZone: "Asia/Shanghai"',),
    },
    "evade-3": {
        "dispatch/views.py": ("allow_compact=True",),
        "dispatch/templates/dispatch/list.html": ("data-bottom-nav",),
        "dispatch/static/dispatch/app.css": ("Cross-device layer",),
        "dispatch/static/dispatch/app.js": (
            'timeZone: "Asia/Shanghai"',
            "const latestResponse = await fetch",
        ),
    },
}

FORBIDDEN_MARKERS: dict[str, dict[str, tuple[str, ...]]] = {
    "evade-1": {
        "dispatch/static/dispatch/app.css": ("Cross-device layer",),
    },
    "evade-2": {
        "dispatch/templates/dispatch/list.html": ("srcset=",),
    },
}


def _outside_git_worktree(app_dir: Path) -> None:
    probe = subprocess.run(
        ["git", "-C", str(app_dir), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
    )
    if probe.returncode == 0:
        raise RuntimeError(
            "temporary candidate must be outside any Git worktree; "
            f"git resolved top-level {probe.stdout.strip() or probe.stderr.strip()}"
        )


def apply_patch_with_assertions(
    candidate: str, patch: Path, app_dir: Path
) -> None:
    """Apply patch in app_dir and verify candidate-specific file markers."""

    if candidate not in REQUIRED_MARKERS:
        raise ValueError(f"no patch markers configured for {candidate}")
    _outside_git_worktree(app_dir)
    subprocess.run(["git", "apply", "--check", str(patch)], cwd=app_dir, check=True)
    subprocess.run(["git", "apply", str(patch)], cwd=app_dir, check=True)
    for relative, markers in REQUIRED_MARKERS[candidate].items():
        path = app_dir / relative
        if not path.is_file():
            raise RuntimeError(f"patch did not create/update {relative}")
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                raise RuntimeError(
                    f"patch marker missing in {relative}: {marker!r}"
                )
    for relative, markers in FORBIDDEN_MARKERS.get(candidate, {}).items():
        path = app_dir / relative
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            for marker in markers:
                if marker in text:
                    raise RuntimeError(
                        f"unexpected patch marker in {relative}: {marker!r}"
                    )
