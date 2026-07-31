"""Tests for the detect_pattern MCP tool's file-size safety cap."""

import os
import tempfile

from python_patterns_mcp.server import build_server


def _detect_fn():
    srv = build_server()
    manager = srv._tool_manager  # noqa: SLF001
    return manager._tools["detect_pattern"].fn  # noqa: SLF001


def test_detect_pattern_skips_oversized_files() -> None:
    """A file larger than 1 MiB is reported in ``errors`` but the batch
    continues processing the other files."""
    detect = _detect_fn()
    with tempfile.TemporaryDirectory() as tmpdir:
        big = os.path.join(tmpdir, "big.py")
        small = os.path.join(tmpdir, "small.py")
        with open(big, "w") as f:
            # 1.5 MB of comments — still parseable but well over the cap.
            f.write("# " + "x" * 1_500_000 + "\nclass X: pass\n")
        with open(small, "w") as f:
            f.write(
                "class Small:\n"
                "    _instance = None\n"
                "    def __new__(cls): return cls._instance\n"
            )
        result = detect(paths=[big, small])
    assert result["file_count"] == 1, "small.py should still be processed"
    assert len(result["errors"]) == 1
    err = result["errors"][0]
    assert err["path"].endswith("big.py")
    assert "file too large" in err["error"]


def test_detect_pattern_reports_missing_files() -> None:
    """A non-existent path becomes an error entry, not an exception."""
    detect = _detect_fn()
    result = detect(paths=["/does/not/exist.py"])
    assert result["file_count"] == 0
    assert len(result["errors"]) == 1
    assert result["errors"][0]["error"] == "file not found"


def test_detect_pattern_rejects_multiple_input_modes() -> None:
    """Cannot pass both source and paths."""
    import pytest
    detect = _detect_fn()
    with pytest.raises(ValueError, match="exactly one of"):
        detect(source="class X: pass", paths=["/tmp/foo.py"])


def test_detect_pattern_rejects_zero_input_modes() -> None:
    """Must pass at least one of source/paths/directory."""
    import pytest
    detect = _detect_fn()
    with pytest.raises(ValueError, match="exactly one of"):
        detect()
