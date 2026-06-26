"""AST-based detection of GoF design patterns in Python source."""

from .base import DetectedPattern, PatternDetector
from .engine import PatternDetectionEngine

__all__ = ["DetectedPattern", "PatternDetector", "PatternDetectionEngine"]
