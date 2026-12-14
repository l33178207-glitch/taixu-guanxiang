"""排盘内核：四柱、十神、藏干、纳音、旬空、十二长生、大运、流年。

本模块只做"算"，不含任何断语。所有结论必须可由 lunar_python + 公式复核。
"""
from __future__ import annotations

import re
from datetime import datetime, time
from functools import lru_cache

from lunar_python import Lunar, Solar

from .calendar import is_boundary, normalize_birth

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"

GAN_WX = dict(zip(GAN, "木木火火土土金金水水"))
GAN_YY = dict(zip(GAN, ["阳", "阴"] * 5))   # 甲阳乙阴丙阳丁阴…
ZHI_WX = dict(zip(ZHI, "水土木木土火火土金金土水"))
ZHI_YY = dict(zip(ZHI, ["阳", "阴"] * 6))

# 十神：以日干为我，对目标干求关系
WX_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WX_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def shishen(day_gan: str, target_gan: str) -> str:
    """由日干与目标干求十神。"""
    me, other = GAN_WX[day_gan], GAN_WX[target_gan]
    same_polarity = GAN_YY[day_gan] == GAN_YY[target_gan]
    if me == other:
        return "比肩" if same_polarity else "劫财"
    if WX_SHENG[me] == other:
        return "食神" if same_polarity else "伤官"
    if WX_KE[me] == other:
        return "偏财" if same_polarity else "正财"
    if WX_KE[other] == me:
        return "七杀" if same_polarity else "正官"
    if WX_SHENG[other] == me:
        return "偏印" if same_polarity else "正印"
    raise ValueError(f"无法判定 {day_gan} vs {target_gan}")


SS_GROUP = {
    "比肩": "比劫", "劫财": "比劫",
    "食神": "食伤", "伤官": "食伤",
    "偏财": "财", "正财": "财",
    "七杀": "官杀", "正官": "官杀",
    "偏印": "印", "正印": "印",
}


@lru_cache(maxsize=256)
def year_ganzhi(year: int) -> str:
    """仅缓存与出生信息无关的年度干支。"""
    return Solar.fromYmd(year, 6, 1).getLunar().getYearInGanZhi()


