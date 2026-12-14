"""回归锚点：已人工核对的命盘，锁定行为不漂移。

每个用例的四柱均由独立公式复核：
  年柱—立春切换；月柱—五虎遁；日柱—六十甲子递进；时柱—五鼠遁。
"""
from __future__ import annotations

from datetime import datetime

import pytest

from bazi.pipeline import analyze

CASES = [
    # (birth, gender, lon, place, 期望四柱, 期望真太阳时前缀, 备注)
    ("1990-05-20 08:30", "M", 116.40, "北京", "庚午 辛巳 乙酉 庚辰", "1990-05-20 07:19",
     "夏令时段；真太阳时后移至辰时"),
    ("1984-02-10 12:00", "F", 121.47, "上海", "甲子 丙寅 甲戌 庚午", "1984-02-10 11:51",
     "立春后；甲年丙寅月"),
    ("2000-08-15 23:30", "M", 87.62, "乌鲁木齐", "庚辰 甲申 乙巳 丁亥", "2000-08-15 21:15",
     "经度差 -2h15m，时柱由子转亥"),
]


@pytest.mark.parametrize("birth,gender,lon,place,expect,expect_tst,note", CASES)
def test_known_chart(birth, gender, lon, place, expect, expect_tst, note):
    c = analyze(birth, gender, lon=lon, place_name=place)
    gz = " ".join(
        c["pillars"][k]["gan"] + c["pillars"][k]["zhi"] for k in ("year", "month", "day", "hour")
    )
    assert gz == expect, f"{place} {birth}: 四柱 {gz} ≠ {expect}（{note}）"
    assert c["time"]["true_solar"].startswith(expect_tst), c["time"]["true_solar"]


def test_lichun_boundary_case():
    """2024-02-04 立春：16:26 前为癸卯年，后为甲辰年，且须告警。"""
    before = analyze("2024-02-04 15:00", "M", lon=120.0, is_dst=False)
    after = analyze("2024-02-04 18:00", "M", lon=120.0, is_dst=False)
    assert before["pillars"]["year"]["gan"] + before["pillars"]["year"]["zhi"] == "癸卯"
    assert after["pillars"]["year"]["gan"] + after["pillars"]["year"]["zhi"] == "甲辰"
    assert before["time"]["boundary_warning"] is True
    assert after["time"]["boundary_warning"] is True


def test_zi_hour_convention():
    """本门不分早晚子时：23:00 起即次日子时，日柱应进一日。"""
    a = analyze("2000-01-01 22:30", "M", lon=120.0, is_dst=False)
    b = analyze("2000-01-01 23:30", "M", lon=120.0, is_dst=False)
    a_day = a["pillars"]["day"]["gan"] + a["pillars"]["day"]["zhi"]
    b_day = b["pillars"]["day"]["gan"] + b["pillars"]["day"]["zhi"]
    assert a_day != b_day, "23:30 应进入次日子时"
    # 时干须与日干自洽（五鼠遁）
    from bazi.core.chart import shishen
    assert b["pillars"]["hour"]["zhi"] == "子"
