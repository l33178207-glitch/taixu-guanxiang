"""双人合盘（缘分与五行互补分析）。

基于双方原局的五个维度进行透明推演：
1. 日主契合度（天干五合、五行生克与阴阳互补）
2. 夫妻宫互动（双日支六合、三合、半合、刑冲害破）
3. 喜用神互补（对方的优势五行是否正好是你的喜用神）
4. 五行能量填补（是否补足对方缺失或极弱的五行）
5. 年柱根基（家庭背景与原生节奏的呼应）
"""
from __future__ import annotations

from .relations import (
    WUHE,
    _CHONG_N,
    _HAI_N,
    _LIUHE_N,
    _PO_N,
    _pair_key,
    ZIMAO,
    SANHE,
)
from .fortune import yongshen_wx

SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def _branch_rel(z1: str, z2: str) -> tuple[str, str]:
    """判定两支关系，返回 (关系类型, 简述)。"""
    if z1 == z2:
        return "同支", f"{z1}{z2}同频，生活节奏相近"
    key = _pair_key(z1, z2)
    if key in _LIUHE_N:
        return "六合", f"{z1}{z2}六合，彼此吸引、容易默契"
    for elem, trio in SANHE.items():
        if z1 in trio and z2 in trio:
            return "半三合", f"{z1}{z2}半合{elem}局，方向一致、容易成事"
    if key in _CHONG_N:
        return "相冲", f"{z1}{z2}相冲，观念或习惯有碰撞，需要多留空间"
    if key == _pair_key(*ZIMAO):
        return "相刑", f"{z1}{z2}相刑，容易因小事较真"
    if key in _HAI_N:
        return "相害", f"{z1}{z2}相害，相处细节上容易互相消耗"
    if key in _PO_N:
        return "相破", f"{z1}{z2}相破，偶有小摩擦但不伤大雅"
    return "平和", f"{z1}与{z2}无明显冲克，相处自然"


