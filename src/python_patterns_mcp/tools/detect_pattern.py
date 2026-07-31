"""detect_pattern — parse Python source(s) and report which GoF design patterns
the contained classes participate in.
"""

from __future__ import annotations

from pathlib import Path

from mcp.server.fastmcp import FastMCP

from ..detect import PatternDetectionEngine

_MAX_FILES = 1000
_MAX_FILE_BYTES = 1_048_576  # 1 MB — mirrors Java parity


def register_detect_pattern(mcp: FastMCP) -> None:
    """Register the ``detect_pattern`` tool on ``mcp``."""

    engine = PatternDetectionEngine.get_instance()
    supported_slugs = ", ".join(sorted(p.slug for p in engine.supported_patterns()))

    @mcp.tool(
        name="detect_pattern",
        description=(
            "Parse Python source(s) and report which Gang of Four design patterns "
            "the contained classes / functions participate in. Returns per-instance "
            "confidence (0-1) and the structural signals that fired, with the "
            "originating file for every hit. Supports three input modes — pass "
            "exactly one of: 'source' (inline string), 'paths' (list of .py files "
            "on disk), or 'directory' (recursive scan, capped at 1000 files). "
            "Per-file failures (missing / too large / parse errors) are reported "
            "in 'errors' and do NOT abort the batch. Files larger than 1 MiB are "
            "skipped with an error entry. Supported patterns in this build: "
            + supported_slugs + "."
        ),
    )
    def detect_pattern(
        source: str | None = None,
        paths: list[str] | None = None,
        directory: str | None = None,
    ) -> dict:
        provided = sum(1 for x in (source, paths, directory) if x)
        if provided == 0:
            raise ValueError("Provide exactly one of: source, paths, directory")
        if provided > 1:
            raise ValueError("Provide exactly one of: source, paths, directory")

        units: list[tuple[str, str]] = []  # (label, source_text)
        errors: list[dict] = []

        if source is not None:
            units.append(("<inline>", source))
        elif paths is not None:
            for raw in paths:
                p = Path(raw)
                if not p.is_file():
                    errors.append({"path": raw, "error": "file not found"})
                    continue
                _read_file(p, units, errors)
        elif directory is not None:
            root = Path(directory)
            if not root.is_dir():
                raise ValueError(f"Directory not found: {directory}")
            collected = sorted(root.rglob("*.py"))
            if len(collected) > _MAX_FILES:
                raise ValueError(
                    f"Directory contains {len(collected)} .py files; "
                    f"cap is {_MAX_FILES}"
                )
            for p in collected:
                _read_file(p, units, errors)

        all_hits: list[dict] = []
        for label, text in units:
            try:
                hits = engine.detect(text, origin=label)
            except SyntaxError as e:
                errors.append({"path": label, "error": f"syntax error: {e}"})
                continue
            all_hits.extend(h.to_dict() for h in hits)

        return {
            "file_count": len(units),
            "hit_count": len(all_hits),
            "hits": all_hits,
            "errors": errors,
            "supported_patterns": [p.name for p in engine.supported_patterns()],
        }


def _read_file(p: Path, units: list, errors: list) -> None:
    """Read ``p`` into ``units`` respecting the per-file byte cap.

    Files that are too large or fail to open become entries in ``errors``.
    """
    try:
        size = p.stat().st_size
    except OSError as e:
        errors.append({"path": str(p), "error": str(e)})
        return
    if size > _MAX_FILE_BYTES:
        errors.append({
            "path": str(p),
            "error": (
                f"file too large: {size} bytes exceeds cap of "
                f"{_MAX_FILE_BYTES} bytes (1 MiB)"
            ),
        })
        return
    try:
        units.append((str(p), p.read_text(encoding="utf-8")))
    except OSError as e:
        errors.append({"path": str(p), "error": str(e)})
