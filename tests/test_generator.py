"""Tests for the pattern code generator."""

import ast

import pytest

from python_patterns_mcp.catalog import Pattern
from python_patterns_mcp.generate import GenerationError, PatternGenerator


@pytest.mark.parametrize("pattern, type_name", [
    (Pattern.SINGLETON, "Logger"),
    (Pattern.BUILDER, "Pizza"),
    (Pattern.STRATEGY, "Compression"),
    (Pattern.OBSERVER, "Event"),
])
def test_supported_patterns_render(pattern: Pattern, type_name: str) -> None:
    gen = PatternGenerator.get_instance()
    files = gen.generate(pattern, type_name=type_name)
    assert files, f"{pattern.name} produced no files"
    for f in files:
        # Every generated file must be syntactically valid Python.
        ast.parse(f.source, filename=f.file_name)
        # The user-supplied type name must appear in the source.
        assert type_name in f.source


def test_unsupported_pattern_raises() -> None:
    gen = PatternGenerator.get_instance()
    with pytest.raises(GenerationError):
        gen.generate(Pattern.VISITOR, type_name="X")


def test_invalid_type_name_rejected() -> None:
    gen = PatternGenerator.get_instance()
    with pytest.raises(GenerationError):
        gen.generate(Pattern.SINGLETON, type_name="1Bad")
    with pytest.raises(GenerationError):
        gen.generate(Pattern.SINGLETON, type_name="has space")


def test_generated_singleton_is_a_singleton() -> None:
    """End-to-end sanity check: exec the generated source and verify singleton."""
    gen = PatternGenerator.get_instance()
    files = gen.generate(Pattern.SINGLETON, type_name="MyLogger")
    namespace: dict = {}
    exec(files[0].source, namespace)
    cls = namespace["MyLogger"]
    a, b = cls(), cls()
    assert a is b


def test_generated_builder_builds() -> None:
    gen = PatternGenerator.get_instance()
    files = gen.generate(Pattern.BUILDER, type_name="Cake")
    namespace: dict = {}
    exec(files[0].source, namespace)
    builder = namespace["Cake"].builder("chocolate")
    product = builder.build()
    assert product.name == "chocolate"
