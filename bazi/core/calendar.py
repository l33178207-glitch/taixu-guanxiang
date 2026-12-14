"""历法层：真太阳时、夏令时、节气边界。

设计要点
--------
1. 真太阳时 = 北京时间 + 经度时差 + 均时差
   经度时差：每偏离东经 120° 一度，差 4 分钟
   均时差：地球轨道偏心率与黄赤交角造成，±16 分钟内
2. 1986–1991 年中国实行夏令时，出生时间若为"钟表时间"须回拨 1 小时，
   否则时柱乃至日柱会整体错位。
3. 节气边界：出生在交节前后 2 小时内，月柱存在争议，须告警。
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta

# 中国大陆北京时间。见 https://data.iana.org/time-zones/tzdb/asia 的 PRC 规则。
CHINA_DST = {
    1986: ((5, 4), (9, 14)),
    1987: ((4, 12), (9, 13)),
    1988: ((4, 17), (9, 11)),
    1989: ((4, 16), (9, 17)),
    1990: ((4, 15), (9, 16)),
    1991: ((4, 14), (9, 15)),
}

# 交节前后多少小时内告警
BOUNDARY_HOURS = 2.0


def in_china_dst(dt: datetime) -> bool:
    """判断某"钟表时间"是否落在中国夏令时区间内。"""
    rng = CHINA_DST.get(dt.year)
    if not rng:
        return False
    (sm, sd), (em, ed) = rng
    # 开始日 02:00 直接跳至 03:00。结束日 01 点重复，默认取第一次。
    if (dt.month, dt.day) == (sm, sd) and dt.hour == 2:
        raise ValueError("夏令时切换日不存在 02:00 至 02:59，请核对钟表时间")
    if (dt.month, dt.day) == (em, ed) and dt.hour == 1:
        return dt.fold == 0
    return (sm, sd, 3) <= (dt.month, dt.day, dt.hour) < (em, ed, 2)


def equation_of_time(dt: datetime) -> float:
    """均时差（分钟）。NOAA 近似式，误差 < 30 秒。"""
    n = dt.timetuple().tm_yday
    b = 2 * math.pi * (n - 1) / 365.0
    eot = 229.18 * (
        0.000075
        + 0.001868 * math.cos(b)
        - 0.032077 * math.sin(b)
        - 0.014615 * math.cos(2 * b)
        - 0.040849 * math.sin(2 * b)
    )
    return eot


def longitude_offset_minutes(lon: float, standard_lon: float = 120.0) -> float:
    """经度时差（分钟）。东经为正。"""
    return (lon - standard_lon) * 4.0


def to_true_solar(dt: datetime, lon: float, standard_lon: float = 120.0) -> tuple[datetime, float]:
    """由钟表时间（已含夏令时判断）求真太阳时。

    返回 (真太阳时 datetime, 总偏移分钟)。
    注：调用方应先处理夏令时（见 normalize_birth）。
    """
    offset = longitude_offset_minutes(lon, standard_lon) + equation_of_time(dt)
    return dt + timedelta(minutes=offset), offset


def normalize_birth(
    dt: datetime, lon: float, is_dst: bool | None = None, standard_lon: float = 120.0
) -> dict:
    """把出生时间规范化：处理夏令时 → 求真太阳时。

    is_dst: None=自动按年份区间判断；True=强制视为夏令时；False=不处理
    """
    dst_flag = in_china_dst(dt) if is_dst is None else is_dst
    civil = dt - timedelta(hours=1) if dst_flag else dt
    true_solar, offset = to_true_solar(civil, lon, standard_lon)
    return {
        "raw": dt,
        "dst_applied": dst_flag,
        "civil": civil,
        "true_solar": true_solar,
        "offset_min": round(offset, 1),
    }


def jieqi_gap_hours(birth: datetime, jie_solar: datetime) -> float:
    """出生时刻与某个"节"的距离（小时，取绝对值）。"""
    return abs((birth - jie_solar).total_seconds()) / 3600.0


def is_boundary(birth: datetime, prev_jie: datetime, next_jie: datetime,
                hours: float = BOUNDARY_HOURS) -> bool:
    return min(jieqi_gap_hours(birth, prev_jie), jieqi_gap_hours(birth, next_jie)) <= hours
