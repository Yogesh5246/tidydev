"""Command-line interface for tidydev."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from tidydev import __version__
from tidydev.cleaner import remove_artifacts
from tidydev.formatting import format_size, parse_size, render_table
from tidydev.scanner import scan_artifacts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tidydev",
        description="Scan local dev folders for stale build artifacts and dependency caches.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Root directory to scan (default: current directory).",
    )
    parser.add_argument(
        "-e",
        "--ecosystem",
        action="append",
        dest="ecosystems",
        help="Filter by ecosystem (e.g. node, python, rust, java, general). Repeatable.",
    )
    parser.add_argument(
        "--older-than",
        type=int,
        default=0,
        metavar="DAYS",
        help="Only include artifacts not modified in at least DAYS days.",
    )
    parser.add_argument(
        "--min-size",
        default="0",
        metavar="SIZE",
        help="Only include artifacts at least SIZE (e.g. 10MB, 500KB).",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=None,
        metavar="N",
        help="Maximum directory depth to traverse.",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Delete matched directories (prompts for confirmation unless --yes is set).",
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip confirmation prompt when using --clean.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without removing anything.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output results as JSON.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def _confirm(count: int, total_bytes: int) -> bool:
    prompt = f"Delete {count} directory(s) and free {format_size(total_bytes)}? [y/N]: "
    try:
        answer = input(prompt).strip().lower()
    except EOFError:
        return False
    return answer in {"y", "yes"}


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        min_size_bytes = parse_size(args.min_size)
    except ValueError as exc:
        parser.error(f"Invalid --min-size value {args.min_size!r}: {exc}")

    ecosystems = set(args.ecosystems) if args.ecosystems else None

    try:
        matches = scan_artifacts(
            root=Path(args.path),
            ecosystems=ecosystems,
            min_age_days=max(0, args.older_than),
            min_size_bytes=max(0, min_size_bytes),
            max_depth=args.max_depth,
        )
    except NotADirectoryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.as_json:
        payload = {
            "root": str(Path(args.path).resolve()),
            "total_bytes": sum(m.size_bytes for m in matches),
            "items": [m.to_dict() for m in matches],
        }
        print(json.dumps(payload, indent=2))
        if not args.clean:
            return 0
    else:
        print(render_table(matches))

    if not matches or not args.clean:
        return 0

    total_bytes = sum(m.size_bytes for m in matches)
    if args.dry_run:
        print(f"[dry-run] Would remove {len(matches)} item(s) ({format_size(total_bytes)}).")
        return 0

    if not args.yes and not _confirm(len(matches), total_bytes):
        print("Aborted.")
        return 1

    results = remove_artifacts(matches, dry_run=False)
    removed = [r for r in results if r.removed]
    failed = [r for r in results if not r.removed]

    freed = sum(r.match.size_bytes for r in removed)
    print(f"Removed {len(removed)} item(s), freed {format_size(freed)}.")
    for item in failed:
        print(f"warning: failed to remove {item.match.path}: {item.error}", file=sys.stderr)

    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
