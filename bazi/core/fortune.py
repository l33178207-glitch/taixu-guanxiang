"""综合研判：走势（大运喜忌）、利弊归类、针对性建议。

原则：一切由盘面算出，不写通用套话。
"""
from __future__ import annotations

WX = dict(zip("甲乙丙丁戊己庚辛壬癸", "木木火火土土金金水水"))
ZHI_WX = dict(zip("子丑寅卯辰巳午未申酉戌亥", "水土木木土火火土金金土水"))
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
BEI_SHENG = {v: k for k, v in SHENG.items()}
BEI_KE = {v: k for k, v in KE.items()}

GROUP_FN = {
    "印": lambda me: BEI_SHENG[me],
    "比劫": lambda me: me,
    "食伤": lambda me: SHENG[me],
    "财": lambda me: KE[me],
    "官杀": lambda me: BEI_KE[me],
}

ADVICE = {
    "印": "多依靠学习、资质、长辈与平台。考证、进修、跟对人是性价比最高的路；"
          "别硬拼体力，也别在没有靠山时贸然单干。",
    "比劫": "多借助同伴与合伙。一个人扛容易累且不成事，找互补的人一起做；"
            "但要先小人后君子，把分工和钱分清楚。",
    "食伤": "靠表达与手艺吃饭。写作、讲课、设计、内容、技术输出都是你的路；"
            "别憋着，憋久了容易内耗。",
    "财": "务实经营、把资源变成钱。适合做生意、跑市场、管钱；"
          "但别为钱透支健康和关系。",
    "官杀": "适合在有规矩的环境里往上走：体制、大公司、带团队。"
            "守规矩、扛得住压力，位置自然来；别碰灰色地带。",
}

DAY_MASTER_IMAGE = {
    "甲": {"title": "甲木 · 参天栋梁", "desc": "阳木如大树，自带向上生长的骨气与担当，重原则、护短，宁折不弯。"},
    "乙": {"title": "乙木 · 柔韧藤萝", "desc": "阴木如花草兰藤，身段柔软而生命力极强，善借势、懂变通，外柔内刚。"},
    "丙": {"title": "丙火 · 烈日骄阳", "desc": "阳火如太阳，热情敞亮、感染力强，爱憎分明，来得快去得也快。"},
    "丁": {"title": "丁火 · 炉中明灯", "desc": "阴火如烛火灯盏，细腻敏锐、洞察人心，温和却有持久的专注与穿透力。"},
    "戊": {"title": "戊土 · 巍峨高山", "desc": "阳土如城墙山岳，沉稳厚重、言出必行，能扛大事，只是有时偏固执。"},
    "己": {"title": "己土 · 沃野田园", "desc": "阴土如田园沃土，包容务实、心思缜密，擅长把零散资源耕耘出结果。"},
    "庚": {"title": "庚金 · 淬火刀剑", "desc": "阳金如剑戟斧钺，果断刚毅、重义气、讲效率，越经打磨越显锋芒。"},
    "辛": {"title": "辛金 · 温润珠玉", "desc": "阴金如美玉首饰，审美挑剔、自尊心强，爱惜羽毛，在细节里见真章。"},
    "壬": {"title": "壬水 · 奔流江海", "desc": "阳水如江河大海，格局大、脑子活、适应力强，不喜被条条框框困住。"},
    "癸": {"title": "癸水 · 润物雨露", "desc": "阴水如春雨清泉，敏感聪慧、共情力强，善于以柔克刚、润物细无声。"},
}

WX_GUIDE = {
    "木": {"color": "青绿、墨绿、浅碧", "direction": "东方、东南", "careers": "教育、文化、出版、设计、园艺、健康养生、成长型创意行业", "habit": "多亲近草木公园，养绿植，早起舒展筋骨"},
    "火": {"color": "朱红、暖橙、琥珀紫", "direction": "南方", "careers": "传媒、影视、餐饮、能源、AI/互联网表达、演艺、品牌营销", "habit": "多晒清晨太阳，保持运动出汗，主动结交热忱乐观的朋友"},
    "土": {"color": "赭黄、米杏、暖棕", "direction": "本地、中原、西南/东北", "careers": "建筑地产、农业、金融风控、管理咨询、供应链、实体资产运营", "habit": "规律作息、重视脾胃饮食，把目标落成可复利的长期清单"},
    "金": {"color": "素白、鎏金、银灰", "direction": "西方、西北", "careers": "金融、法律、精密制造、硬科技、工程架构、审计与决策管理", "habit": "定期断舍离，建立清晰边界与复盘纪律，少做情绪化决策"},
    "水": {"color": "靛青、深蓝、玄黑", "direction": "北方", "careers": "贸易物流、航运旅游、数据研究、咨询策划、跨界流动型业务", "habit": "保证充足睡眠与静心独处，多近水散步，遇急事先缓三拍"},
}


