"""日期输入、历史钟表时间及报告展示的边界回归。"""
from datetime import datetime

import pytest
from lunar_python import Solar

from bazi.core.calendar import in_china_dst
from bazi.core.chart import year_ganzhi
from bazi.pipeline import analyze
from bazi.report.render import render
from bazi.web import _run_analysis


@pytest.mark.parametrize("lunar,leap,solar", [
    ("2024-02-30", False, "2024-04-08"),
    ("2023-02-29", True, "2023-04-19"),
])
def test_lunar_february(lunar, leap, solar):
    req = dict(birth=lunar + " 12:00", gender="M", lon=116.4,
               calendar="lunar", leap=leap)
    chart = _run_analysis(req)["chart"]
    assert chart["input"]["birth"] == solar + " 12:00:00"
    assert chart["pillars"] == analyze(solar + " 12:00")["pillars"]
    with pytest.raises(ValueError):
        analyze(req["birth"], calendar="solar")


@pytest.mark.parametrize("stamp,expected", [
    ("1988-04-12 09:45", False), ("1988-04-17 01:59", False),
    ("1988-04-17 03:00", True), ("1990-09-16 01:59", True),
    ("1990-09-16 02:00", False), ("1990-09-16 09:45", False),
])
def test_dst_boundary(stamp, expected):
    assert in_china_dst(datetime.fromisoformat(stamp)) is expected


def test_dst_skipped_and_repeated_hours():
    with pytest.raises(ValueError):
        analyze("1988-04-17 02:15")
    assert not in_china_dst(datetime(1990, 9, 16, 1, 15, fold=1))


def test_clock_and_effective_date():
    chart = analyze("2000-01-01 00:30", lon=87.62)
    assert chart["time"]["solar_date"] == "1999-12-31"
    assert "输入：**2000-01-01 00:30**" in render(chart, {"claims": []})


def test_civil_report():
    chart = analyze("2000-01-01 00:30", lon=87.62, use_true_solar=False)
    md = render(chart, {"claims": []})
    assert "未启用真太阳时" in md and "时差较大" not in md


def test_year_ganzhi_matches_library():
    for year in (1901, 1988, 2000, 2030, 2120):
        assert year_ganzhi(year) == Solar.fromYmd(year, 6, 1).getLunar().getYearInGanZhi()
