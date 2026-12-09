"""Path safety helpers for file tools."""
from __future__ import annotations

from pathlib import Path


def resolve_target(workdir: Path, path: str) -> Path:
    """Resolve a user-supplied path relative to the working directory."""
    return (workdir / path).resolve()


def is_within(target: Path, workdir: Path) -> bool:
    """Return True if target is inside workdir (prevents path traversal)."""
    try:
        target.relative_to(workdir)
        return True
    except ValueError:
        return False


def guard_path(workdir: Path, path: str) -> Path:
    """Resolve and verify a path stays inside the working directory."""
    target = resolve_target(workdir, path)
    if not is_within(target, workdir):
        raise PermissionError(f"Access denied: {path} is outside the working directory")
    return target
