"""v2 功能：农历输入、地区库、白话报告。"""
from __future__ import annotations

import pytest

from bazi.pipeline import analyze
from bazi.data import geo
from bazi.rules.engine import load_rules, evaluate
from bazi.report.render import render

RULES = load_rules("bazi/rules")


def test_lunar_equals_solar():
    """农历四月廿六 应等于 阳历 1990-05-20，四柱一致。"""
    a = analyze("1990-05-20 08:30", "M", lon=116.41)
    b = analyze("1990-04-26 08:30", "M", lon=116.41, calendar="lunar")
    gz = lambda c: " ".join(c["pillars"][k]["gan"] + c["pillars"][k]["zhi"]
                            for k in ("year", "month", "day", "hour"))
    assert gz(a) == gz(b)
    assert b["input"]["calendar"] == "lunar"
    assert b["input"]["lunar_input"]["text"].endswith("四月廿六")


def test_lunar_leap_month():
    """2020 闰四月：勾选闰月后应落在不同的公历日期。"""
    normal = analyze("2020-04-15 12:00", "M", lon=120, calendar="lunar")
    leap = analyze("2020-04-15 12:00", "M", lon=120, calendar="lunar", leap_month=True)
    assert normal["input"]["birth"] != leap["input"]["birth"]


def test_geo_stats():
    st = geo.stats()
    assert st["provinces"] >= 31
    assert st["cities"] >= 300
    assert st["areas"] >= 3000


def test_geo_lookup_levels():
    g = geo.lookup("河北省", "石家庄市", "正定县")
    assert 113 < g["lng"] < 116 and 37 < g["lat"] < 39
    assert g["level"] == "area"
    # 只给省，退回省会代表点
    g2 = geo.lookup("河北省")
    assert g2["level"] == "province"


def test_geo_unknown_raises():
    with pytest.raises(KeyError):
        geo.lookup("不存在的省")


def test_report_has_plain_language():
    c = analyze("1990-05-20 08:30", "M", lon=116.41)
    md = render(c, evaluate(c, RULES))
    assert "一句话" in md
    assert "这段在说什么" in md
    assert "里面这些词是什么意思" in md
    # 每条提示都应是「人话标题：解释」形式，不出现纯术语标题
    assert "**婚姻宜迟不宜早**" in md or "**能量偏弱，宜借力**" in md


def test_report_big_four_terms_annotated():
    c = analyze("1990-05-20 08:30", "M", lon=116.41)
    md = render(c, evaluate(c, RULES))
    for term in ("日主", "月令", "用神", "格局"):
        assert term in md
    # 词典里给出解释
    assert "代表你自己" in md


def test_every_liunian_has_note():
    """每个流年都必须有解释，不能空着。"""
    from bazi.core.suiyun import scan
    c = analyze("1990-05-20 08:30", "M", lon=116.41)
    for y in scan(c, 5):
        assert y.get("base_note"), f"{y['year']} 缺基础解释"


def test_report_has_pillar_glossary_and_more_items():
    c = analyze("1990-05-20 08:30", "M", lon=116.41)
    md = render(c, evaluate(c, RULES))
    assert "这张表每一行是什么意思" in md
    assert "四柱各管哪一段人生" in md
    # 优势/留意 各至少 2 条
    assert md.count("- **") > 20


def test_wuxing_structure():
    """五行占比合计约 100，且能给出最旺/最弱。"""
    c = analyze("1990-05-20 08:30", "M", lon=116.41)
    wx = c["facts"]["wuxing"]
    total = sum(wx["pct"].values())
    assert 99 <= total <= 101, total
    assert wx["strongest"] in "木火土金水"
    assert wx["weakest"] in "木火土金水"
    assert wx["notes"]


def test_report_has_wuxing_section():
    c = analyze("1990-05-20 08:30", "M", lon=116.41)
    md = render(c, evaluate(c, RULES))
    assert "你的五行结构" in md
    assert "█" in md or "░" in md


def test_pattern_rules_exist():
    ids = {r["id"] for r in RULES}
    for pid in ("PT-001", "PT-003", "PT-004"):
        assert pid in ids
    assert len(RULES) >= 40
