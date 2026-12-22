"""Human-readable formatting helpers for sizes and tables."""

from __future__ import annotations

from tidydev.scanner import ArtifactMatch


def format_size(num_bytes: int) -> str:
    """Format byte count into a compact human-readable string."""
    units = ("B", "KB", "MB", "GB", "TB")
    size = float(max(0, num_bytes))
    for unit in units:
        if size < 1024.0 or unit == units[-1]:
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


def parse_size(raw: str) -> int:
    """Parse a size string like '50MB', '1.5G', or '1024' into bytes."""
    text = raw.strip().upper()
    if not text:
        raise ValueError("Empty size value")

    multipliers = {
        "B": 1,
        "K": 1024,
        "KB": 1024,
        "M": 1024**2,
        "MB": 1024**2,
        "G": 1024**3,
        "GB": 1024**3,
    }
    for suffix, mult in sorted(multipliers.items(), key=lambda item: len(item[0]), reverse=True):
        if text.endswith(suffix):
            number_part = text[: -len(suffix)].strip()
            return int(float(number_part) * mult)

    return int(float(text))


def render_table(matches: list[ArtifactMatch]) -> str:
    """Render matched artifacts as an aligned plain-text table."""
    if not matches:
        return "No matching artifacts found."

    rows = [
        (
            format_size(m.size_bytes),
            m.ecosystem,
            f"{m.age_days}d",
            str(m.path),
        )
        for m in matches
    ]

    headers = ("SIZE", "TYPE", "AGE", "PATH")
    col_widths = [
        max(len(headers[i]), *(len(row[i]) for row in rows))
        for i in range(4)
    ]

    lines = [
        f"{headers[0]:>{col_widths[0]}}  {headers[1]:<{col_widths[1]}}  {headers[2]:>{col_widths[2]}}  {headers[3]}",
        f"{'-' * col_widths[0]}  {'-' * col_widths[1]}  {'-' * col_widths[2]}  {'-' * col_widths[3]}",
    ]
    for row in rows:
        lines.append(
            f"{row[0]:>{col_widths[0]}}  {row[1]:<{col_widths[1]}}  {row[2]:>{col_widths[2]}}  {row[3]}"
        )

    total = sum(m.size_bytes for m in matches)
    lines.append("")
    lines.append(f"Found {len(matches)} item(s), total {format_size(total)}.")
    return "\n".join(lines)
