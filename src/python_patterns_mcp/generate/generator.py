"""Render Jinja2 templates from ``resources/templates/<slug>/*.py.jinja``
into customised Python source files.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from jinja2 import BaseLoader, Environment, StrictUndefined, TemplateNotFound

from ..catalog import Pattern


class GenerationError(ValueError):
    """Raised when generation is not possible for the requested pattern."""


@dataclass(frozen=True, slots=True)
class GeneratedFile:
    file_name: str
    source: str


_SUPPORTED: frozenset[Pattern] = frozenset({
    Pattern.SINGLETON,
    Pattern.BUILDER,
    Pattern.STRATEGY,
    Pattern.OBSERVER,
    Pattern.FACTORY_METHOD,
    Pattern.DECORATOR,
    Pattern.ADAPTER,
    Pattern.STATE,
    Pattern.COMMAND,
    Pattern.TEMPLATE_METHOD,
    Pattern.COMPOSITE,
    Pattern.PROXY,
    Pattern.ABSTRACT_FACTORY,
    Pattern.BRIDGE,
    Pattern.FACADE,
    Pattern.VISITOR,
    Pattern.CHAIN_OF_RESPONSIBILITY,
    Pattern.MEDIATOR,
    Pattern.PROTOTYPE,
    Pattern.FLYWEIGHT,
    Pattern.INTERPRETER,
    Pattern.ITERATOR,
    Pattern.MEMENTO,
})


class PatternGenerator:
    """Singleton generator backed by Jinja2."""

    _instance: PatternGenerator | None = None

    def __new__(cls) -> PatternGenerator:
        if cls._instance is None:
            inst = super().__new__(cls)
            inst._env = Environment(  # type: ignore[attr-defined]
                loader=_ResourceLoader(),
                autoescape=False,
                undefined=StrictUndefined,
                keep_trailing_newline=True,
            )
            cls._instance = inst
        return cls._instance

    @classmethod
    def get_instance(cls) -> PatternGenerator:
        return cls()

    def supported_patterns(self) -> list[Pattern]:
        return sorted(_SUPPORTED, key=lambda p: p.name)

    def generate(
        self,
        pattern: Pattern,
        *,
        type_name: str,
        module_name: str = "",
    ) -> list[GeneratedFile]:
        if pattern not in _SUPPORTED:
            raise GenerationError(
                f"Generation not yet implemented for {pattern.name}. "
                f"Try pattern_examples instead. Supported: "
                + ", ".join(p.name for p in self.supported_patterns())
            )

        _validate_type_name(type_name)
        if module_name:
            _validate_module_name(module_name)

        # Each generator pattern has exactly one template file per file-output
        # in its template directory.
        template_files = _list_template_files(pattern.slug)
        if not template_files:
            raise GenerationError(
                f"No templates found for pattern {pattern.name} under "
                f"resources/templates/{pattern.slug}/"
            )

        out: list[GeneratedFile] = []
        for tmpl_name in template_files:
            template_path = f"templates/{pattern.slug}/{tmpl_name}"
            template = self._env.get_template(template_path)  # type: ignore[attr-defined]
            rendered = template.render(
                type_name=type_name,
                module_name=module_name or _snake_case(type_name),
                snake_name=_snake_case(type_name),
            )
            # File name = template name minus ".jinja"
            file_name = tmpl_name[: -len(".jinja")] if tmpl_name.endswith(".jinja") else tmpl_name
            # Replace placeholder filename markers
            file_name = file_name.replace("__type__", _snake_case(type_name))
            out.append(GeneratedFile(file_name=file_name, source=rendered))

        return out


# ─── helpers ───────────────────────────────────────────────────────────────

_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_CAMEL_BOUNDARY_RE = re.compile(r"(?<!^)(?=[A-Z])")


def _validate_type_name(name: str) -> None:
    if not _IDENT_RE.match(name):
        raise GenerationError(
            f"Invalid type_name: {name!r}. Must be a valid Python identifier "
            f"(letters, digits, underscore; cannot start with a digit)."
        )


def _validate_module_name(name: str) -> None:
    parts = name.split(".")
    for part in parts:
        if not _IDENT_RE.match(part):
            raise GenerationError(
                f"Invalid module_name: {name!r}. Each dotted segment must be a "
                f"valid Python identifier."
            )


def _snake_case(name: str) -> str:
    """``MyAwesomeClass`` -> ``my_awesome_class``."""
    return _CAMEL_BOUNDARY_RE.sub("_", name).lower()


def _list_template_files(slug: str) -> list[str]:
    # Installed package
    try:
        pkg_dir = resources.files("python_patterns_mcp").joinpath(
            "resources", "templates", slug
        )
        if pkg_dir.is_dir():
            return sorted(p.name for p in pkg_dir.iterdir() if p.name.endswith(".jinja"))
    except (FileNotFoundError, ModuleNotFoundError):
        pass

    # Repository source fallback
    here = Path(__file__).resolve()
    for ancestor in here.parents:
        candidate = ancestor / "resources" / "templates" / slug
        if candidate.is_dir():
            return sorted(p.name for p in candidate.iterdir() if p.suffix == ".jinja")

    return []


class _ResourceLoader(BaseLoader):
    """Jinja loader that reads templates from the bundled ``resources/`` tree."""

    def get_source(self, environment, template):  # type: ignore[override]
        # ``template`` is relative to the resources/ root, e.g.
        # "templates/singleton/singleton.py.jinja".
        try:
            pkg = resources.files("python_patterns_mcp").joinpath("resources", template)
            if pkg.is_file():
                source = pkg.read_text(encoding="utf-8")
                return source, None, lambda: True
        except (FileNotFoundError, ModuleNotFoundError):
            pass

        here = Path(__file__).resolve()
        for ancestor in here.parents:
            candidate = ancestor / "resources" / template
            if candidate.is_file():
                source = candidate.read_text(encoding="utf-8")
                # Capture stat at load time so Jinja can detect changes.
                # Bind both `candidate` and `mtime` as default args to the lambda
                # so it doesn't close over the loop variable.
                mtime = candidate.stat().st_mtime
                return (
                    source,
                    str(candidate),
                    lambda c=candidate, m=mtime: c.stat().st_mtime == m,
                )

        raise TemplateNotFound(template)


__all__ = ["GeneratedFile", "GenerationError", "PatternGenerator"]
