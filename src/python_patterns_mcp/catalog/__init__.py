"""Pattern catalog: the 23 GoF design patterns as Python data."""

from .examples_loader import PatternExamplesLoader
from .pattern import Pattern, PatternCategory
from .registry import PatternRegistry

__all__ = ["Pattern", "PatternCategory", "PatternRegistry", "PatternExamplesLoader"]
