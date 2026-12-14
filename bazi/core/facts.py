"""把规则常用的事实预先算好，挂到 chart["facts"]，让 YAML 规则保持简洁。"""
from __future__ import annotations

SS_NAMES = ["比肩", "劫财", "食神", "伤官", "偏财", "正财", "七杀", "正官", "偏印", "正印"]
FOUR_ZHENG = {"子", "午", "卯", "酉"}


def enrich(chart: dict) -> dict:
    p = chart["pillars"]
    f: dict = {}

    for k in ("year", "month", "day", "hour"):
        f[f"{k}_gz"] = p[k]["gan"] + p[k]["zhi"]

    # 精确十神计数（含藏干）
    exact = {n: 0 for n in SS_NAMES}
    for k in ("year", "month", "day", "hour"):
        if p[k]["shishen"] in exact:
            exact[p[k]["shishen"]] += 1
        for ss in p[k]["canggan_shishen"]:
            if ss in exact:
                exact[ss] += 1
    f["shishen_exact"] = exact

    branches = [p[k]["zhi"] for k in ("year", "month", "day", "hour")]
    f["branches"] = branches
    f["four_zheng_count"] = sum(1 for z in branches if z in FOUR_ZHENG)
    f["four_mu_count"] = sum(1 for z in branches if z in {"辰", "戌", "丑", "未"})
    f["four_ma_count"] = sum(1 for z in branches if z in {"寅", "申", "巳", "亥"})

    # 关系按柱统计
    relpillar: dict[str, dict[str, int]] = {}
    for hit in (chart.get("relations") or {}).get("branch", {}).get("hits", []):
        t = hit["type"]
        relpillar.setdefault(t, {})
        for name in hit["pillars"]:
            relpillar[t][name] = relpillar[t].get(name, 0) + 1
    f["relpillar"] = relpillar

    # 常用布尔
    f["year_chong"] = relpillar.get("冲", {}).get("year", 0) > 0
    f["year_xing"] = (relpillar.get("三刑", {}).get("year", 0)
                      + relpillar.get("自刑", {}).get("year", 0)
                      + relpillar.get("子卯刑", {}).get("year", 0)) > 0
    f["day_he"] = relpillar.get("六合", {}).get("day", 0) > 0
    f["hour_kongwang"] = any(
        s["name"] == "空亡" and s.get("note", "").startswith("hour")
        for s in chart.get("shensha", [])
    )
    f["has_kuigang"] = any(s["name"] == "魁罡" for s in chart.get("shensha", []))
    f["has_yangren"] = any(s["name"] == "羊刃" for s in chart.get("shensha", []))
    f["day_zhi_shishen"] = p["day"]["canggan_shishen"]
    f["day_is_cai"] = any(ss in ("正财", "偏财") for ss in p["day"]["canggan_shishen"])
    f["month_zhi"] = p["month"]["zhi"]
    f["year_shishen"] = p["year"]["shishen"]
    f["hour_shishen"] = p["hour"]["shishen"]
    f["hour_zhi_shishen"] = p["hour"]["canggan_shishen"]
    f["month_gan_shishen"] = p["month"]["shishen"]
    f["year_gan_shishen"] = p["year"]["shishen"]
    f["gender"] = chart.get("input", {}).get("gender")

    # 纳音五行（取名字末字）
    def ny_wx(key):
        n = p[key].get("nayin") or ""
        for w in ("金", "木", "水", "火", "土"):
            if n.endswith(w):
                return w
        return None
    KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
    ny_y, ny_d = ny_wx("year"), ny_wx("day")
    f["nayin_year_wx"] = ny_y
    f["nayin_day_wx"] = ny_d
    f["nayin_year_ke_by_day"] = bool(ny_y and ny_d and KE.get(ny_d) == ny_y)
    f["has_qisha"] = f["shishen_exact"].get("七杀", 0) > 0
    f["has_zhengguan"] = f["shishen_exact"].get("正官", 0) > 0
    f["has_stem_he"] = any(
        h.get("type", "五合") == "五合"
        for h in (chart.get("relations") or {}).get("stem", {}).get("hits", [])
    )

    from .wuxing import analyze as wx_analyze
    wx = wx_analyze(chart)
    f["wuxing"] = wx
    f["wuxing_missing"] = wx["missing"]
    f["wuxing_strongest"] = wx["strongest"]
    f["wuxing_weakest"] = wx["weakest"]
    f["wuxing_pct"] = wx["pct"]

    chart["facts"] = f
    return chart
