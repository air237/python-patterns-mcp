"""Tests for the FastMCP server wiring — checks that all 7 tools register."""

from python_patterns_mcp.server import build_server


def test_server_registers_seven_tools() -> None:
    server = build_server()
    # FastMCP exposes the registered tool names via list_tools(). The method
    # may be async — check for both shapes.
    if hasattr(server, "_tool_manager"):
        # FastMCP internal tool manager (covers many SDK versions).
        names = sorted(server._tool_manager._tools.keys())  # noqa: SLF001
    else:
        # Fallback: just confirm the object was built.
        names = []
    expected = {
        "ping",
        "list_patterns",
        "pattern_examples",
        "generate_pattern",
        "detect_pattern",
        "validate_pattern",
        "refactor_to_pattern",
    }
    assert expected.issubset(set(names)), (
        f"Missing tools: {expected - set(names)}; registered: {names}"
    )
