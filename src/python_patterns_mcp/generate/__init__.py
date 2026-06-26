"""Pattern code generator. Renders Jinja2 templates into customised
implementation files (singleton, builder, strategy, observer)."""

from .generator import GeneratedFile, GenerationError, PatternGenerator

__all__ = ["GenerationError", "GeneratedFile", "PatternGenerator"]
