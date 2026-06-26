"""Server bootstrap. Builds a FastMCP instance, registers the seven tools,
and runs it over stdio (the standard MCP transport).
"""

from __future__ import annotations

import logging
import sys

from mcp.server.fastmcp import FastMCP

from . import SERVER_NAME, __version__
from .tools import (
    register_detect_pattern,
    register_generate_pattern,
    register_list_patterns,
    register_pattern_examples,
    register_ping,
    register_refactor_pattern,
    register_validate_pattern,
)

# stdio MCP uses stdout exclusively for JSON-RPC frames — every log line MUST
# go to stderr, never stdout.
_log = logging.getLogger(SERVER_NAME)


def build_server() -> FastMCP:
    """Build a fully-wired :class:`FastMCP` instance. Exposed for tests."""

    mcp = FastMCP(SERVER_NAME)
    # FastMCP doesn't take a version kwarg; override the inner lowlevel server
    # so initialize() reports our package version instead of the MCP SDK version.
    if hasattr(mcp, "_mcp_server"):
        try:
            mcp._mcp_server.version = __version__  # type: ignore[attr-defined]
        except AttributeError:
            # Future SDK versions may rename or freeze this — non-fatal.
            pass

    # Names match what `tools/list` will return to the client.
    registered_names = [
        "ping",
        "list_patterns",
        "pattern_examples",
        "generate_pattern",
        "detect_pattern",
        "validate_pattern",
        "refactor_to_pattern",
    ]

    register_ping(mcp, lambda: registered_names)
    register_list_patterns(mcp)
    register_pattern_examples(mcp)
    register_generate_pattern(mcp)
    register_detect_pattern(mcp)
    register_validate_pattern(mcp)
    register_refactor_pattern(mcp)

    return mcp


def main() -> None:
    """Entry point — start the stdio MCP server."""

    logging.basicConfig(
        level=logging.INFO,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)-5s %(name)s — %(message)s",
    )
    _log.info("%s %s starting (stdio transport)", SERVER_NAME, __version__)

    mcp = build_server()
    mcp.run()  # blocks on stdio until the client closes stdin


if __name__ == "__main__":
    main()
