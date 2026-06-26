# python-patterns-mcp

> A **Model Context Protocol (MCP)** server that exposes the 23 Gang of Four
> design patterns to AI coding agents — **generation**, **canonical examples**,
> **AST-based detection**, **validation**, and **anti-pattern refactoring**
> for **Python** codebases.

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-1.x-purple)](https://modelcontextprotocol.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)

This is the Python sibling of [java-patterns-mcp](https://github.com/air237/java-patterns-mcp).
Same 7-tool API, same intent — but every example, detector, validator, and
refactoring is rewritten around **Python idioms** (`__new__`, `dataclass`,
`abc.ABC`, generators, `weakref.WeakSet`, `functools.singledispatch`, …).

---

## Why a Python version

Generic LLMs can describe design patterns, but their generated Python code
often misses Pythonic alternatives — a class-based Strategy when a callable
parameter would do, a metaclass Singleton when a module would suffice, a
hand-rolled iterator when a generator function is one line shorter. And no
LLM can deterministically scan a real codebase to say *"this class is a
half-broken Singleton because `__init__` re-runs on every call"*.

This MCP server fills that gap with **deterministic, AST-backed tooling**.

## Tools

| Tool | What it does |
|---|---|
| `ping` | Health check — server name, version, registered tools |
| `list_patterns` | All 23 GoF patterns with intent / problem / Python note / refactoring.guru URL |
| `pattern_examples` | Canonical, runnable Pythonic example source(s) for a pattern |
| `generate_pattern` | Render a customised implementation (your `type_name`, your `module_name`) |
| `detect_pattern` | AST-based detection: inline source, file list, or recursive directory scan |
| `validate_pattern` | Pattern-specific code-quality check (ERROR / WARNING / INFO) |
| `refactor_to_pattern` | Idempotent AST rewrite — turn anti-pattern code into proper pattern |

### Coverage in this build

| Capability | Supported patterns |
|---|---|
| `list_patterns` | All **23** GoF patterns |
| `pattern_examples` | **8** patterns: Singleton, Builder, Factory Method, Strategy, Observer, Decorator, Adapter, Iterator |
| `generate_pattern` | **4** patterns: Singleton, Builder, Strategy, Observer |
| `detect_pattern` | **4** patterns: Singleton, Builder, Strategy, Observer |
| `validate_pattern` | **3** patterns: Singleton, Builder, Strategy |
| `refactor_to_pattern` | **2** refactorings: `singleton-add-new-guard`, `singleton-add-init-once-guard` |

Adding a new pattern is a matter of dropping a file in `resources/examples/<slug>/` and (for the AST tools) writing a small detector / validator / refactoring class. PRs welcome.

## Requirements

- **Python 3.11+** (uses `Self`, `slots=True` dataclasses, `match`-friendly enums)
- **`mcp` SDK** ≥ 1.2.0 (provides `FastMCP`)
- **`jinja2`** ≥ 3.1.0 (for `generate_pattern`)

## Install

```bash
git clone https://github.com/<you>/python-patterns-mcp.git
cd python-patterns-mcp
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

> If you sit behind a corporate `pip.conf` that points at a private mirror,
> bypass it with `PIP_CONFIG_FILE=/dev/null pip install -e ".[dev]"`.

## Run

```bash
python -m python_patterns_mcp
```

The server speaks the standard MCP stdio transport — stdin for JSON-RPC
requests, stdout for JSON-RPC responses, **stderr** for all log lines (so
stdout stays clean). It blocks until stdin closes.

A convenience console script is also installed: `python-patterns-mcp`.

## Smoke test

```bash
python tests/smoke_stdio.py
```

This script boots the server as a subprocess, exchanges 7 JSON-RPC frames,
and prints the parsed responses for `initialize`, `tools/list`, `ping`,
`list_patterns`, `detect_pattern`, `generate_pattern`, and `pattern_examples`.

Expected tail:

```
Received 7 response(s) on stdout

[initialize] serverInfo={'name': 'python-patterns-mcp', 'version': '0.1.0'}
[tools/list] 7 tools: ping, list_patterns, pattern_examples, generate_pattern,
             detect_pattern, validate_pattern, refactor_to_pattern
[ping] {'server': 'python-patterns-mcp', 'version': '0.1.0', ...}
[list_patterns] 5 entries
[detect_pattern] 1 hit(s); errors=[]
  • SINGLETON @ Logger (conf=0.95, signals=3)
[generate_pattern] produced 1 file: config.py
[pattern_examples] pattern=ITERATOR, files=1: name_roster.py
```

## Unit tests

```bash
pytest -v
# 36 passed in 0.5s
```

The test suite covers every tool end-to-end. A particularly satisfying test
is `test_refactored_singleton_runs`: it takes a plain class, applies two
refactorings in sequence, **executes** the result, and asserts the rewritten
class genuinely behaves like a singleton.

## Wire into OpenCode

Add to `~/.config/opencode/opencode.json`:

```jsonc
{
  "mcp": {
    "python-patterns": {
      "type": "local",
      "command": [
        "/Users/<you>/git/com/python-patterns-mcp/.venv/bin/python",
        "-m",
        "python_patterns_mcp"
      ]
    }
  }
}
```

OpenCode then sees all 7 tools under the `python-patterns` namespace.

## Example: ask the agent to fix a Singleton

```
detect_pattern { source: "class Logger:\n    _instance = None\n    def __new__(cls):\n        ..." }
→ 1 hit: SINGLETON @ Logger (confidence 0.6) — no threading lock, __new__+__init__ collision

validate_pattern { source: "...", pattern: "singleton" }
→ 2 warnings: __init__ re-runs every call; no threading.Lock

refactor_to_pattern { source: "...", refactoring: "singleton-add-init-once-guard" }
→ rewritten source with a `_initialized` guard at the top of __init__
```

## Project layout

```
python-patterns-mcp/
├── pyproject.toml
├── README.md
├── LICENSE
├── resources/
│   ├── catalog/patterns.json           ← refactoring.guru-style metadata
│   ├── examples/<slug>/*.py            ← canonical Pythonic examples
│   └── templates/<slug>/*.py.jinja     ← code-generation templates
├── src/python_patterns_mcp/
│   ├── __init__.py
│   ├── __main__.py                     ← `python -m python_patterns_mcp`
│   ├── server.py                       ← FastMCP bootstrap
│   ├── catalog/                        ← Pattern enum + registry + examples
│   ├── tools/                          ← 7 MCP tool handlers
│   ├── generate/                       ← Jinja2 generator
│   ├── detect/                         ← AST-based detectors
│   ├── validate/                       ← pattern-quality validators
│   └── refactor/                       ← AST rewriters
└── tests/
    ├── test_catalog.py
    ├── test_examples.py
    ├── test_generator.py
    ├── test_detect.py
    ├── test_validate.py
    ├── test_refactor.py
    ├── test_server.py
    └── smoke_stdio.py                  ← end-to-end stdio smoke test
```

## License

[MIT](./LICENSE) © 2026 contributors.

Pattern examples are adapted from
[refactoring.guru](https://refactoring.guru/design-patterns/python) and the
original *Design Patterns: Elements of Reusable Object-Oriented Software*
(Gamma, Helm, Johnson, Vlissides). All adapted code is original
re-implementation; no third-party source is reproduced verbatim.
