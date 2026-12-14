# Taixu Guanxiang (太虚观象 · v4)

English | [简体中文](README.md)

[![Tests](https://github.com/l33178207-glitch/taixu-guanxiang/actions/workflows/test.yml/badge.svg)](https://github.com/l33178207-glitch/taixu-guanxiang/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)

A **pure-Python, zero-database, zero-external-API** Chinese BaZi (Four Pillars of Destiny) calculation engine, declarative YAML rule evaluator, and interactive report generator.

> Built for traditional Chinese cultural computing and declarative rule-engine exploration. Outputs are for cultural reference only and must not be used for medical, financial, or critical life decisions.

---

## Screenshots

| Interactive Compass Home | Structured Reading Report |
| :---: | :---: |
| ![Interactive Compass Home](docs/screenshot-home.png) | ![Structured Reading Report](docs/screenshot-report.png) |

---

## Key Features

- **100% Local & Offline-Capable**: Pure Python + stdlib HTTP server with only two lightweight dependencies (`lunar_python`, `PyYAML`). No external LLM APIs or databases required.
- **True Solar Time & Full Calendar Engine**: Calculates Four Pillars, solar terms, hidden stems, Ten Gods (十神), Five Elements (五行), strength grading, classical patterns (格局), interactions (刑冲合害), and 10-year / annual cycles (大运流年).
- **Declarative YAML Rule Engine (`bazi/rules/`)**: Supports composable boolean logic (`all` / `any` / `not`), conflict resolution (`conflicts_with`), priority sorting, and mutually exclusive groups (`group`).
- **Solo & Compatibility (合盘) Reports**: Generates structured JSON, Markdown, and a clean interactive web UI with built-in sample profiles.
- **Security & Testing Built-In**: Binds to `127.0.0.1` by default, enforces strict HTTPS `Origin` and trusted reverse-proxy validation for public deployments (see [DEPLOY.md](DEPLOY.md)), and ships with a comprehensive `pytest` suite.

---

## Quick Start

Requires Python 3.11+ (3.12 recommended):

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/` or `http://localhost:8000/` in your browser. You can also install it as a standard Python package:

```sh
pip install -e .
taixu-web --port 8000
```

### Docker

```sh
docker compose up -d --build
```

---

## Architecture

- `bazi/core/` — Calendar, true solar time, chart generation, strength, patterns, interactions, shensha, fortune cycles, and two-chart compatibility (`hepan.py`).
- `bazi/rules/` — Declarative YAML rule engine (`engine.py`) and modular rulebases (`yongshen.yaml`, `liuqin.yaml`, `duanyu.yaml`, `patterns.yaml`, `expanded.yaml`, `extra.yaml`).
- `bazi/data/` — Geographic longitude lookup and original plain-language classical dictionaries.
- `bazi/report/` — Markdown/HTML rendering and zero-framework frontend assets.
- `bazi/web.py` & `bazi/cli.py` — HTTP API server and CLI entrypoints.
- `tests/` — Automated `pytest` suites covering calendar edge cases, rule conflict resolution, 200-chart fuzz tests, and HTTP origin/proxy transport security.

---

## Running Tests

```sh
pip install pytest
python -m pytest -q
```

---

## License & Third-Party Notices

- Source code is licensed under the [MIT License](LICENSE).
- Third-party dependency and dataset attributions (`lunar-python`, `PyYAML`, `88250/city-geo`) are documented in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
