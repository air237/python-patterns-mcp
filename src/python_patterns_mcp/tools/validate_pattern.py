"""validate_pattern — verify pattern implementation quality in a Python source.

Returns issues grouped by ERROR / WARNING / INFO with a suggestion for each.
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from ..catalog import Pattern
from ..validate import PatternValidationEngine


def register_validate_pattern(mcp: FastMCP) -> None:
    """Register the ``validate_pattern`` tool on ``mcp``."""

    engine = PatternValidationEngine.get_instance()
    supported_slugs = ", ".join(sorted(p.slug for p in engine.supported_patterns()))

    @mcp.tool(
        name="validate_pattern",
        description=(
            "Validate the implementation quality of design-pattern instances in a "
            "Python source. Returns issues grouped by ERROR / WARNING / INFO, each "
            "with a concrete suggestion. Pass 'pattern' to focus on one; omit to "
            "validate every supported pattern in the source. Supported in this "
            "build: " + supported_slugs + "."
        ),
    )
    def validate_pattern(source: str, pattern: str | None = None) -> dict:
        if pattern is None:
            issues = engine.validate_all(source)
            scope = "all"
        else:
            p = Pattern.from_key(pattern)
            issues = engine.validate(source, p)
            scope = p.name

        by_severity = {"ERROR": [], "WARNING": [], "INFO": []}
        for issue in issues:
            by_severity[issue.severity.name].append(issue.to_dict())

        return {
            "scope": scope,
            "issue_count": len(issues),
            "errors": by_severity["ERROR"],
            "warnings": by_severity["WARNING"],
            "infos": by_severity["INFO"],
            "supported_patterns": [p.name for p in engine.supported_patterns()],
        }
