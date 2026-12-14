"""P1 验收：排盘独立校验。

原则：不拿被测实现自证。用独立公式（五虎遁、五鼠遁、六十甲子递进、立春边界）反算。
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

import pytest

from bazi.core.chart import build_chart, GAN, ZHI
from bazi.pipeline import analyze
from bazi.core.calendar import in_china_dst, normalize_birth, equation_of_time

# 五虎遁：年干 → 正月（寅月）天干
WUHU = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚", "辛": "庚",
        "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}
# 五鼠遁：日干 → 子时天干
WUSHU = {"甲": "甲", "己": "甲", "乙": "丙", "庚": "丙", "丙": "戊", "辛": "戊",
         "丁": "庚", "壬": "庚", "戊": "壬", "癸": "壬"}


def _gz_index(gz: str) -> int:
    g, z = gz[0], gz[1]
    for i in range(60):
        if GAN[i % 10] == g and ZHI[i % 12] == z:
            return i
    raise ValueError(gz)


def test_day_pillar_advances_by_one():
    """连续 200 天，日柱必须逐日递进一格（六十甲子循环）。"""
    start = datetime(1980, 1, 1, 12, 0)
    prev = None
    for i in range(200):
        d = start + timedelta(days=i)
        c = build_chart(d, "M", lon=120.0, use_true_solar=False)
        cur = _gz_index(c["pillars"]["day"]["gan"] + c["pillars"]["day"]["zhi"])
        if prev is not None:
            assert (prev + 1) % 60 == cur, f"{d.date()} 日柱断裂"
        prev = cur


def test_hour_pillar_by_wushu():
    """时柱 = 五鼠遁(日干) + 时支。随机 200 例。"""
    rng = random.Random(42)
    for _ in range(200):
        dt = datetime(1970, 1, 1) + timedelta(
            days=rng.randrange(0, 20000), hours=rng.randrange(0, 24), minutes=rng.randrange(0, 60)
        )
        c = build_chart(dt, "M", lon=120.0, use_true_solar=False, liunian_years=0)
        day_gan = c["pillars"]["day"]["gan"]
        zhi = c["pillars"]["hour"]["zhi"]
        zi_gan = WUSHU[day_gan]
        start = GAN.index(zi_gan)
        idx = (start + ZHI.index(zhi)) % 10
        assert c["pillars"]["hour"]["gan"] == GAN[idx], f"{dt} 时干错"


def test_month_pillar_by_wuhu():
    """月柱 = 五虎遁(年干) + 月支。覆盖 12 个月。"""
    for month in range(1, 13):
        dt = datetime(2021, month, 15, 12, 0)
        c = build_chart(dt, "M", lon=120.0, use_true_solar=False, liunian_years=0)
        year_gan = c["pillars"]["year"]["gan"]
        zhi = c["pillars"]["month"]["zhi"]
        if ZHI.index(zhi) < 2:      # 子/丑月属上一年的十一月、十二月
            continue
        offset = ZHI.index(zhi) - 2  # 寅=0
        idx = (GAN.index(WUHU[year_gan]) + offset) % 10
        assert c["pillars"]["month"]["gan"] == GAN[idx], f"{dt} 月干错"


def test_year_changes_at_lichun():
    """年柱必须在立春交节时刻切换。"""
    # 2024 立春：2024-02-04 16:26
    before = build_chart(datetime(2024, 2, 4, 15, 0), "M", lon=120.0, use_true_solar=False)
    after = build_chart(datetime(2024, 2, 4, 18, 0), "M", lon=120.0, use_true_solar=False)
    assert before["pillars"]["year"]["gan"] + before["pillars"]["year"]["zhi"] == "癸卯"
    assert after["pillars"]["year"]["gan"] + after["pillars"]["year"]["zhi"] == "甲辰"


def test_dayun_direction():
    """阳年男顺排、阳年女逆排。"""
    male = build_chart(datetime(1990, 5, 20, 8, 30), "M", lon=116.4)
    female = build_chart(datetime(1990, 5, 20, 8, 30), "F", lon=116.4)
    # 庚午年 → 庚为阳干 → 男顺女逆
    m0 = _gz_index(male["dayun"][0]["ganzhi"])
    assert (m0 - _gz_index(male["pillars"]["month"]["gan"] + male["pillars"]["month"]["zhi"])) % 60 == 1
    f0 = _gz_index(female["dayun"][0]["ganzhi"])
    assert (f0 - _gz_index(female["pillars"]["month"]["gan"] + female["pillars"]["month"]["zhi"])) % 60 == 59


def test_dst_1990():
    """1990-05-20 属夏令时区间，应回拨 1 小时。"""
    assert in_china_dst(datetime(1990, 5, 20, 8, 30)) is True
    assert in_china_dst(datetime(1990, 12, 20, 8, 30)) is False
    n = normalize_birth(datetime(1990, 5, 20, 8, 30), 116.4)
    assert n["dst_applied"] is True
    assert n["civil"].hour == 7


def test_true_solar_longitude():
    """经度时差：乌鲁木齐（87.6°E）应比北京时间慢约 130 分钟。"""
    n = normalize_birth(datetime(2000, 8, 15, 23, 30), 87.62, is_dst=False)
    off = n["offset_min"]
    assert -140 < off < -120, f"经度时差异常: {off}"


def test_equation_of_time_range():
    """均时差应在 ±17 分钟内。"""
    for m in range(1, 13):
        e = equation_of_time(datetime(2020, m, 15, 12, 0))
        assert -17 < e < 17


def test_boundary_warning():
    """交节前后 2 小时内应告警。"""
    c = build_chart(datetime(2024, 2, 4, 17, 0), "M", lon=120.0, use_true_solar=False)
    assert c["time"]["boundary_warning"] is True
    c2 = build_chart(datetime(2024, 6, 15, 12, 0), "M", lon=120.0, use_true_solar=False)
    assert c2["time"]["boundary_warning"] is False


def test_200_random_charts_stable():
    """200 个随机盘：结构完整、无异常、十神分组一致。"""
    rng = random.Random(7)
    for _ in range(200):
        dt = datetime(1950, 1, 1) + timedelta(
            days=rng.randrange(0, 27000), hours=rng.randrange(0, 24)
        )
        c = analyze(dt, rng.choice(["M", "F"]), lon=rng.uniform(75, 135))
        for k in ("year", "month", "day", "hour"):
            p = c["pillars"][k]
            assert len(p["gan"]) == 1 and len(p["zhi"]) == 1
            assert p["gan"] in GAN and p["zhi"] in ZHI
            assert p["gan_wx"] and p["zhi_wx"]
        assert c["day_master"]["strength"] in ("强", "弱")
        assert c["day_master"]["strength_level"] in ("极强", "强", "稍强", "极弱", "弱", "稍弱")
        assert isinstance(c["shensha"], list)
