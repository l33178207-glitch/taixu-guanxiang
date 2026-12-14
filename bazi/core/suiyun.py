"""岁运扫描：流年与原局的关系、婚期提示、动荡年份。"""
from __future__ import annotations

from .relations import classify_pair

BRANCH_LABEL = {"冲": "冲", "合": "合", "刑": "刑", "害": "害", "破": "破"}

# 流年十神 → 一句人话（保证每年都有解释）
SS_YEAR = {
    "比肩": "同辈、朋友的事多，适合合作，别在利益上较真",
    "劫财": "花钱的地方多，也容易被借钱，分账说清楚",
    "食神": "相对舒坦的一年，适合放松、做喜欢的事、把作品拿出来",
    "伤官": "表达欲强、想折腾，注意说话别太冲，容易得罪人",
    "偏财": "有机会来外财、接外单，但也容易花出去，见好就收",
    "正财": "收入稳，适合踏实做事、把账理清",
    "七杀": "事多压力大，容易硬碰硬，出行和运动注意安全",
    "正官": "规矩事多，适合按流程走、把该办的手续办掉",
    "偏印": "想法多、容易钻牛角尖，适合学东西，别自己吓自己",
    "正印": "有长辈或贵人帮衬，适合读书、考证、休整",
}
PILLAR_CN = {"year": "年", "month": "月", "day": "日", "hour": "时"}


def scan(chart: dict, limit: int = 5) -> list[dict]:
    out = []
    for ln in chart.get("liunian", [])[:limit]:
        gz = ln["ganzhi"]
        z = gz[1]
        events = []
        for name, p in chart["pillars"].items():
            t = classify_pair(z, p["zhi"])
            if t:
                events.append({"pillar": name, "pillar_cn": PILLAR_CN[name], "type": t,
                               "with": p["zhi"]})
        base_note = SS_YEAR.get(ln.get("shishen") or "", "平稳的一年，按部就班即可")
        # 日支被冲 → 变动；日支被合 → 婚缘
        notes = []
        for e in events:
            if e["pillar"] == "day" and e["type"] == "冲":
                notes.append("日支被冲，主变动、奔波，或感情起波澜")
            if e["pillar"] == "day" and e["type"] == "合":
                notes.append("流年合入夫妻宫，主婚缘或亲密关系变化")
            if e["pillar"] == "year" and e["type"] == "冲":
                notes.append("流年冲年柱，主离乡、长辈之事")
            if e["pillar"] == "day" and e["type"] == "害":
                notes.append("流年害夫妻宫，感情或健康见小波折")
            if e["pillar"] == "hour" and e["type"] == "冲":
                notes.append("流年冲时柱，主子女、居所或晚年安排有变动")
            if e["pillar"] == "month" and e["type"] == "冲":
                notes.append("流年冲月柱，主事业环境变动")
        out.append({
            "year": ln["year"], "ganzhi": gz, "shishen": ln["shishen"],
            "base_note": base_note,
            "events": events, "notes": notes,
            "level": "C",
            "source": "《渊海子平》岁运引动通论（仅供参考）",
        })
    return out


STEM_CHONG_PAIRS = {("甲", "庚"), ("庚", "甲"), ("乙", "辛"), ("辛", "乙"),
                    ("丙", "壬"), ("壬", "丙"), ("丁", "癸"), ("癸", "丁")}


