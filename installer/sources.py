"""Fetch pinned upstream source checkouts into a user cache."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile

try:
    from .plasma_theme import UPSTREAM_REVISION, UPSTREAM_URL, verify_upstream
except ImportError:  # Direct script execution.
    from plasma_theme import UPSTREAM_REVISION, UPSTREAM_URL, verify_upstream


def download_pinned_source(cache_root: Path, dry_run: bool = False) -> Path | None:
    """Return a verified checkout, fetching the audited commit when needed."""
    cache_root = cache_root.expanduser()
    target = cache_root / f"plasma-liquid-glass-{UPSTREAM_REVISION}"
    if target.exists():
        verify_upstream(target)
        return target
    print(f"{'[dry-run] ' if dry_run else ''}download {UPSTREAM_URL} at {UPSTREAM_REVISION}")
    if dry_run:
        return None

    cache_root.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="plasma-liquid-glass-", dir=cache_root))
    try:
        git_environment = os.environ.copy()
        git_environment["GIT_CONFIG_NOSYSTEM"] = "1"
        git_environment["GIT_CONFIG_GLOBAL"] = os.devnull
        for key in tuple(git_environment):
            if key in {"GIT_CONFIG", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT"} or key.startswith("GIT_CONFIG_KEY_") or key.startswith("GIT_CONFIG_VALUE_"):
                git_environment.pop(key, None)
        commands = (
            ["git", "-c", "core.hooksPath=/dev/null", "init", "--quiet", "--template=/dev/null", str(staging)],
            ["git", "-c", "core.hooksPath=/dev/null", "-C", str(staging), "remote", "add", "origin", UPSTREAM_URL],
            ["git", "-c", "core.hooksPath=/dev/null", "-C", str(staging), "fetch", "--quiet", "--depth=1", "origin", UPSTREAM_REVISION],
            ["git", "-c", "core.hooksPath=/dev/null", "-C", str(staging), "checkout", "--quiet", "--detach", "FETCH_HEAD"],
        )
        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True, check=False, env=git_environment)
            if result.returncode:
                detail = result.stderr.strip() or "git command failed"
                raise RuntimeError(f"Could not download pinned Plasma Liquid Glass source: {detail}")
        verify_upstream(staging)
        if target.exists():
            raise RuntimeError(f"Pinned source cache appeared during download: {target}")
        staging.rename(target)
        return target
    finally:
        if staging.exists():
            shutil.rmtree(staging)
