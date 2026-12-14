"""P3/P5 验收：规则引擎与报告。"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

import pytest

from bazi.pipeline import analyze
from bazi.rules.engine import load_rules, evaluate, resolve_fact, match
from bazi.core.suiyun import scan
from bazi.report.render import render

RULES = load_rules("bazi/rules")


def test_rule_count_and_ids():
    ids = [r["id"] for r in RULES]
    assert len(ids) == len(set(ids)), "规则 ID 重复"
    assert len(ids) >= 18, f"规则数不足 18：{len(ids)}"
    for r in RULES:
        assert r.get("source"), f"{r['id']} 缺出处"


def test_all_rules_have_valid_when():
    from bazi.rules.engine import _check
    c = analyze("1990-05-20 08:30", "M", lon=116.4)
    for r in RULES:
        when = r["when"]
        assert any(k in when for k in ("all", "any", "not")), f"{r['id']} when 非法"
        # 不应抛异常
        match(r, c)


def test_sample_chart_claims():
    c = analyze("1990-05-20 08:30", "M", lon=116.4)
    res = evaluate(c, RULES)
    assert res["claims"], "样例盘应至少命中一条规则"
    for h in res["claims"]:
        assert h["id"] and h["claim"] and h["source"]
        assert h["level"] in ("A", "B", "C")


def test_conflict_resolution():
    """互斥对不得同时出现。"""
    rng = random.Random(11)
    conflict_pairs = [
        {a, b}
        for r in RULES
        for b in r.get("conflicts_with", [])
        for a in [r["id"]]
    ]
    if not conflict_pairs:
        pytest.skip("无互斥对")
    for _ in range(300):
        dt = datetime(1960, 1, 1) + timedelta(days=rng.randrange(0, 22000),
                                               hours=rng.randrange(0, 24))
        c = analyze(dt, rng.choice(["M", "F"]), lon=rng.uniform(75, 135))
        ids = {h["id"] for h in evaluate(c, RULES)["claims"]}
        for pair in conflict_pairs:
            assert not pair <= ids, f"互斥对同时输出：{pair}"


def test_group_exclusive():
    """同一 group 只能输出一条。"""
    for _ in range(100):
        c = analyze(datetime(1985, 3, 3, 9), "M", lon=120)
        res = evaluate(c, RULES)
        groups = [h["group"] for h in res["claims"] if h["group"]]
        assert len(groups) == len(set(groups))


def test_no_crash_200_charts():
    rng = random.Random(5)
    for _ in range(200):
        dt = datetime(1950, 1, 1) + timedelta(days=rng.randrange(0, 27000),
                                              hours=rng.randrange(0, 24))
        c = analyze(dt, rng.choice(["M", "F"]), lon=rng.uniform(75, 135))
        c["suiyun"] = scan(c, 3)
        md = render(c, evaluate(c, RULES), c["suiyun"])
        assert "八字盘" in md and "能量强弱" in md
        assert len(md) > 500


def test_report_is_consumer_facing():
    """面向大众：不出现课程/老师/出处等字样，且只有 C 级带参考标记。"""
    c = analyze("1990-05-20 08:30", "M", lon=116.4)
    md = render(c, evaluate(c, RULES), scan(c, 3))
    for banned in ("课程", "老师", "出处", "置信度", "师门", "八字知识点汇编"):
        assert banned not in md, f"报告不该出现「{banned}」"
    assert "仅供参考" in md, "C 级提示应保留参考标记"


def test_suiyun_events():
    c = analyze("1990-05-20 08:30", "M", lon=116.4)
    s = scan(c, 5)
    assert len(s) == 5
    for y in s:
        assert "year" in y and "ganzhi" in y
