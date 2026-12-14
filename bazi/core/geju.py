"""格局判定（P2）：月上取格法 + 常见特殊格局。

参考《子平真诠》月令取格通论：
  纯正格：月干十神 X，且月支藏干的本气或中气亦为 X
  杂气格：月干 X，月支无，但日支藏干有 X
  不入格：仅月干有 X
  特殊：食神制杀（日主弱 + 七杀得地 + 食伤透）、伤官配印
"""
from __future__ import annotations


def _zheng_ge(month: dict, day: dict) -> dict:
    gan_ss = month["shishen"]
    cg_ss = month["canggan_shishen"]
    benqi = cg_ss[0] if len(cg_ss) > 0 else None
    zhongqi = cg_ss[1] if len(cg_ss) > 1 else None
    yuqi = cg_ss[2] if len(cg_ss) > 2 else None

    detail = {"gan_shishen": gan_ss, "benqi": benqi, "zhongqi": zhongqi, "yuqi": yuqi}

    if gan_ss == "日主":
        return {"ge": "日主当令", "purity": "特殊", "detail": detail}

    if gan_ss in (benqi, zhongqi):
        return {"ge": f"{gan_ss}格", "purity": "纯正", "detail": detail}

    if gan_ss == yuqi:
        return {"ge": f"{gan_ss}格", "purity": "余气", "detail": detail}

    # 月支无，查日支藏干
    day_cg = day["canggan_shishen"]
    if gan_ss in day_cg:
        return {"ge": f"{gan_ss}杂气格", "purity": "杂气", "detail": detail}

    return {"ge": "不入格", "purity": "不入", "detail": detail}


def _special(chart: dict) -> list[dict]:
    out = []
    dm = chart["day_master"]
    p = chart["pillars"]
    counts = chart.get("shishen_count", {})
    gan_counts = chart.get("shishen_gan_count", {})
    exposed_ss = [p[k]["shishen"] for k in ("year", "month", "hour")]

    # 食神制杀：日主弱，官杀重而食伤透干
    if dm["strength"] == "弱" and counts.get("官杀", 0) >= 2 and gan_counts.get("食伤", 0) >= 1:
        out.append({
            "name": "食神制杀",
            "reason": "日主偏弱、官杀有势而食伤透干，以才华与巧劲化压力为成就",
            "level": "B",
            "source": "《子平真诠》论偏官（食神制杀）",
        })
    # 伤官配印：伤官透（或坐支本气）且印透
    if "伤官" in exposed_ss and gan_counts.get("印", 0) >= 1:
        out.append({
            "name": "伤官配印",
            "reason": "伤官与印星同透天干，才气与分寸并存，以学识沉淀锋芒",
            "level": "B",
            "source": "《子平真诠》论伤官（伤官配印）",
        })
    # 杀印相生：七杀与印同透
    if "七杀" in exposed_ss and gan_counts.get("印", 0) >= 1:
        out.append({
            "name": "杀印相生",
            "reason": "七杀压力有印星转化，遇难事反能沉淀出资历与权柄",
            "level": "B",
            "source": "组合格局参考",
        })
    # 食神生财：食神透且财透
    if "食神" in exposed_ss and gan_counts.get("财", 0) >= 1:
        out.append({
            "name": "食神生财",
            "reason": "食神与财星同透，善于把专业手艺、创意或口碑转化为实际收益",
            "level": "B",
            "source": "组合格局参考",
        })
    return out


def evaluate(chart: dict) -> dict:
    month = chart["pillars"]["month"]
    day = chart["pillars"]["day"]
    z = _zheng_ge(month, day)
    z["specials"] = _special(chart)
    z["note"] = "本门以月令藏干取格；不入格不等于命差（正卷 7.1）"
    return z


def attach(chart: dict) -> dict:
    chart["geju"] = evaluate(chart)
    return chart
