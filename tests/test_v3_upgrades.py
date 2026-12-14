"""v3 升级验收：Bug 修复、扩充规则、大运流年联动、双人合盘与 Web 接口。"""
from __future__ import annotations

from bazi.pipeline import analyze
from bazi.rules.engine import load_rules, evaluate
from bazi.core.fortune import yongshen_wx, synthesize
from bazi.core.suiyun import scan, scan_dayun_liunian
from bazi.core.strength import _roots
from bazi.core.hepan import compare as hepan_compare
from bazi.report.md2html import convert as md2html
from bazi.web import _run_analysis

RULES = load_rules("bazi/rules")


def test_expanded_rules_loaded():
    assert len(RULES) >= 60, f"扩充后规则应 >= 60，当前 {len(RULES)}"
    ids = {r["id"] for r in RULES}
    assert "EXP-001" in ids and "EXP-020" in ids


def test_ys003_yongshen_wx_not_empty():
    """修复 YS-003：财多身弱时 yongshen_wx 不应为空集导致大运全滞。"""
    fake_chart = {"day_master": {"wx": "木", "strength": "弱"}}
    fake_claims = {
        "claims": [{
            "id": "YS-003",
            "category": "用神",
            "params": {"yongshen": "比劫"},
        }]
    }
    yw = yongshen_wx(fake_chart, fake_claims)
    assert "木" in yw["use"], f"比劫用神应推导出木：{yw}"
    assert len(yw["use"]) >= 1 and len(yw["avoid"]) < 5


def test_roots_include_opposite_polarity_same_element():
    """修复通根：甲木见卯（藏乙木）应算作强根。"""
    roots = _roots("甲", ["卯", "子"])
    assert any(r["zhi"] == "卯" and r["level"] == "强根" for r in roots), roots


def test_md2html_renders_fenced_code_block():
    md = "标题\n\n```\n木  ████  40.0%\n```\n\n正文"
    html_out = md2html(md)
    assert "<pre><code>" in html_out and "木  ████  40.0%" in html_out


def test_fortune_recent_respects_10_years():
    c = analyze("1990-05-20 08:30", "M", lon=116.41, liunian_years=10)
    sy = scan(c, 10)
    f = synthesize(c, evaluate(c, RULES), sy)
    assert len(f["recent"]) == 10
    assert len(f["five_dims"]) == 5
    assert f["day_master_image"]["title"]


def test_dayun_liunian_drilldown():
    c = analyze("1990-05-20 08:30", "M", lon=116.41)
    f = synthesize(c, evaluate(c, RULES), scan(c, 5))
    use_wx = set(f["yongshen"]["use"])
    avoid_wx = set(f["yongshen"]["avoid"])
    detail = scan_dayun_liunian(c, use_wx, avoid_wx)
    assert len(detail) >= 7
    assert len(detail[0]["years"]) >= 9
    for y in detail[0]["years"]:
        assert "year" in y and "ganzhi" in y and "label" in y


def test_hepan_compare():
    ca = analyze("1990-05-20 08:30", "M", lon=116.41)
    cb = analyze("1992-08-15 10:00", "F", lon=121.47)
    res = hepan_compare(ca, evaluate(ca, RULES), cb, evaluate(cb, RULES), "小明", "小红")
    assert 50 <= res["score"] <= 100
    assert len(res["dimensions"]) == 5
    assert res["advice"] and res["summary"]


def test_web_run_analysis_payload():
    payload = _run_analysis({
        "birth": "1990-05-20 08:30",
        "gender": "M",
        "lon": 116.41,
        "place": "北京市东城区",
        "years": 10,
    })
    for key in ("markdown", "html", "chart", "claims", "fortune", "dayun_detail", "shensha_notes", "glossary"):
        assert key in payload, f"缺少字段 {key}"
    assert len(payload["fortune"]["recent"]) == 10