def build_chart(
    birth: str | datetime,
    gender: str = "M",
    lon: float = 116.40,
    lat: float | None = None,
    place_name: str = "",
    use_true_solar: bool = True,
    is_dst: bool | None = None,
    liunian_years: int = 10,
    start_year: int | None = None,
    calendar: str = "solar",
    leap_month: bool = False,
) -> dict:
    """构建命盘。

    birth: 'YYYY-MM-DD HH:MM' 或 datetime（钟表时间）
    gender: 'M' / 'F'
    lon: 出生地经度（东经正）
    """
    # 农历月长由农历库判定，例如二月三十可能是有效日期。
    lunar_input = None
    if calendar == "lunar":
        if isinstance(birth, str):
            parts = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:[ T](.+))?", birth)
            if not parts:
                raise ValueError("请使用 YYYY-MM-DD HH:MM 格式输入农历日期")
            y, m, d = map(int, parts.group(1, 2, 3))
            clock = time.fromisoformat(parts.group(4) or "00:00")
        else:
            y, m, d, clock = birth.year, birth.month, birth.day, birth.time()
        if not 1 <= m <= 12 or not 1 <= d <= 30:
            raise ValueError("农历月份或日期超出范围")
        lun = Lunar.fromYmdHms(y, -m if leap_month else m, d,
                               clock.hour, clock.minute, clock.second)
        lunar_input = {"year": y, "month": m, "day": d,
                       "hour": clock.hour, "minute": clock.minute, "leap": leap_month,
                       "text": lun.toString()}
        so = lun.getSolar()
        dt = datetime(so.getYear(), so.getMonth(), so.getDay(),
                      so.getHour(), so.getMinute(), so.getSecond())
    else:
        dt = datetime.fromisoformat(birth) if isinstance(birth, str) else birth

    norm = normalize_birth(dt, lon, is_dst)
    # 是否用真太阳时（本门主张用真太阳时；保留开关以便对照）
    effective = norm["true_solar"] if use_true_solar else norm["civil"]

    solar = Solar.fromYmdHms(effective.year, effective.month, effective.day,
                             effective.hour, effective.minute, effective.second)
    lunar = solar.getLunar()
    ec = lunar.getEightChar()
    # 子时口径：本门"不分早晚子时，亥为终"，23:00 起即次日子时。
    # lunar_python 的 sect=1 与此一致（日柱进次日，时柱随之自洽）；
    # sect=2 会保留当日日柱却用次日干起时，属"分早晚子时"派，本门不用。
    ec.setSect(1)

    day_gan = ec.getDayGan()

    def pillar(g, z, ss_g, cg, ss_z, nayin, xunkong, dishi) -> dict:
        return {
            "gan": g, "zhi": z,
            "gan_wx": GAN_WX[g], "zhi_wx": ZHI_WX[z],
            "gan_yy": GAN_YY[g], "zhi_yy": ZHI_YY[z],
            "shishen": ss_g,
            "canggan": list(cg),
            "canggan_shishen": list(ss_z),
            "nayin": nayin,
            "xunkong": xunkong,
            "dishi": dishi,
        }

    pillars = {
        "year": pillar(ec.getYearGan(), ec.getYearZhi(), ec.getYearShiShenGan(),
                       ec.getYearHideGan(), ec.getYearShiShenZhi(),
                       ec.getYearNaYin(), ec.getYearXunKong(), ec.getYearDiShi()),
        "month": pillar(ec.getMonthGan(), ec.getMonthZhi(), ec.getMonthShiShenGan(),
                        ec.getMonthHideGan(), ec.getMonthShiShenZhi(),
                        ec.getMonthNaYin(), ec.getMonthXunKong(), ec.getMonthDiShi()),
        "day": pillar(ec.getDayGan(), ec.getDayZhi(), "日主",
                      ec.getDayHideGan(), ec.getDayShiShenZhi(),
                      ec.getDayNaYin(), ec.getDayXunKong(), ec.getDayDiShi()),
        "hour": pillar(ec.getTimeGan(), ec.getTimeZhi(), ec.getTimeShiShenGan(),
                       ec.getTimeHideGan(), ec.getTimeShiShenZhi(),
                       ec.getTimeNaYin(), ec.getTimeXunKong(), ec.getTimeDiShi()),
    }

    # 十神计数（含透干与藏干，分组）
    counts: dict[str, int] = {}
    gan_counts: dict[str, int] = {}
    for p in pillars.values():
        for ss in [p["shishen"]] + p["canggan_shishen"]:
            if ss and ss != "日主":
                counts[SS_GROUP[ss]] = counts.get(SS_GROUP[ss], 0) + 1
        if p["shishen"] and p["shishen"] != "日主":
            gan_counts[SS_GROUP[p["shishen"]]] = gan_counts.get(SS_GROUP[p["shishen"]], 0) + 1

    # 节气边界
    prev_jie = lunar.getPrevJie().getSolar()
    next_jie = lunar.getNextJie().getSolar()
    boundary = is_boundary(
        effective,
        datetime(prev_jie.getYear(), prev_jie.getMonth(), prev_jie.getDay(),
                 prev_jie.getHour(), prev_jie.getMinute(), prev_jie.getSecond()),
        datetime(next_jie.getYear(), next_jie.getMonth(), next_jie.getDay(),
                 next_jie.getHour(), next_jie.getMinute(), next_jie.getSecond()),
    )

    # 大运
    yun = ec.getYun(1 if gender.upper().startswith("M") else 0)
    base_age = yun.getStartYear() + yun.getStartMonth() / 12 + yun.getStartDay() / 360
    dayun = []
    for i, d in enumerate(yun.getDaYun()):
        if i == 0:
            continue  # 第 0 步为起运前
        dayun.append({
            "index": i,
            "ganzhi": d.getGanZhi(),
            "start_age": d.getStartAge(),                        # 虚岁
            "start_age_exact": round(base_age + (i - 1) * 10, 2),  # 精确起运年龄
            "end_age": round(base_age + i * 10, 1),
            "start_year": d.getStartYear(),
            "end_year": d.getEndYear(),
            "shishen": shishen(day_gan, d.getGanZhi()[0]) if d.getGanZhi() else None,
        })

    # 流年
    sy = start_year or datetime.now().year
    liunian = []
    for y in range(sy, sy + liunian_years):
        gz = year_ganzhi(y)
        liunian.append({"year": y, "ganzhi": gz, "shishen": shishen(day_gan, gz[0])})

    return {
        "meta": {"version": "1.0", "engine": "bazi-core/0.1", "gender": gender.upper()},
        "input": {"birth": dt.isoformat(sep=" "), "gender": gender.upper(),
                  "calendar": calendar, "lunar_input": lunar_input,
                  "place": {"name": place_name, "lon": lon, "lat": lat}},
        "time": {
            "civil": norm["civil"].strftime("%Y-%m-%d %H:%M"),
            "true_solar": norm["true_solar"].strftime("%Y-%m-%d %H:%M"),
            "dst_applied": norm["dst_applied"],
            "offset_min": norm["offset_min"],
            "used": "true_solar" if use_true_solar else "civil",
            "shichen": ec.getTimeZhi(),
            "lunar_date": lunar.toString(),
            "solar_date": solar.toYmd(),
            "jieqi": {
                "prev": lunar.getPrevJie().getName(),
                "prev_at": prev_jie.toYmdHms(),
                "next": lunar.getNextJie().getName(),
                "next_at": next_jie.toYmdHms(),
            },
            "boundary_warning": boundary,
        },
        "pillars": pillars,
        "day_master": {
            "gan": day_gan,
            "wx": GAN_WX[day_gan],
            "yin_yang": GAN_YY[day_gan],
            "month_zhi": ec.getMonthZhi(),
            "strength": None,      # 由 strength.py 填充（P2）
            "strength_level": None,
        },
        "shishen_count": counts,
        "shishen_gan_count": gan_counts,
        "extra": {
            "taiyuan": ec.getTaiYuan(),
            "taiyuan_nayin": ec.getTaiYuanNaYin(),
            "minggong": ec.getMingGong(),
            "minggong_nayin": ec.getMingGongNaYin(),
            "shengong": ec.getShenGong(),
            "shengong_nayin": ec.getShenGongNaYin(),
            "taixi": ec.getTaiXi(),
        },
        "relations": None,   # 由 relations.py 填充
        "shensha": None,     # 由 shensha.py 填充
        "dayun": dayun,
        "liunian": liunian,
        "_raw": {"effective": effective},
    }
