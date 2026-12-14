"""神煞查表。

收录《渊海子平》《三命通会》常见传统神煞，按参考权重标注 level：
  A = 核心基础  B = 常用辅助  C = 传统民俗参考
"""
from __future__ import annotations

ZHI = "子丑寅卯辰巳午未申酉戌亥"

# ---------- 查法表 ----------

# 天乙贵人（日干 → 支）
TIANYI = {
    "甲": "丑未", "戊": "丑未", "庚": "丑未",
    "乙": "子申", "己": "子申",
    "丙": "亥酉", "丁": "亥酉",
    "壬": "卯巳", "癸": "卯巳",
    "辛": "午寅",
}
# 太极贵人（日干 → 支）
TAIJI = {
    "甲": "子午", "乙": "子午",
    "丙": "卯酉", "丁": "卯酉",
    "戊": "辰戌丑未", "己": "辰戌丑未",
    "庚": "寅亥", "辛": "寅亥",
    "壬": "巳申", "癸": "巳申",
}
# 文昌（日干 → 支）
WENCHANG = {"甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申",
            "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
# 禄神（日干 → 支）
LUSHEN = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳",
          "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
# 羊刃（日干 → 支；阳干帝旺、阴干临官之说，此处取常用表）
YANGREN = {"甲": "卯", "乙": "寅", "丙": "午", "丁": "巳", "戊": "午",
           "己": "巳", "庚": "酉", "辛": "申", "壬": "子", "癸": "亥"}
# 金舆（日干 → 支）
JINYU = {"甲": "辰", "乙": "巳", "丙": "未", "丁": "申", "戊": "未",
         "己": "申", "庚": "戌", "辛": "亥", "壬": "丑", "癸": "寅"}

# 三合局类（以年支或日支查）
GROUP3 = {
    "申": "水", "子": "水", "辰": "水",
    "寅": "火", "午": "火", "戌": "火",
    "巳": "金", "酉": "金", "丑": "金",
    "亥": "木", "卯": "木", "未": "木",
}
TAOHUA = {"水": "酉", "火": "卯", "金": "午", "木": "子"}
YIMA = {"水": "寅", "火": "申", "金": "亥", "木": "巳"}
HUAGAI = {"水": "辰", "火": "戌", "金": "丑", "木": "未"}
JIANGXING = {"水": "子", "火": "午", "金": "酉", "木": "卯"}

# 红鸾（年支 → 支）
HONGLUAN = dict(zip(ZHI, "卯寅丑子亥戌酉申未午巳辰"))
TIANXI = dict(zip(ZHI, "酉申未午巳辰卯寅丑子亥戌"))

# 孤辰寡宿（年支三会组）
GUCHEN = {"水": ("寅", "戌"), "木": ("巳", "丑"), "火": ("申", "辰"), "金": ("亥", "未")}

# 魁罡（日柱）
KUIGANG = ["庚辰", "庚戌", "壬辰", "戊戌"]


def find(chart: dict) -> list[dict]:
    p = chart["pillars"]
    day_gan = p["day"]["gan"]
    day_zhi = p["day"]["zhi"]
    year_zhi = p["year"]["zhi"]
    all_zhi = [p[k]["zhi"] for k in ("year", "month", "day", "hour")]
    out: list[dict] = []

    def add(name, hit_zhi, level, note=""):
        out.append({"name": name, "zhi": hit_zhi, "level": level, "note": note})

    # 日干查
    for name, table, lvl in [("天乙贵人", TIANYI, "C"), ("太极贵人", TAIJI, "C"),
                             ("文昌", WENCHANG, "C"), ("禄神", LUSHEN, "C"),
                             ("羊刃", YANGREN, "B"), ("金舆", JINYU, "C")]:
        targets = table.get(day_gan, "")
        for z in all_zhi:
            if z in targets:
                add(name, z, lvl)

    # 三合局类：年支与日支各查一次
    for base, label in [(year_zhi, "年支"), (day_zhi, "日支")]:
        g = GROUP3.get(base)
        if not g:
            continue
        for name, table, lvl in [("桃花", TAOHUA, "B"), ("驿马", YIMA, "B"),
                                 ("华盖", HUAGAI, "B"), ("将星", JIANGXING, "C")]:
            t = table[g]
            for z in all_zhi:
                if z == t:
                    add(f"{name}", z, lvl, f"以{label}查")

    # 年支查
    hl, tx = HONGLUAN.get(year_zhi), TIANXI.get(year_zhi)
    for z in all_zhi:
        if z == hl:
            add("红鸾", z, "C")
        if z == tx:
            add("天喜", z, "C")

    g = GROUP3.get(year_zhi)
    if g:
        gu, gua = GUCHEN[g]
        for z in all_zhi:
            if z == gu:
                add("孤辰", z, "C")
            if z == gua:
                add("寡宿", z, "C")

    # 日柱查
    if p["day"]["gan"] + day_zhi in KUIGANG:
        add("魁罡", day_zhi, "B", "日柱魁罡")

    # 旬空（以日柱查，四支落空亡者标出）
    xk = p["day"]["xunkong"] or ""
    for name in ("year", "month", "day", "hour"):
        z = p[name]["zhi"]
        if z and z in xk:
            add("空亡", z, "A", f"{name}支落空")

    # 去重（同名同支只留一条，保留最高等级）
    order = {"A": 3, "B": 2, "C": 1}
    seen: dict[tuple, dict] = {}
    for item in out:
        k = (item["name"], item["zhi"])
        if k not in seen or order[item["level"]] > order[seen[k]["level"]]:
            seen[k] = item
    return sorted(seen.values(), key=lambda x: (-order[x["level"]], x["name"]))


def attach(chart: dict) -> dict:
    chart["shensha"] = find(chart)
    return chart
