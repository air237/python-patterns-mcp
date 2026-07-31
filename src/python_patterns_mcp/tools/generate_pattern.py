"""generate_pattern — render a customised pattern implementation from a Jinja2
template (singleton, builder, strategy, observer in this build).
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from ..catalog import Pattern
from ..generate import GenerationError, PatternGenerator


def register_generate_pattern(mcp: FastMCP) -> None:
    """Register the ``generate_pattern`` tool on ``mcp``."""

    generator = PatternGenerator.get_instance()
    supported_slugs = ", ".join(sorted(p.slug for p in generator.supported_patterns()))

    @mcp.tool(
        name="generate_pattern",
        description=(
            "Generate a customised Python implementation of a design pattern, "
            "using the caller's module name and main type name. Returns the "
            "rendered source code, ready to import. Supported patterns in this "
            "build: " + supported_slugs + ". Other patterns return a tool error "
            "directing the caller to `pattern_examples`."
        ),
    )
    def generate_pattern(
        pattern: str,
        type_name: str,
        module_name: str = "",
    ) -> dict:
        p = Pattern.from_key(pattern)
        try:
            files = generator.generate(p, type_name=type_name, module_name=module_name)
        except GenerationError as e:
            raise ValueError(str(e)) from e

        return {
            "pattern": p.name,
            "type_name": type_name,
            "module_name": module_name,
            "file_count": len(files),
            "files": [
                {"file_name": f.file_name, "source": f.source}
                for f in files
            ],
        }
