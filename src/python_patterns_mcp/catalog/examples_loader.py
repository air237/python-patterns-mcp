"""Loader for the canonical Pythonic pattern examples shipped under
``resources/examples/<slug>/*.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from importlib import resources
from pathlib import Path

from .pattern import Pattern


@dataclass(frozen=True, slots=True)
class PatternExample:
    """One source file belonging to a pattern example."""

    pattern: Pattern
    file_name: str
    relative_path: str  # e.g. "examples/singleton/singleton.py"
    source: str | None  # None when caller asked for metadata-only


class PatternExamplesLoader:
    """Returns the bundled canonical examples for each GoF pattern."""

    _instance: PatternExamplesLoader | None = None

    def __new__(cls) -> PatternExamplesLoader:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls) -> PatternExamplesLoader:
        return cls()

    def examples_for(
        self, pattern: Pattern, *, include_source: bool = True
    ) -> list[PatternExample]:
        """Return every example file registered for ``pattern``."""

        files = _list_example_files(pattern.slug)
        results: list[PatternExample] = []
        for file_name in files:
            rel = f"examples/{pattern.slug}/{file_name}"
            source = _read_resource_text(rel) if include_source else None
            results.append(
                PatternExample(
                    pattern=pattern,
                    file_name=file_name,
                    relative_path=rel,
                    source=source,
                )
            )
        return results

    def has_examples(self, pattern: Pattern) -> bool:
        return len(_list_example_files(pattern.slug)) > 0


@cache
def _list_example_files(slug: str) -> tuple[str, ...]:
    """List the *.py files in resources/examples/<slug>/, sorted."""

    # Installed-package path
    try:
        pkg_dir = resources.files("python_patterns_mcp").joinpath("resources", "examples", slug)
        if pkg_dir.is_dir():
            files = sorted(p.name for p in pkg_dir.iterdir() if p.name.endswith(".py"))
            return tuple(files)
    except (FileNotFoundError, ModuleNotFoundError):
        pass

    # Repository-source fallback
    here = Path(__file__).resolve()
    for ancestor in here.parents:
        candidate = ancestor / "resources" / "examples" / slug
        if candidate.is_dir():
            files = sorted(p.name for p in candidate.iterdir() if p.suffix == ".py")
            return tuple(files)

    return ()


def _read_resource_text(relative_path: str) -> str:
    try:
        pkg = resources.files("python_patterns_mcp").joinpath("resources", relative_path)
        if pkg.is_file():
            return pkg.read_text(encoding="utf-8")
    except (FileNotFoundError, ModuleNotFoundError):
        pass

    here = Path(__file__).resolve()
    for ancestor in here.parents:
        candidate = ancestor / "resources" / relative_path
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8")

    raise FileNotFoundError(f"Could not locate resource: {relative_path}")


__all__ = ["PatternExample", "PatternExamplesLoader"]
