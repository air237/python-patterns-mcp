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
    (Pattern.FACTORY_METHOD, "Button"),
    (Pattern.DECORATOR, "Notifier"),
    (Pattern.ADAPTER, "Payment"),
    (Pattern.STATE, "AudioPlayer"),
    (Pattern.COMMAND, "Text"),
    (Pattern.TEMPLATE_METHOD, "Report"),
    (Pattern.COMPOSITE, "Widget"),
    (Pattern.PROXY, "Image"),
    (Pattern.ABSTRACT_FACTORY, "Widget"),
    (Pattern.BRIDGE, "Renderer"),
    (Pattern.FACADE, "Payment"),
    (Pattern.VISITOR, "Ast"),
    (Pattern.CHAIN_OF_RESPONSIBILITY, "Auth"),
    (Pattern.MEDIATOR, "Dialog"),
    (Pattern.PROTOTYPE, "Config"),
    (Pattern.FLYWEIGHT, "Tile"),
    (Pattern.INTERPRETER, "Sql"),
    (Pattern.ITERATOR, "Playlist"),
    (Pattern.MEMENTO, "Document"),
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
    """When every pattern is supported by the generator we can't hit the
    "unsupported" branch through the public API. Bypass ``Pattern.from_key``
    and call ``generate`` with an arbitrary object as the pattern —
    ``_SUPPORTED`` membership fails and the same GenerationError fires."""
    from python_patterns_mcp.generate.generator import _SUPPORTED  # noqa: PLC2701
    gen = PatternGenerator.get_instance()
    # Sanity check the assumption we're testing.
    assert set(_SUPPORTED) == set(Pattern), (
        "generator supports all patterns; test needs to stub instead"
    )
    class _FakePattern:
        name = "FAKE"
        slug = "fake"
    with pytest.raises(GenerationError):
        gen.generate(_FakePattern(), type_name="X")  # type: ignore[arg-type]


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