def yongshen_wx(chart: dict, claims: dict) -> dict:
    """由用神候选推出「宜」与「忌」的五行集合。"""
    me = chart["day_master"]["wx"]
    ys = [c for c in claims.get("claims", []) if c.get("category") == "用神"]
    groups: list[str] = []
    extra_wx: set[str] = set()
    for c in ys:
        params = c.get("params") or {}
        cands = params.get("candidates") or []
        if cands:
            groups += list(cands)
        elif params.get("yongshen") in GROUP_FN:
            groups.append(params["yongshen"])
        th = params.get("tiaohou")
        if isinstance(th, str) and th in ("木", "火", "土", "金", "水"):
            extra_wx.add(th)
    # 兜底：若用神组仍为空，按身强/身弱默认推导
    if not groups:
        groups = ["官杀", "财", "食伤"] if chart["day_master"].get("strength") == "强" else ["印", "比劫"]
    # 去重保序
    seen_g: list[str] = []
    for g in groups:
        if g not in seen_g:
            seen_g.append(g)
    use = {GROUP_FN[g](me) for g in seen_g if g in GROUP_FN} | extra_wx
    avoid = {e for e in "木火土金水" if e not in use}
    return {"use": sorted(use), "avoid": sorted(avoid), "groups": seen_g, "me": me}


def _score(gz: str, use: set[str], avoid: set[str]) -> int:
    """大运/流年吉凶粗评：干 +0.4，支 +0.6。"""
    g, z = gz[0], gz[1]
    s = 0.0
    for part, w in ((WX.get(g), 0.4), (ZHI_WX.get(z), 0.6)):
        if part in use:
            s += w
        elif part in avoid:
            s -= w
    return round(s, 2)


LEVEL_BAR = {"顺": "█████", "偏顺": "████", "平": "███", "偏滞": "██", "滞": "█"}


def _bar(s: float) -> str:
    return LEVEL_BAR[_label(s)]


def _label(s: float) -> str:
    if s >= 0.6:
        return "顺"
    if s >= 0.2:
        return "偏顺"
    if s > -0.2:
        return "平"
    if s > -0.6:
        return "偏滞"
    return "滞"


def dayun_table(chart: dict, use: set[str], avoid: set[str]) -> list[dict]:
    out = []
    for d in chart.get("dayun", []):
        gz = d.get("ganzhi") or ""
        if len(gz) < 2:
            continue
        s = _score(gz, use, avoid)
        out.append({
            "ganzhi": gz,
            "start_age": d.get("start_age_exact") or d.get("start_age"),
            "end_age": d.get("end_age"),
            "start_year": d.get("start_year"),
            "end_year": d.get("end_year"),
            "shishen": d.get("shishen"),
            "score": s,
            "label": _label(s),
            "bar": _bar(s),
        })
    return out


