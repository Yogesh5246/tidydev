"""Default target patterns and ecosystem metadata."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TargetRule:
    """Represents a cleanable artifact directory and its ecosystem."""

    dir_name: str
    ecosystem: str
    marker_files: tuple[str, ...] = ()


DEFAULT_TARGETS: tuple[TargetRule, ...] = (
    TargetRule("node_modules", "node", ("package.json",)),
    TargetRule(".next", "node", ("package.json", "next.config.js", "next.config.mjs", "next.config.ts")),
    TargetRule(".nuxt", "node", ("package.json",)),
    TargetRule(".venv", "python", ("pyproject.toml", "requirements.txt", "setup.py")),
    TargetRule("venv", "python", ("pyproject.toml", "requirements.txt", "setup.py")),
    TargetRule("__pycache__", "python"),
    TargetRule(".pytest_cache", "python"),
    TargetRule(".mypy_cache", "python"),
    TargetRule(".ruff_cache", "python"),
    TargetRule("target", "rust", ("Cargo.toml",)),
    TargetRule(".gradle", "java", ("build.gradle", "build.gradle.kts", "settings.gradle")),
    TargetRule("build", "general", ("build.gradle", "build.gradle.kts", "CMakeLists.txt", "pyproject.toml")),
    TargetRule("dist", "general", ("package.json", "pyproject.toml", "setup.py")),
)


def build_target_map(ecosystems: set[str] | None = None) -> dict[str, TargetRule]:
    """Return a lookup map of directory name -> TargetRule, optionally filtered."""
    if not ecosystems:
        return {rule.dir_name: rule for rule in DEFAULT_TARGETS}
    normalized = {e.strip().lower() for e in ecosystems}
    return {
        rule.dir_name: rule
        for rule in DEFAULT_TARGETS
        if rule.ecosystem in normalized
    }
