"""refactor_to_pattern — apply a small, idempotent refactoring to a Python source."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from ..refactor import PatternRefactoringEngine, RefactoringError


def register_refactor_pattern(mcp: FastMCP) -> None:
    """Register the ``refactor_to_pattern`` tool on ``mcp``."""

    engine = PatternRefactoringEngine.get_instance()
    supported_ids = ", ".join(engine.supported_refactoring_ids())

    @mcp.tool(
        name="refactor_to_pattern",
        description=(
            "Apply a small, idempotent refactoring to a Python source. Returns the "
            "rewritten code plus a change log. Use validate_pattern first to "
            "discover which refactoring to apply. Supported in this build: "
            + supported_ids + "."
        ),
    )
    def refactor_to_pattern(source: str, refactoring: str) -> dict:
        try:
            result = engine.apply(source, refactoring_id=refactoring)
        except RefactoringError as e:
            raise ValueError(str(e)) from e

        return {
            "refactoring": refactoring,
            "changed": result.changed,
            "source": result.source,
            "log": result.log,
            "supported_refactorings": list(engine.supported_refactoring_ids()),
        }
