"""Safe removal helpers for matched artifact directories."""

from __future__ import annotations

import os
import shutil
import stat
from dataclasses import dataclass
from pathlib import Path

from tidydev.scanner import ArtifactMatch


@dataclass
class CleanResult:
    """Outcome of removing a single artifact directory."""

    match: ArtifactMatch
    removed: bool
    error: str | None = None


def _handle_remove_readonly(func, path: str, exc_info) -> None:
    """Clear read-only bit on Windows before retrying unlink/rmdir."""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        pass


def remove_artifacts(
    matches: list[ArtifactMatch],
    dry_run: bool = False,
) -> list[CleanResult]:
    """Delete matched directories (or simulate when dry_run=True)."""
    results: list[CleanResult] = []
    for match in matches:
        if dry_run:
            results.append(CleanResult(match=match, removed=True))
            continue

        target: Path = match.path
        if not target.exists():
            results.append(CleanResult(match=match, removed=False, error="path no longer exists"))
            continue

        try:
            shutil.rmtree(target, onerror=_handle_remove_readonly)
            if target.exists():
                results.append(CleanResult(match=match, removed=False, error="some files could not be removed"))
            else:
                results.append(CleanResult(match=match, removed=True))
        except OSError as exc:
            results.append(CleanResult(match=match, removed=False, error=str(exc)))

    return results
