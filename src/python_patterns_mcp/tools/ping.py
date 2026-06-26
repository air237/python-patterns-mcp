"""ping — health-check tool. Returns server name, version, and the list of
currently registered MCP tool names. No arguments.
"""

from __future__ import annotations

from collections.abc import Callable

from mcp.server.fastmcp import FastMCP

from .. import SERVER_NAME, __version__


def register_ping(mcp: FastMCP, tool_list_supplier: Callable[[], list[str]]) -> None:
    """Register the ``ping`` tool on ``mcp``."""

    @mcp.tool(
        name="ping",
        description=(
            "Health-check tool. Returns server name, version, and the list of "
            "currently registered MCP tools. Takes no arguments."
        ),
    )
    def ping() -> dict:
        return {
            "server": SERVER_NAME,
            "version": __version__,
            "tools": tool_list_supplier(),
        }
