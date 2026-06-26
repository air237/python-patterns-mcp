"""pattern_examples — return canonical Pythonic example(s) for a pattern."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from ..catalog import Pattern, PatternExamplesLoader, PatternRegistry


def register_pattern_examples(mcp: FastMCP) -> None:
    """Register the ``pattern_examples`` tool on ``mcp``."""

    loader = PatternExamplesLoader.get_instance()
    registry = PatternRegistry.get_instance()

    @mcp.tool(
        name="pattern_examples",
        description=(
            "Return canonical, runnable Python example source(s) for a given "
            "Gang of Four design pattern. Accepts enum names, slugs, or display "
            "names (case-insensitive). When 'include_source' is false the file "
            "metadata is returned without the source bytes — useful for "
            "discovery."
        ),
    )
    def pattern_examples(pattern: str, include_source: bool = True) -> dict:
        p = Pattern.from_key(pattern)
        examples = loader.examples_for(p, include_source=include_source)
        meta = registry.get(p)
        return {
            "pattern": {
                "id": p.name,
                "display_name": p.display_name,
                "slug": p.slug,
                "category": p.category.value,
                "reference_url": p.reference_url,
                "python_note": meta.python_note,
            },
            "example_count": len(examples),
            "files": [
                {
                    "file_name": ex.file_name,
                    "relative_path": ex.relative_path,
                    "source": ex.source,
                }
                for ex in examples
            ],
        }
