"""旺衰判定（P2）。

参考《滴天髓》《子平真诠》日主强弱通论：
  四条件：得令（月令）、得势（天干有印）、得助（天干有比劫）、得地（地支有根）
  六档：极强 / 强 / 稍强 ｜ 极弱 / 弱 / 稍弱
  流程：判四条件 → 过天干合化 → 过地支刑冲合害（三合抹字）→ 重定强弱
"""
from __future__ import annotations

GAN_WX = dict(zip("甲乙丙丁戊己庚辛壬癸", "木木火火土土金金水水"))
ZHI_WX = dict(zip("子丑寅卯辰巳午未申酉戌亥", "水土木木土火火土金金土水"))

# 十二长生：阳干顺行、阴干逆行；此处只用于"得令"判断（长生/临官/帝旺/墓库）
CHANGSHENG_START = {
    "甲": "亥", "乙": "午", "丙": "寅", "丁": "酉", "戊": "寅",
    "己": "酉", "庚": "巳", "辛": "子", "壬": "申", "癸": "卯",
}
ZHI_ORDER = "子丑寅卯辰巳午未申酉戌亥"
STAGES = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]
YANG_GAN = set("甲丙戊庚壬")
# 得令的四个位置
DECENT_STAGES = {"长生", "临官", "帝旺", "墓"}


def _stage(gan: str, zhi: str) -> str:
    start = CHANGSHENG_START[gan]
    i0 = ZHI_ORDER.index(start)
    i1 = ZHI_ORDER.index(zhi)
    step = (i1 - i0) % 12 if gan in YANG_GAN else (i0 - i1) % 12
    return STAGES[step]


HIDDEN = {  # 地支藏干（本气, 中气, 余气）
    "子": "癸", "丑": "己癸辛", "寅": "甲丙戊", "卯": "乙",
    "辰": "戊乙癸", "巳": "丙庚戊", "午": "丁己", "未": "己丁乙",
    "申": "庚壬戊", "酉": "辛", "戌": "戊辛丁", "亥": "壬甲",
}
ROOT_LEVEL = {0: "强根", 1: "中根", 2: "微根"}


def _roots(gan: str, zhis: list[str]) -> list[dict]:
    """返回该天干在地支中的根（含同五行同阴阳与异阴阳通根），标注强弱。"""
    my_wx = GAN_WX[gan]
    out = []
    for z in zhis:
        hidden = HIDDEN.get(z, "")
        for i, h in enumerate(hidden):
            if GAN_WX.get(h) == my_wx:
                out.append({
                    "zhi": z,
                    "hidden_gan": h,
                    "same_polarity": h == gan,
                    "level": ROOT_LEVEL.get(i, "微根"),
                })
                break
    return out


def evaluate(chart: dict) -> dict:
    p = chart["pillars"]
    day_gan = p["day"]["gan"]
    month_zhi = p["month"]["zhi"]
    zhis = [p[k]["zhi"] for k in ("year", "month", "day", "hour")]

    # 1) 得令
    stage = _stage(day_gan, month_zhi)
    de_ling = stage in DECENT_STAGES

    # 2) 得势 / 得助：天干（除日干）有印 / 有比劫
    gan_counts = chart.get("shishen_gan_count", {})
    de_yin = gan_counts.get("印", 0) > 0
    de_bi = gan_counts.get("比劫", 0) > 0
    de_shi = de_yin or de_bi

    # 3) 得地：地支有根
    root_list = _roots(day_gan, zhis)
    roots = [r["zhi"] for r in root_list]
    de_di = len(roots) > 0
    root_quality = max((r["level"] for r in root_list), key=lambda x: {"强根":3,"中根":2,"微根":1}[x]) if root_list else None

    # 4) 三合抹字：若日主五行被三合局"抹掉"，得地失效
    wiped = []
    rel = (chart.get("relations") or {}).get("branch", {}).get("summary", {})
    for h in rel.get("三合", []):
        elem = h.get("element")
        if elem and elem != GAN_WX[day_gan]:
            # 合化后转为他行，原支不再为日主提供根
            wiped = [z for z in roots if z in h["branches"]]
            if wiped:
                de_di = False
            break

    # 定档
    if de_ling and de_di and de_shi:
        level, strength = "极强", "强"
    elif de_ling and (de_di or de_shi):
        level, strength = "强", "强"
    elif (not de_ling) and de_di and de_shi:
        level, strength = "稍强", "强"
    elif (not de_ling) and (not de_di) and (not de_shi):
        level, strength = "极弱", "弱"
    elif (not de_ling) and (de_di or de_shi):
        level, strength = "弱", "弱"
    else:
        level, strength = "稍弱", "弱"

    root_desc = "、".join(f"{r['zhi']}({r['level']})" for r in root_list) if root_list else "无"
    reasons = [
        f"{'得' if de_ling else '不得'}令（{day_gan}{month_zhi}，十二长生为「{stage}」）",
        f"{'得' if de_shi else '不得'}势（天干印 {gan_counts.get('印',0)}、比劫 {gan_counts.get('比劫',0)}）",
        f"{'得' if de_di else '不得'}地（根：{root_desc}）",
    ]
    if wiped:
        reasons.append(f"三合抹字：{'、'.join(wiped)} 被合化，得地失效")

    return {
        "strength": strength,          # 强 / 弱（粗分）
        "level": level,                # 六档
        "conditions": {"de_ling": de_ling, "de_shi": de_shi, "de_di": de_di,
                       "de_yin": de_yin, "de_bi": de_bi},
        "stage_in_month": stage,
        "roots": root_list,
        "root_quality": root_quality,
        "reasons": reasons,
    }


def attach(chart: dict) -> dict:
    r = evaluate(chart)
    chart["day_master"].update({
        "strength": r["strength"],
        "strength_level": r["level"],
        "strength_detail": r,
    })
    return chart
