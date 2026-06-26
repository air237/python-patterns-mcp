"""list_patterns — return the 23 GoF patterns with metadata, optionally
filtered by category.
"""

from __future__ import annotations

from typing import Literal

from mcp.server.fastmcp import FastMCP

from ..catalog import PatternCategory, PatternRegistry

CategoryLiteral = Literal[
    "Creational", "Structural", "Behavioral",
    "creational", "structural", "behavioral",
]


def register_list_patterns(mcp: FastMCP) -> None:
    """Register the ``list_patterns`` tool on ``mcp``."""

    registry = PatternRegistry.get_instance()

    @mcp.tool(
        name="list_patterns",
        description=(
            "List the 23 Gang of Four design patterns with their intent, category, "
            "aliases, reference URL on refactoring.guru, and a short Python-specific "
            "note about how the pattern typically maps to Pythonic code. "
            "Optional argument 'category' filters the result: Creational, Structural, "
            "or Behavioral. Case-insensitive."
        ),
    )
    def list_patterns(category: CategoryLiteral | None = None) -> dict:
        if category is None:
            entries = registry.all()
        else:
            try:
                cat = PatternCategory(category.capitalize())
            except ValueError as e:
                raise ValueError(
                    f"Unknown category: {category!r}. "
                    f"Allowed: Creational, Structural, Behavioral."
                ) from e
            entries = registry.by_category(cat)

        return {
            "count": len(entries),
            "patterns": [
                {
                    "id": m.pattern.name,
                    "display_name": m.display_name,
                    "slug": m.pattern.slug,
                    "category": m.category.value,
                    "intent": m.intent,
                    "problem": m.problem,
                    "python_note": m.python_note,
                    "aliases": list(m.aliases),
                    "reference_url": m.reference_url,
                }
                for m in entries
            ],
        }
