"""规则引擎（P3）。

设计
----
1. 规则是数据（YAML），不是代码——可审计、可 diff、可溯源。
2. 条件用结构化 DSL，不 eval 字符串（安全、可静态检查）。
3. 冲突三层消解：同 group 取 priority 最高 → conflicts_with 显式互斥 → 并列输出。

条件 DSL
--------
when:
  all:                      # 全部满足
    - {fact: "shishen.官杀", op: ">=", value: 2}
  any:                      # 任一满足（可选）
    - {fact: "shensha.羊刃", op: ">", value: 0}
  not:                      # 取反（可选，单条）
    - {fact: "day_master.strength", op: "==", value: "强"}

fact 取值域：
  day_master.strength        强/弱
  day_master.strength_level  极强/强/稍强/极弱/弱/稍弱
  day_master.gan             日干
  pillar.month.zhi           月支
  shishen.<组>               比劫/食伤/财/官杀/印 的计数（含藏干）
  gan.<组>                   仅天干计数
  count_gan.<天干>           某天干出现次数（含藏干）
  shensha.<名>               神煞计数
  relation.<类型>            地支关系计数（冲/合/刑/害…）
  geju.purity                纯正/杂气/余气/不入
"""
from __future__ import annotations

import os
from typing import Any

import yaml

OPS = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    "in": lambda a, b: a in b,
    "not_in": lambda a, b: a not in b,
}


def _count_gan(chart: dict, gan: str) -> int:
    n = 0
    for p in chart["pillars"].values():
        if p["gan"] == gan:
            n += 1
        n += p["canggan"].count(gan)
    return n


def resolve_fact(chart: dict, fact: str) -> Any:
    if fact.startswith("facts."):
        cur = chart.get("facts", {})
        for part in fact.split(".")[1:]:
            if isinstance(cur, dict):
                cur = cur.get(part)
            else:
                return None
        return cur
    if fact.startswith("shishen_exact."):
        return chart.get("facts", {}).get("shishen_exact", {}).get(fact.split(".", 1)[1], 0)
    if fact.startswith("shishen."):
        return chart.get("shishen_count", {}).get(fact.split(".", 1)[1], 0)
    if fact.startswith("gan."):
        return chart.get("shishen_gan_count", {}).get(fact.split(".", 1)[1], 0)
    if fact.startswith("count_gan."):
        return _count_gan(chart, fact.split(".", 1)[1])
    if fact.startswith("shensha."):
        name = fact.split(".", 1)[1]
        return sum(1 for s in chart.get("shensha", []) if s["name"] == name)
    if fact.startswith("relation."):
        kind = fact.split(".", 1)[1]
        rel = (chart.get("relations") or {}).get("branch", {}).get("summary", {})
        return len(rel.get(kind, []))
    if fact.startswith("pillar."):
        _, pname, field = fact.split(".")
        return chart["pillars"][pname].get(field)
    if fact.startswith("geju."):
        return (chart.get("geju") or {}).get(fact.split(".", 1)[1])
    # 点路径直接取值
    cur: Any = chart
    for part in fact.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
    return cur


def _check(chart: dict, cond: dict) -> bool:
    fact = cond["fact"]
    op = cond.get("op", "==")
    val = cond.get("value")
    actual = resolve_fact(chart, fact)
    if actual is None:
        return False
    fn = OPS.get(op)
    if fn is None:
        raise ValueError(f"未知算子 {op}")
    try:
        return bool(fn(actual, val))
    except TypeError:
        return False


def match(rule: dict, chart: dict) -> bool:
    when = rule.get("when") or {}
    if "all" in when and not all(_check(chart, c) for c in when["all"]):
        return False
    if "any" in when and not any(_check(chart, c) for c in when["any"]):
        return False
    if "not" in when and any(_check(chart, c) for c in when["not"]):
        return False
    return True


def load_rules(path: str) -> list[dict]:
    rules: list[dict] = []
    if os.path.isfile(path):
        files = [path]
    else:
        files = sorted(
            os.path.join(path, f) for f in os.listdir(path) if f.endswith((".yaml", ".yml"))
        )
    for fp in files:
        with open(fp, encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or []
        for r in data:
            r["_file"] = os.path.basename(fp)
            rules.append(r)
    # 基本校验
    for r in rules:
        for k in ("id", "name", "when", "then"):
            if k not in r:
                raise ValueError(f"规则缺字段 {k}: {r}")
    ids = [r["id"] for r in rules]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        raise ValueError(f"规则 ID 重复: {dup}")
    return rules


def evaluate(chart: dict, rules: list[dict]) -> dict:
    """跑全部规则，返回命中清单（已消解冲突）。"""
    hits = []
    for r in rules:
        if match(r, chart):
            hits.append({
                "id": r["id"],
                "name": r["name"],
                "category": r.get("category", ""),
                "claim": r["then"].get("claim", ""),
                "plain": r["then"].get("plain", ""),
                "title": r["then"].get("title", ""),
                "polarity": r.get("polarity", 0),
                "params": r["then"].get("params", {}),
                "level": r.get("level", "C"),
                "source": r.get("source", ""),
                "priority": r.get("priority", 0),
                "group": r.get("group"),
                "conflicts_with": r.get("conflicts_with", []),
                "caveat": r["then"].get("caveat", ""),
            })

    # 1) 同组取最高优先级
    by_group: dict[str, list[dict]] = {}
    keep: list[dict] = []
    for h in hits:
        if h["group"]:
            by_group.setdefault(h["group"], []).append(h)
        else:
            keep.append(h)
    for g, items in by_group.items():
        items.sort(key=lambda x: (-x["priority"], x["id"]))
        keep.append(items[0])
        for loser in items[1:]:
            loser["_suppressed"] = f"同组 {g} 优先级低于 {items[0]['id']}"

    # 2) conflicts_with 互斥：保留优先级高的
    final: list[dict] = []
    for h in sorted(keep, key=lambda x: (-x["priority"], x["id"])):
        clash = next((f for f in final if f["id"] in h["conflicts_with"] or h["id"] in f["conflicts_with"]), None)
        if clash:
            h["_suppressed"] = f"与 {clash['id']} 互斥，保留高优先级"
            continue
        final.append(h)

    final.sort(key=lambda x: (-x["priority"], x["id"]))
    return {
        "claims": final,
        "suppressed": [h for h in hits if h.get("_suppressed")],
        "unmatched": [r["id"] for r in rules if r["id"] not in {h["id"] for h in hits}],
    }
