# Contributing to Taixu Guanxiang

Thank you for considering contributing to **Taixu Guanxiang**!

## Development Setup

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux / macOS: source .venv/bin/activate
pip install -e ".[dev]"
python -m pytest -q
```

## Adding or Improving YAML Rules (`bazi/rules/`)

All rules are declarative YAML documents evaluated by `bazi/rules/engine.py` without `eval()`.

```yaml
- id: CUSTOM-001
  name: 示例规则名称
  category: 性情
  level: C
  polarity: 0
  source: 《三命通会》传统命理通义
  when:
    all:
      - { fact: shishen.印, op: ">=", value: 2 }
  then:
    title: 简短标题
    claim: 结构化结论
    plain: 通俗易懂的现代白话解读。
  priority: 20
```

### Content & Licensing Guidelines
- **Original / Public-Domain Only**: All rule descriptions and dictionaries must be original writing or grounded in public-domain classics. Do not copy copyrighted modern books, paid course transcripts, or unattributed third-party text.
- **Consumer-Facing Output**: Keep plain-language copy objective, respectful, and free of deterministic fear-mongering.
- **Tests Required**: Every PR must pass `python -m pytest -q` (including unique rule IDs, schema validation, and conflict-resolution checks).
