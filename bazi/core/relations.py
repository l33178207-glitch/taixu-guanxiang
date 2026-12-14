"""地支与天干的关系：六合、三合、三会、冲、刑、害、破，以及合化判定。

参考传统刑冲合害通例，优先级：合 > 冲 > 刑 > 害
调整变量：位置近则强、旺衰、禄刃优先。
"""
from __future__ import annotations

from itertools import combinations

ZHI = "子丑寅卯辰巳午未申酉戌亥"
GAN = "甲乙丙丁戊己庚辛壬癸"

LIUHE = [("子", "丑"), ("寅", "亥"), ("卯", "戌"), ("辰", "酉"), ("巳", "申"), ("午", "未")]
SANHE = {
    "水": ("申", "子", "辰"),
    "木": ("亥", "卯", "未"),
    "火": ("寅", "午", "戌"),
    "金": ("巳", "酉", "丑"),
}
SANHUI = {
    "木": ("寅", "卯", "辰"),
    "火": ("巳", "午", "未"),
    "金": ("申", "酉", "戌"),
    "水": ("亥", "子", "丑"),
}
CHONG = [("子", "午"), ("丑", "未"), ("寅", "申"), ("卯", "酉"), ("辰", "戌"), ("巳", "亥")]
HAI = [("子", "未"), ("丑", "午"), ("寅", "巳"), ("卯", "辰"), ("申", "亥"), ("酉", "戌")]
PO = [("子", "酉"), ("卯", "午"), ("辰", "丑"), ("未", "戌"), ("寅", "亥"), ("巳", "申")]
SANXING = {
    "无恩之刑": ("寅", "巳", "申"),
    "恃势之刑": ("丑", "戌", "未"),
}
ZIXING = ["辰", "午", "酉", "亥"]          # 自刑：同字三见
ZIMAO = ("子", "卯")                        # 无礼之刑

PRIORITY = {"三会": 100, "三合": 90, "六合": 80, "半三合": 70, "冲": 60, "三刑": 40, "自刑": 35,
            "子卯刑": 30, "害": 20, "破": 10}

# 半三合（生地+旺地 或 旺地+墓地）
HALF_SANHE = {
    ("申", "子"): "水", ("子", "辰"): "水",
    ("亥", "卯"): "木", ("卯", "未"): "木",
    ("寅", "午"): "火", ("午", "戌"): "火",
    ("巳", "酉"): "金", ("酉", "丑"): "金",
}

# 天干五合 & 天干相冲
WUHE = {"甲己": "土", "乙庚": "金", "丙辛": "水", "丁壬": "木", "戊癸": "火"}
STEM_CHONG = {("甲", "庚"), ("乙", "辛"), ("丙", "壬"), ("丁", "癸")}
# 五行生克（用于化神判定）
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
ZHI_WX = dict(zip(ZHI, "水土木木土火火土金金土水"))


def _pair_key(a: str, b: str) -> tuple[str, str]:
    return (a, b) if a <= b else (b, a)


def _normalize(pairs):
    return {_pair_key(a, b) for a, b in pairs}


_LIUHE_N = _normalize(LIUHE)
_CHONG_N = _normalize(CHONG)
_HAI_N = _normalize(HAI)
_PO_N = _normalize(PO)