def scan_dayun_liunian(chart: dict, use_wx: set[str], avoid_wx: set[str]) -> list[dict]:
    """为每步大运展开对应 10 个流年的联动明细（原局引动 + 岁运互动 + 喜忌评分）。"""
    from lunar_python import Solar
    from .chart import shishen as calc_shishen, GAN_WX, ZHI_WX
    from .fortune import _score, _label

    day_gan = chart["day_master"]["gan"]
    birth_year = int((chart.get("time", {}).get("solar_date") or "2000")[:4])
    result: list[dict] = []

    for d in chart.get("dayun", []):
        d_gz = d.get("ganzhi") or ""
        if len(d_gz) < 2:
            continue
        sy = d.get("start_year")
        ey = d.get("end_year")
        if not sy or not ey:
            continue
        d_score = _score(d_gz, use_wx, avoid_wx)
        years_list: list[dict] = []
        for y in range(sy, ey + 1):
            gz = Solar.fromYmd(y, 6, 1).getLunar().getYearInGanZhi()
            ss = calc_shishen(day_gan, gz[0])
            sc = _score(gz, use_wx, avoid_wx)
            g, z = gz[0], gz[1]

            events = []
            notes = []
            for pname, p in chart["pillars"].items():
                t = classify_pair(z, p["zhi"])
                tkdc = (g, p["gan"]) in STEM_CHONG_PAIRS and t == "冲"
                fuyin = (gz == p["gan"] + p["zhi"])
                if tkdc:
                    events.append({"pillar": pname, "pillar_cn": PILLAR_CN[pname], "type": "天克地冲", "with": p["gan"] + p["zhi"]})
                    notes.append(f"与{PILLAR_CN[pname]}柱天克地冲，该宫位对应事务变动较明显，宜稳中求进")
                elif fuyin:
                    events.append({"pillar": pname, "pillar_cn": PILLAR_CN[pname], "type": "伏吟", "with": p["gan"] + p["zhi"]})
                    notes.append(f"与{PILLAR_CN[pname]}柱伏吟（干支相同），容易出现重复经历或内心反复权衡")
                elif t:
                    events.append({"pillar": pname, "pillar_cn": PILLAR_CN[pname], "type": t, "with": p["zhi"]})
                    if pname == "day" and t == "冲":
                        notes.append("流年冲夫妻宫，主生活变动、出行或感情起波澜")
                    elif pname == "day" and t == "合":
                        notes.append("流年合入夫妻宫，主婚缘契机或亲密关系升温")
                    elif pname == "month" and t == "冲":
                        notes.append("流年冲月柱，主工作环境、团队或事业赛道变化")
                    elif pname == "year" and t == "冲":
                        notes.append("流年冲年柱，主离乡远行或长辈事务需多留意")
                    elif pname == "hour" and t == "冲":
                        notes.append("流年冲时柱，主居所、子女或晚辈安排有变动")
                    elif pname == "day" and t == "害":
                        notes.append("流年害夫妻宫，感情或沟通上宜多包容，忌冷战")

            # 岁运互动（流年 vs 当前大运）
            dy_rel = []
            if gz == d_gz:
                dy_rel.append("岁运并临")
                notes.append("流年与大运干支相同（岁运并临），能量集中放大，吉凶更明显，大事慎行")
            else:
                dt = classify_pair(z, d_gz[1])
                if (g, d_gz[0]) in STEM_CHONG_PAIRS and dt == "冲":
                    dy_rel.append("岁运天克地冲")
                    notes.append("流年与大运天克地冲，节奏切换快，宜留足缓冲余地")
                elif dt in ("冲", "合"):
                    dy_rel.append(f"岁运相{dt}")

            years_list.append({
                "year": y,
                "age": y - birth_year + 1,
                "ganzhi": gz,
                "gan_wx": GAN_WX.get(g, ""),
                "zhi_wx": ZHI_WX.get(z, ""),
                "shishen": ss,
                "score": sc,
                "label": _label(sc),
                "base_note": SS_YEAR.get(ss, "平稳的一年，按部就班即可"),
                "events": events,
                "dayun_events": dy_rel,
                "notes": notes,
            })

        result.append({
            "index": d.get("index"),
            "ganzhi": d_gz,
            "gan_wx": GAN_WX.get(d_gz[0], ""),
            "zhi_wx": ZHI_WX.get(d_gz[1], ""),
            "shishen": d.get("shishen"),
            "start_age": d.get("start_age_exact") or d.get("start_age"),
            "end_age": d.get("end_age"),
            "start_year": sy,
            "end_year": ey,
            "score": d_score,
            "label": _label(d_score),
            "years": years_list,
        })
    return result
