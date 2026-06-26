"""Loads and caches richer pattern metadata from resources/catalog/patterns.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from importlib import resources

from .pattern import Pattern, PatternCategory


@dataclass(frozen=True, slots=True)
class PatternMetadata:
    """Rich metadata for a single GoF pattern, loaded from patterns.json."""

    pattern: Pattern
    intent: str
    problem: str
    python_note: str
    aliases: tuple[str, ...]

    @property
    def display_name(self) -> str:
        return self.pattern.display_name

    @property
    def category(self) -> PatternCategory:
        return self.pattern.category

    @property
    def reference_url(self) -> str:
        return self.pattern.reference_url


class PatternRegistry:
    """Singleton-style registry for the 23 GoF patterns + their metadata.

    Loads from the bundled ``resources/catalog/patterns.json`` exactly once.
    """

    _instance: PatternRegistry | None = None

    def __new__(cls) -> PatternRegistry:
        if cls._instance is None:
            inst = super().__new__(cls)
            inst._by_pattern = _load_patterns_json()  # type: ignore[attr-defined]
            cls._instance = inst
        return cls._instance

    @classmethod
    def get_instance(cls) -> PatternRegistry:
        return cls()

    # ── Accessors ─────────────────────────────────────────────────────────
    def get(self, pattern: Pattern) -> PatternMetadata:
        try:
            return self._by_pattern[pattern]  # type: ignore[attr-defined]
        except KeyError as e:
            raise KeyError(f"Pattern {pattern.name} not found in registry") from e

    def all(self) -> list[PatternMetadata]:
        return list(self._by_pattern.values())  # type: ignore[attr-defined]

    def by_category(self, category: PatternCategory) -> list[PatternMetadata]:
        return [m for m in self.all() if m.category == category]


@cache
def _load_patterns_json() -> dict[Pattern, PatternMetadata]:
    """Read resources/catalog/patterns.json and build the metadata map."""

    # The resources/ directory is bundled as python_patterns_mcp/resources by hatch
    # (see pyproject.toml force-include). When running from a checkout, it is
    # also discoverable via the repository root.
    raw = _read_resource("catalog/patterns.json")
    payload = json.loads(raw)

    result: dict[Pattern, PatternMetadata] = {}
    for entry in payload["patterns"]:
        p = Pattern.from_key(entry["pattern"])
        result[p] = PatternMetadata(
            pattern=p,
            intent=entry["intent"],
            problem=entry["problem"],
            python_note=entry.get("python_note", ""),
            aliases=tuple(entry.get("aliases", [])),
        )

    missing = [p for p in Pattern if p not in result]
    if missing:
        raise RuntimeError(
            "patterns.json is missing entries for: "
            + ", ".join(p.name for p in missing)
        )
    return result


def _read_resource(relative_path: str) -> str:
    """Read a UTF-8 resource file by relative path under ``resources/``.

    Looks first inside the installed package
    (``python_patterns_mcp/resources/<relative_path>``), then falls back to the
    repository's top-level ``resources/`` directory when running from source.
    """

    # Installed-package path (hatch force-includes resources/ as python_patterns_mcp/resources)
    try:
        pkg = resources.files("python_patterns_mcp").joinpath("resources", relative_path)
        if pkg.is_file():
            return pkg.read_text(encoding="utf-8")
    except (FileNotFoundError, ModuleNotFoundError):
        pass

    # Repository-source fallback: resources/ next to src/
    from pathlib import Path
    here = Path(__file__).resolve()
    for ancestor in here.parents:
        candidate = ancestor / "resources" / relative_path
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8")

    raise FileNotFoundError(f"Could not locate resource: {relative_path}")


__all__ = ["PatternMetadata", "PatternRegistry"]
