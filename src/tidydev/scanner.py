"""Directory scanner for locating stale build/cache artifacts."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from tidydev.targets import TargetRule, build_target_map

# Directories we never descend into while looking for projects
SKIP_DIRS = frozenset({".git", ".hg", ".svn", "$RECYCLE.BIN", "System Volume Information"})


@dataclass
class ArtifactMatch:
    """A matched artifact directory with size and staleness metadata."""

    path: Path
    project_name: str
    ecosystem: str
    size_bytes: int
    modified_at: datetime

    @property
    def age_days(self) -> int:
        now = datetime.now(timezone.utc)
        delta = now - self.modified_at
        return max(0, delta.days)

    def to_dict(self) -> dict:
        return {
            "path": str(self.path),
            "project": self.project_name,
            "ecosystem": self.ecosystem,
            "size_bytes": self.size_bytes,
            "age_days": self.age_days,
            "modified_at": self.modified_at.isoformat(),
        }


def dir_size_bytes(root: Path) -> int:
    """Compute total file size inside root, ignoring symlinks and unreadable entries."""
    total = 0
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_file(follow_symlinks=False):
                            total += entry.stat(follow_symlinks=False).st_size
                        elif entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def _has_marker(parent: Path, rule: TargetRule) -> bool:
    """Check whether the parent folder looks like a matching project if markers are defined."""
    if not rule.marker_files:
        return True
    return any((parent / marker).exists() for marker in rule.marker_files)


def _latest_mtime(path: Path) -> datetime:
    try:
        ts = path.stat().st_mtime
    except OSError:
        ts = datetime.now(timezone.utc).timestamp()
    return datetime.fromtimestamp(ts, tz=timezone.utc)


def scan_artifacts(
    root: Path,
    ecosystems: set[str] | None = None,
    min_age_days: int = 0,
    min_size_bytes: int = 0,
    max_depth: int | None = None,
) -> list[ArtifactMatch]:
    """Walk `root` and return matched artifact directories sorted largest-first."""
    resolved_root = root.resolve()
    if not resolved_root.is_dir():
        raise NotADirectoryError(f"Scan root is not a directory: {root}")

    target_map = build_target_map(ecosystems)
    matches: list[ArtifactMatch] = []

    def _walk(current: Path, depth: int) -> None:
        if max_depth is not None and depth > max_depth:
            return
        try:
            entries = list(os.scandir(current))
        except OSError:
            return

        for entry in entries:
            try:
                if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                    continue
            except OSError:
                continue

            name = entry.name
            if name in SKIP_DIRS:
                continue

            entry_path = Path(entry.path)
            rule = target_map.get(name)
            if rule is not None and _has_marker(current, rule):
                size = dir_size_bytes(entry_path)
                mtime = _latest_mtime(entry_path)
                match = ArtifactMatch(
                    path=entry_path,
                    project_name=current.name or str(current),
                    ecosystem=rule.ecosystem,
                    size_bytes=size,
                    modified_at=mtime,
                )
                if match.age_days >= min_age_days and match.size_bytes >= min_size_bytes:
                    matches.append(match)
                # Don't descend into an already-matched artifact folder (e.g. nested node_modules)
                continue

            _walk(entry_path, depth + 1)

    _walk(resolved_root, 0)
    matches.sort(key=lambda m: m.size_bytes, reverse=True)
    return matches