def find_branch_relations(pillars: dict) -> dict:
    """扫描四柱地支关系。返回按优先级排序的命中列表。"""
    zhis = [(name, p["zhi"]) for name, p in pillars.items()]   # [(year,午),...]
    hits: list[dict] = []

    def add(kind: str, branches: list[str], which: list[str], extra: dict | None = None):
        hits.append({
            "type": kind,
            "branches": branches,
            "pillars": which,
            "priority": PRIORITY.get(kind, 0),
            **(extra or {}),
        })

    # 三会 / 三合 / 三刑
    present = [z for _, z in zhis]
    sanhe_elems: set[str] = set()
    for elem, trio in SANHUI.items():
        if all(z in present for z in trio):
            add("三会", list(trio), [n for n, z in zhis if z in trio], {"element": elem})
    for elem, trio in SANHE.items():
        if all(z in present for z in trio):
            sanhe_elems.add(elem)
            add("三合", list(trio), [n for n, z in zhis if z in trio], {"element": elem})
    for name, trio in SANXING.items():
        if all(z in present for z in trio):
            add("三刑", list(trio), [n for n, z in zhis if z in trio], {"xing": name})

    # 自刑（同字三见）
    for z in ZIXING:
        if present.count(z) >= 3:
            add("自刑", [z] * 3, [n for n, zz in zhis if zz == z])

    # 两两关系
    half_sanhe_n = {_pair_key(a, b): el for (a, b), el in HALF_SANHE.items()}
    for (n1, z1), (n2, z2) in combinations(zhis, 2):
        key = _pair_key(z1, z2)
        if z1 == z2:
            continue
        if key in _LIUHE_N:
            add("六合", [z1, z2], [n1, n2])
        if key in half_sanhe_n and half_sanhe_n[key] not in sanhe_elems:
            add("半三合", [z1, z2], [n1, n2], {"element": half_sanhe_n[key]})
        if key in _CHONG_N:
            add("冲", [z1, z2], [n1, n2])
        if key in _HAI_N:
            add("害", [z1, z2], [n1, n2])
        if key in _PO_N:
            add("破", [z1, z2], [n1, n2])
        if key == _pair_key(*ZIMAO):
            add("子卯刑", [z1, z2], [n1, n2])

    hits.sort(key=lambda h: -h["priority"])
    return {
        "hits": hits,
        "summary": {
            k: [h for h in hits if h["type"] == k]
            for k in ["三会", "三合", "六合", "半三合", "冲", "三刑", "自刑", "子卯刑", "害", "破"]
        },
    }


def find_stem_relations(pillars: dict) -> dict:
    """天干五合（含紧邻/争合/化神判定）+ 天干相冲。"""
    stems = [(n, p["gan"]) for n, p in pillars.items()]
    results = []
    chong_n = {_pair_key(a, b) for a, b in STEM_CHONG}
    for (n1, g1), (n2, g2) in combinations(stems, 2):
        adjacent = _adjacent(n1, n2)
        if _pair_key(g1, g2) in chong_n:
            results.append({
                "type": "相冲",
                "pair": [g1, g2],
                "pillars": [n1, n2],
                "hua": None,
                "status": "紧邻相冲" if adjacent else "隔位遥冲",
                "reasons": [] if adjacent else ["非紧邻"],
            })
        key = g1 + g2
        rev = g2 + g1
        hua = WUHE.get(key) or WUHE.get(rev)
        if not hua:
            continue
        # 争合：同类天干出现两次以上
        same = [n for n, g in stems if g in (g1, g2)]
        zhenghe = len(same) > 2
        # 化神：地支是否有化神本气
        zhis = [p["zhi"] for p in pillars.values()]
        has_huashen = any(ZHI_WX[z] == hua for z in zhis)
        status = "化" if (adjacent and has_huashen and not zhenghe) else "不化"
        reasons = []
        if not adjacent:
            reasons.append("非紧邻")
        if not has_huashen:
            reasons.append("地支无化神")
        if zhenghe:
            reasons.append("争合")
        results.append({
            "type": "五合",
            "pair": [g1, g2],
            "pillars": [n1, n2],
            "hua": hua,
            "status": status,
            "reasons": reasons,
        })
    return {"hits": results}


def classify_pair(a: str, b: str) -> str | None:
    """判定两支的关系（返回最高优先级的一种）。"""
    if a == b:
        return None
    key = _pair_key(a, b)
    if key in _LIUHE_N:
        return "合"
    if key in _CHONG_N:
        return "冲"
    if key == _pair_key(*ZIMAO):
        return "刑"
    if key in _HAI_N:
        return "害"
    if key in _PO_N:
        return "破"
    return None


def _adjacent(n1: str, n2: str) -> bool:
    order = ["year", "month", "day", "hour"]
    return abs(order.index(n1) - order.index(n2)) == 1


def attach(chart: dict) -> dict:
    """把关系结果挂到 chart 上。"""
    chart["relations"] = {
        "branch": find_branch_relations(chart["pillars"]),
        "stem": find_stem_relations(chart["pillars"]),
    }
    return chart
