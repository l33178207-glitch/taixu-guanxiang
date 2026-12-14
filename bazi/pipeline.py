"""总装：排盘 → 关系 → 神煞 → 旺衰 → 格局 → 用神 → 规则命中。

对外只暴露 analyze()。
"""
from __future__ import annotations

from datetime import datetime

from .core import chart as chart_mod
from .core import relations as rel_mod
from .core import shensha as ss_mod
from .core import strength as st_mod
from .core import geju as gj_mod
from .core import facts as facts_mod


def analyze(
    birth: str | datetime,
    gender: str = "M",
    lon: float = 116.40,
    lat: float | None = None,
    place_name: str = "",
    use_true_solar: bool = True,
    is_dst: bool | None = None,
    liunian_years: int = 10,
    calendar: str = "solar",
    leap_month: bool = False,
) -> dict:
    c = chart_mod.build_chart(
        birth, gender, lon, lat, place_name, use_true_solar, is_dst, liunian_years,
        calendar=calendar, leap_month=leap_month,
    )
    rel_mod.attach(c)
    ss_mod.attach(c)
    st_mod.attach(c)
    gj_mod.attach(c)
    facts_mod.enrich(c)
    c.pop("_raw", None)
    return c
