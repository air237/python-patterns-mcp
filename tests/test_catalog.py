"""Tests for the static pattern catalog."""

from python_patterns_mcp.catalog import Pattern, PatternCategory, PatternRegistry


def test_catalog_has_23_patterns() -> None:
    assert len(list(Pattern)) == 23


def test_each_category_has_expected_count() -> None:
    by_cat = {c: [p for p in Pattern if p.category == c] for c in PatternCategory}
    assert len(by_cat[PatternCategory.CREATIONAL]) == 5
    assert len(by_cat[PatternCategory.STRUCTURAL]) == 7
    assert len(by_cat[PatternCategory.BEHAVIORAL]) == 11


def test_from_key_accepts_enum_name_slug_and_display_name() -> None:
    assert Pattern.from_key("singleton") is Pattern.SINGLETON
    assert Pattern.from_key("Singleton") is Pattern.SINGLETON
    assert Pattern.from_key("SINGLETON") is Pattern.SINGLETON
    assert Pattern.from_key("chain-of-responsibility") is Pattern.CHAIN_OF_RESPONSIBILITY
    assert Pattern.from_key("Chain of Responsibility") is Pattern.CHAIN_OF_RESPONSIBILITY
    assert Pattern.from_key("CHAIN_OF_RESPONSIBILITY") is Pattern.CHAIN_OF_RESPONSIBILITY


def test_from_key_rejects_unknown() -> None:
    import pytest
    with pytest.raises(ValueError):
        Pattern.from_key("Funky Fresh")
    with pytest.raises(ValueError):
        Pattern.from_key("")


def test_reference_urls_are_refactoring_guru() -> None:
    for p in Pattern:
        assert p.reference_url.startswith("https://refactoring.guru/design-patterns/")
        assert p.reference_url.endswith(p.slug)


def test_registry_returns_metadata_for_every_pattern() -> None:
    reg = PatternRegistry.get_instance()
    assert len(reg.all()) == 23
    for p in Pattern:
        meta = reg.get(p)
        assert meta.intent
        assert meta.problem
        assert meta.python_note  # all 23 must have a Python note in our build


def test_registry_filters_by_category() -> None:
    reg = PatternRegistry.get_instance()
    creational = reg.by_category(PatternCategory.CREATIONAL)
    assert len(creational) == 5
    assert {m.pattern for m in creational} == {
        Pattern.ABSTRACT_FACTORY,
        Pattern.BUILDER,
        Pattern.FACTORY_METHOD,
        Pattern.PROTOTYPE,
        Pattern.SINGLETON,
    }