def compare(
    chart_a: dict,
    claims_a: dict,
    chart_b: dict,
    claims_b: dict,
    name_a: str = "甲方",
    name_b: str = "乙方",
) -> dict:
    """对两个已完成 analyze() 的命盘进行双人合盘分析。"""
    dm_a = chart_a["day_master"]
    dm_b = chart_b["day_master"]
    ga, gb = dm_a["gan"], dm_b["gan"]
    wxa, wxb = dm_a["wx"], dm_b["wx"]
    yya, yyb = dm_a["yin_yang"], dm_b["yin_yang"]

    highlights: list[dict] = []
    dimensions: list[dict] = []

    # 1. 日主契合度（满分 25）
    s1 = 15
    hua = WUHE.get(ga + gb) or WUHE.get(gb + ga)
    if hua:
        s1 = 24
        d1_tag = f"天干五合（合化{hua}）"
        d1_text = f"{ga}{wxa}与{gb}{wxb}构成天干五合，天生有较强吸引力与亲近感。"
        highlights.append({"type": "good", "title": f"日干{ga}{gb}相合", "text": d1_text})
    elif SHENG[wxa] == wxb:
        s1 = 21 if yya != yyb else 19
        d1_tag = f"{wxa}生{wxb}（{name_a}生助{name_b}）"
        d1_text = f"{name_a}（{ga}{wxa}）生助{name_b}（{gb}{wxb}），{name_a}在关系里更容易付出、照顾对方。"
        highlights.append({"type": "good", "title": "日主相生", "text": d1_text})
    elif SHENG[wxb] == wxa:
        s1 = 21 if yya != yyb else 19
        d1_tag = f"{wxb}生{wxa}（{name_b}生助{name_a}）"
        d1_text = f"{name_b}（{gb}{wxb}）生助{name_a}（{ga}{wxa}），{name_b}更容易体谅并托举对方。"
        highlights.append({"type": "good", "title": "日主相生", "text": d1_text})
    elif wxa == wxb:
        s1 = 18 if yya != yyb else 16
        d1_tag = f"同属{wxa}行（{'阴阳互补' if yya != yyb else '同频共振'}）"
        d1_text = f"两人同属{wxa}命，三观和底层逻辑相近，容易聊到一块；意见不同时也容易各执一词。"
        highlights.append({"type": "neutral", "title": "日主同频", "text": d1_text})
    else:
        s1 = 14 if yya != yyb else 12
        d1_tag = f"{wxa}与{wxb}相克"
        d1_text = f"{ga}{wxa}与{gb}{wxb}五行相克，相处中容易出现「一方想管、一方嫌烦」的张力，但也常能互相约束。"
        highlights.append({"type": "warn", "title": "日主带克，宜多包容", "text": d1_text})
    dimensions.append({"name": "日主契合", "score": s1, "max": 25, "tag": d1_tag, "detail": d1_text})

    # 2. 夫妻宫（日支）互动（满分 25）
    dza = chart_a["pillars"]["day"]["zhi"]
    dzb = chart_b["pillars"]["day"]["zhi"]
    rel_d, rel_d_text = _branch_rel(dza, dzb)
    rel_score_map = {
        "六合": 24, "半三合": 22, "同支": 19, "平和": 17,
        "相破": 13, "相害": 12, "相刑": 11, "相冲": 10,
    }
    s2 = rel_score_map.get(rel_d, 16)
    if rel_d in ("六合", "半三合"):
        highlights.append({"type": "good", "title": f"夫妻宫{rel_d}", "text": rel_d_text + "，日常相处较有默契。"})
    elif rel_d in ("相冲", "相刑", "相害"):
        highlights.append({"type": "warn", "title": f"夫妻宫{rel_d}", "text": rel_d_text + "，遇事避免当场硬碰硬。"})
    dimensions.append({"name": "夫妻宫互动", "score": s2, "max": 25, "tag": f"{dza}×{dzb} · {rel_d}", "detail": rel_d_text})

    # 3. 喜用神互补（满分 25）
    yw_a = yongshen_wx(chart_a, claims_a)
    yw_b = yongshen_wx(chart_b, claims_b)
    use_a, use_b = set(yw_a["use"]), set(yw_b["use"])
    pct_a = (chart_a.get("facts") or {}).get("wuxing_pct") or {}
    pct_b = (chart_b.get("facts") or {}).get("wuxing_pct") or {}

    top_a = {w for w, v in pct_a.items() if v >= 22} or {chart_a["facts"]["wuxing_strongest"]}
    top_b = {w for w, v in pct_b.items() if v >= 22} or {chart_b["facts"]["wuxing_strongest"]}
    b_helps_a = sorted(top_b & use_a)
    a_helps_b = sorted(top_a & use_b)

    s3 = 12
    if b_helps_a and a_helps_b:
        s3 = 24
        d3_tag = "双向旺运互补"
        d3_text = f"{name_b}的旺气（{'、'.join(b_helps_a)}）正好是{name_a}所喜，{name_a}的旺气（{'、'.join(a_helps_b)}）也正好补益{name_b}，属于难得的双向滋养。"
        highlights.append({"type": "good", "title": "喜用神双向互补", "text": d3_text})
    elif b_helps_a or a_helps_b:
        s3 = 19
        who = f"{name_b}旺{name_a}（补{'、'.join(b_helps_a)}）" if b_helps_a else f"{name_a}旺{name_b}（补{'、'.join(a_helps_b)}）"
        d3_tag = "单向旺运助力"
        d3_text = f"{who}，一方在关键选择或节奏上能给另一方带来明显助益。"
        highlights.append({"type": "good", "title": "喜用神单向助益", "text": d3_text})
    else:
        d3_tag = "各自独立型"
        d3_text = "双方的强项五行与对方喜用重叠不多，更像是各自独立、平行成长的搭档关系。"
    dimensions.append({"name": "喜用互补", "score": s3, "max": 25, "tag": d3_tag, "detail": d3_text})

    # 4. 五行缺失填补（满分 15）
    miss_a = set((chart_a.get("facts") or {}).get("wuxing_missing") or []) | {w for w, v in pct_a.items() if v < 8}
    miss_b = set((chart_b.get("facts") or {}).get("wuxing_missing") or []) | {w for w, v in pct_b.items() if v < 8}
    fill_a = sorted(miss_a & top_b)
    fill_b = sorted(miss_b & top_a)
    if fill_a and fill_b:
        s4 = 14
        d4_tag = "五行双向补缺"
        d4_text = f"彼此刚好补足了对方偏弱的气场（{name_a}得{'、'.join(fill_a)}，{name_b}得{'、'.join(fill_b)}），性格上很能取长补短。"
    elif fill_a or fill_b:
        s4 = 11
        got = f"{name_a}得{'、'.join(fill_a)}" if fill_a else f"{name_b}得{'、'.join(fill_b)}"
        d4_tag = "部分五行互补"
        d4_text = f"五行结构有一定互补（{got}），看问题的角度能彼此补充。"
    else:
        s4 = 9
        d4_tag = "气场结构相近"
        d4_text = "两人的五行强弱分布较接近，习惯相似，遇事思路一致。"
    dimensions.append({"name": "五行补缺", "score": s4, "max": 15, "tag": d4_tag, "detail": d4_text})

    # 5. 年柱根基呼应（满分 10）
    yza = chart_a["pillars"]["year"]["zhi"]
    yzb = chart_b["pillars"]["year"]["zhi"]
    rel_y, rel_y_text = _branch_rel(yza, yzb)
    y_map = {"六合": 10, "半三合": 9, "同支": 8, "平和": 7, "相破": 6, "相害": 5, "相刑": 5, "相冲": 4}
    s5 = y_map.get(rel_y, 7)
    dimensions.append({"name": "年柱根基", "score": s5, "max": 10, "tag": f"{yza}×{yzb} · {rel_y}", "detail": rel_y_text})

    total = max(52, min(98, s1 + s2 + s3 + s4 + s5))
    if total >= 88:
        grade = "珠联璧合"
    elif total >= 78:
        grade = "相得益彰"
    elif total >= 68:
        grade = "互补相成"
    else:
        grade = "磨合生情"

    advice = []
    if rel_d in ("相冲", "相刑", "相害"):
        advice.append("夫妻宫有冲/刑/害，吵架时千万别翻旧账，先各自冷静半小时再沟通，矛盾会减半。")
    if b_helps_a or a_helps_b:
        advice.append("两人有明显的五行喜用互补，重大决策时多听对方一句，往往能避开盲区。")
    if wxa == wxb:
        advice.append("日主五行相同，遇事容易「谁也不服谁」，提前约定好分工边界（大事谁拍板、小事谁负责）会顺很多。")
    if not advice:
        advice.append("整体气场平稳，重在细水长流的日常经营，多留一点共同的轻松时光。")
    advice.append("合盘看的是「相处模式与互补点」，并非好坏判决——懂彼此的节奏，比分数本身更重要。")

    summary = (
        f"{name_a}（{ga}{wxa}）与{name_b}（{gb}{wxb}）合盘综合契合度 {total} 分（{grade}）。"
        f"{d1_text}{d3_text}"
    )

    return {
        "score": total,
        "grade": grade,
        "summary": summary,
        "name_a": name_a,
        "name_b": name_b,
        "dm_a": {"gan": ga, "wx": wxa, "gz": ga + dza, "use": yw_a["use"]},
        "dm_b": {"gan": gb, "wx": wxb, "gz": gb + dzb, "use": yw_b["use"]},
        "dimensions": dimensions,
        "highlights": highlights,
        "advice": advice,
    }