def synthesize(chart: dict, claims: dict, suiyun: list[dict] | None = None) -> dict:
    yw = yongshen_wx(chart, claims)
    use, avoid = set(yw["use"]), set(yw["avoid"])
    table = dayun_table(chart, use, avoid)

    # 只看 15–70 岁这段（人生主战场）
    main = [d for d in table if 15 <= (d["start_age"] or 0) <= 70]
    good = sorted([d for d in main if d["score"] >= 0.6], key=lambda x: -(x["score"]))
    bad = sorted([d for d in main if d["score"] <= -0.6], key=lambda x: x["score"])

    trend_parts = []
    if good:
        g = good[0]
        a = int(round(g["start_age"]))
        trend_parts.append(
            f"最顺的一段在 {a}–{a+10} 岁（{g['ganzhi']}，{g['shishen']}），"
            f"这十年适合往前推、做决定、承担更大责任"
        )
    if bad:
        b = bad[0]
        a = int(round(b["start_age"]))
        trend_parts.append(
            f"{a}–{a+10} 岁走 {b['ganzhi']}（{b['shishen']}），"
            f"是相对吃力的一段，宜守不宜攻，别在这十年押上全部筹码"
        )
    if not good:
        near = [d for d in main if d["score"] > 0]
        if near:
            n0 = near[0]
            a = int(round(n0["start_age"]))
            trend_parts.append(
                f"没有特别旺的十年，相对好些的是 {a}–{a+10} 岁（{n0['ganzhi']}），"
                f"那时候可以多使点劲"
            )
    if not trend_parts:
        if all(d["score"] <= 0 for d in main):
            trend_parts.append("这几十年大运大多不在你需要的方向上，属于「守成」型："
                               "与其赌一把，不如把身体、技能、人脉这些底子攒厚。")
        else:
            trend_parts.append("大运起伏不大，稳中求进即可。")

    # 利弊
    items = claims.get("claims", [])
    pros = [h for h in items if h.get("polarity", 0) > 0]
    cons = [h for h in items if h.get("polarity", 0) < 0]
    neutral = [h for h in items if h.get("polarity", 0) == 0 and h.get("category") != "用神"]

    # 近期年份（保留用户请求的全部年份，不再硬编码截断 5 年）
    recent = []
    if suiyun:
        for y in suiyun:
            s = _score(y["ganzhi"], use, avoid)
            recent.append({"year": y["year"], "ganzhi": y["ganzhi"],
                           "shishen": y.get("shishen"),
                           "label": _label(s), "score": s,
                           "base_note": y.get("base_note", ""),
                           "events": y.get("events", []),
                           "notes": y.get("notes", [])})
    upcoming_good = [r for r in recent if r["score"] >= 0.2]
    upcoming_bad = [r for r in recent if r["score"] <= -0.2]

    advice = [ADVICE[g] for g in yw["groups"] if g in ADVICE][:2]

    # 五维命盘能量雷达分（仅作结构化视觉参考）
    def _clamp(v: float) -> int:
        return int(max(52, min(95, round(v))))

    shishen_cnt = chart.get("shishen_count") or {}
    wx_pct = (chart.get("facts") or {}).get("wuxing_pct") or {}
    wx_spread = max(wx_pct.values(), default=20) - min(wx_pct.values(), default=20)
    has_guiren = any(s["name"] in ("天乙贵人", "太极贵人", "文昌", "禄神") for s in (chart.get("shensha") or []))
    cat_bonus = lambda cat: sum(6 if h.get("polarity", 0) > 0 else (-5 if h.get("polarity", 0) < 0 else 0)
                                for h in items if h.get("category") == cat)

    five_dims = [
        {"name": "事业格局", "score": _clamp(70 + (6 if (chart.get("geju") or {}).get("purity") == "纯正" else 0)
                                          + min(10, shishen_cnt.get("官杀", 0) * 3) + cat_bonus("事业"))},
        {"name": "财富承接", "score": _clamp(68 + min(12, shishen_cnt.get("财", 0) * 4)
                                          + (6 if chart["day_master"].get("strength") == "强" and shishen_cnt.get("财", 0) >= 2 else 0)
                                          + (4 if shishen_cnt.get("食伤", 0) >= 2 else 0))},
        {"name": "感情人缘", "score": _clamp(72 + cat_bonus("婚姻")
                                          + (5 if any(s["name"] in ("红鸾", "天喜", "桃花") for s in (chart.get("shensha") or [])) else 0))},
        {"name": "贵人助力", "score": _clamp(68 + (10 if has_guiren else 0)
                                          + min(10, shishen_cnt.get("印", 0) * 3) + cat_bonus("六亲"))},
        {"name": "五行平衡", "score": _clamp(92 - wx_spread * 0.65 - len((chart.get("facts") or {}).get("wuxing_missing") or []) * 5)},
    ]

    wx_guides = [{"wx": w, **WX_GUIDE[w]} for w in yw["use"] if w in WX_GUIDE]
    dm_img = DAY_MASTER_IMAGE.get(chart["day_master"]["gan"], {"title": chart["day_master"]["gan"] + chart["day_master"]["wx"], "desc": ""})

    return {
        "yongshen": yw,
        "dayun": table,
        "trend": trend_parts,
        "pros": [{"title": h.get("title") or h["name"], "plain": h.get("plain") or h["claim"]} for h in pros],
        "cons": [{"title": h.get("title") or h["name"], "plain": h.get("plain") or h["claim"]} for h in cons],
        "neutral": [{"title": h.get("title") or h["name"]} for h in neutral],
        "recent": recent,
        "upcoming_good_years": [r["year"] for r in upcoming_good],
        "upcoming_bad_years": [r["year"] for r in upcoming_bad],
        "advice": advice,
        "five_dims": five_dims,
        "wx_guides": wx_guides,
        "day_master_image": dm_img,
    }
