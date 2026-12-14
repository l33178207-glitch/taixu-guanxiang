"""五行结构分析：占比、偏枯、缺失、寒燥。

权重约定：天干每字 1.0；地支按藏干 本气 0.6 / 中气 0.3 / 余气 0.1。
理由：天干显、地支藏，同一柱内本气最有力。
"""
from __future__ import annotations

WX = "木火土金水"
GAN_WX = dict(zip("甲乙丙丁戊己庚辛壬癸", "木木火火土土金金水水"))
ZHI_WX = dict(zip("子丑寅卯辰巳午未申酉戌亥", "水土木木土火火土金金土水"))
HIDDEN = {
    "子": "癸", "丑": "己癸辛", "寅": "甲丙戊", "卯": "乙",
    "辰": "戊乙癸", "巳": "丙庚戊", "午": "丁己", "未": "己丁乙",
    "申": "庚壬戊", "酉": "辛", "戌": "戊辛丁", "亥": "壬甲",
}
CANG_WEIGHT = [0.6, 0.3, 0.1]

SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def analyze(chart: dict) -> dict:
    p = chart["pillars"]
    counts = {w: 0.0 for w in WX}

    for k in ("year", "month", "day", "hour"):
        counts[GAN_WX[p[k]["gan"]]] += 1.0
        for i, g in enumerate(p[k]["canggan"]):
            w = CANG_WEIGHT[i] if i < len(CANG_WEIGHT) else 0.1
            counts[GAN_WX.get(g, ZHI_WX[p[k]["zhi"]])] += w

    total = sum(counts.values()) or 1.0
    pct = {w: round(counts[w] / total * 100, 1) for w in WX}
    missing = [w for w in WX if counts[w] == 0]
    order = sorted(WX, key=lambda w: -counts[w])
    strongest, weakest = order[0], order[-1]

    notes: list[str] = []
    # 偏枯：最旺者超过 40%
    if pct[strongest] >= 40:
        notes.append(f"{strongest}气偏旺（约 {pct[strongest]:.0f}%），"
                     f"这一路的力量占了大头，性格和处境都会被它带着走")
    # 极弱（有但几乎为零）
    very_weak = [w for w in WX if 0 < pct[w] < 6]
    if very_weak:
        notes.append(f"{'、'.join(very_weak)}气极弱（不足 6%），这一路几乎使不上力，"
                     f"遇到需要它的场合会明显吃力")
    # 缺失
    if missing:
        notes.append(f"五行缺{'、'.join(missing)}——"
                     f"不是坏事，是这类力量在你身上本来就淡，需要靠后天补")
    # 寒燥
    if pct["火"] >= 35 and pct["水"] <= 10:
        notes.append("火多水少，格局偏燥：性子急、容易上火，宜多静、多接触水")
    if pct["水"] >= 35 and pct["火"] <= 10:
        notes.append("水多火少，格局偏寒：容易情绪低沉、怕冷，宜多晒、多接近热闹")
    # 木土金失衡（举例性判断）
    if pct["木"] >= 30 and pct["金"] <= 10:
        notes.append("木旺金弱：想法多、主意大，但缺少约束和收束，容易铺得太开")
    if pct["土"] >= 30 and pct["木"] <= 10:
        notes.append("土重木弱：稳、能扛，但容易固执、不爱变通")
    if not notes:
        notes.append("五行分布较均衡，没有明显偏枯，属于比较少见的好底子")

    return {
        "counts": {w: round(counts[w], 2) for w in WX},
        "pct": pct,
        "missing": missing,
        "strongest": strongest,
        "weakest": weakest,
        "notes": notes,
    }


def bar(pct: dict, width: int = 20) -> dict:
    """把百分比转成文本条形，便于在报告里直观展示。"""
    out = {}
    for w, v in pct.items():
        n = int(round(v / 100 * width))
        out[w] = "█" * n + "░" * (width - n)
    return out
