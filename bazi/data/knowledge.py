"""传统命理白话辞典：六十日柱简评、常见神煞白话解释。

内容基于公有领域传统典籍（《三命通会》《渊海子平》等）原创白话整理，仅供传统文化体验参考。
"""
from __future__ import annotations

import json
import os

_DIR = os.path.dirname(os.path.abspath(__file__))
_cache: dict = {}


def _load(name: str) -> dict:
    if name not in _cache:
        with open(os.path.join(_DIR, name), encoding="utf-8") as f:
            _cache[name] = json.load(f)
    return _cache[name]


def day_pillar(gz: str) -> dict | None:
    """返回 {'level': '上等', 'brief': '...'} 或 None。"""
    return _load("daypillars.json").get(gz)


def shensha_note(name: str) -> str | None:
    """返回该神煞的白话解释。"""
    d = _load("shensha_plain.json")
    if name in d:
        return d[name]
    # 容错：名字里带顿号或后缀的条目（如「羊刃、血刃、驿马同柱」）
    for k, v in d.items():
        if k.startswith(name):
            return v
    return None
