"""Tests for the pattern examples loader."""

from python_patterns_mcp.catalog import Pattern, PatternExamplesLoader

SUPPLIED_PATTERNS = [
    Pattern.SINGLETON,
    Pattern.BUILDER,
    Pattern.FACTORY_METHOD,
    Pattern.STRATEGY,
    Pattern.OBSERVER,
    Pattern.DECORATOR,
    Pattern.ADAPTER,
    Pattern.ITERATOR,
]


def test_every_supplied_pattern_has_at_least_one_example() -> None:
    loader = PatternExamplesLoader.get_instance()
    for p in SUPPLIED_PATTERNS:
        examples = loader.examples_for(p, include_source=False)
        assert examples, f"Expected at least one example for {p.name}"


def test_include_source_false_returns_no_bytes() -> None:
    loader = PatternExamplesLoader.get_instance()
    for ex in loader.examples_for(Pattern.SINGLETON, include_source=False):
        assert ex.source is None


def test_include_source_true_returns_source_text() -> None:
    loader = PatternExamplesLoader.get_instance()
    for ex in loader.examples_for(Pattern.SINGLETON, include_source=True):
        assert ex.source is not None
        assert "class Singleton" in ex.source or "__new__" in ex.source


def test_supplied_examples_are_valid_python() -> None:
    import ast

    loader = PatternExamplesLoader.get_instance()
    for p in SUPPLIED_PATTERNS:
        for ex in loader.examples_for(p, include_source=True):
            ast.parse(ex.source or "", filename=ex.file_name)
