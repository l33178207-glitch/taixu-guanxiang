"""命令行入口。

用法：
  python -m bazi.cli --birth "1990-05-20 08:30" --gender M --lon 116.4 --place 北京
  python -m bazi.cli ... --out report.md --json chart.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .pipeline import analyze
from .rules.engine import load_rules, evaluate
from .core.suiyun import scan
from .core.fortune import synthesize
from .report.render import render
from .data.geo import lookup as geo_lookup

RULE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="bazi", description="八字命盘解析（本门口径）")
    ap.add_argument("--birth", required=True, help='出生时间，如 "1990-05-20 08:30"')
    ap.add_argument("--calendar", default="solar", choices=["solar", "lunar"],
                    help="solar=阳历（默认） lunar=农历")
    ap.add_argument("--leap", action="store_true", help="农历闰月")
    ap.add_argument("--province", default=None, help="出生省份，如 河北省")
    ap.add_argument("--city", default=None, help="出生城市，如 石家庄市")
    ap.add_argument("--area", default=None, help="出生区县，如 正定县")
    ap.add_argument("--gender", default="M", choices=["M", "F"], help="M=男 F=女")
    ap.add_argument("--lon", type=float, default=116.40, help="出生地经度（东经为正）")
    ap.add_argument("--lat", type=float, default=None)
    ap.add_argument("--place", default="", help="出生地名称")
    ap.add_argument("--no-true-solar", action="store_true", help="不使用真太阳时（对照用）")
    ap.add_argument("--dst", choices=["auto", "yes", "no"], default="auto")
    ap.add_argument("--years", type=int, default=5, help="岁运扫描年数")
    ap.add_argument("--out", default=None, help="Markdown 输出路径")
    ap.add_argument("--json", default=None, help="chart JSON 输出路径")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    is_dst = {"auto": None, "yes": True, "no": False}[a.dst]
    # 地区优先：给了省市县就查经纬度
    if a.province:
        g = geo_lookup(a.province, a.city, a.area)
        a.lon, a.lat, a.place = g["lng"], g["lat"], g["name"]
    chart = analyze(
        a.birth, a.gender, lon=a.lon, lat=a.lat, place_name=a.place,
        use_true_solar=not a.no_true_solar, is_dst=is_dst,
        liunian_years=max(a.years, 1),
        calendar=a.calendar,
        leap_month=a.leap,
    )
    chart["suiyun"] = scan(chart, a.years)
    rules = load_rules(RULE_DIR)
    claims = evaluate(chart, rules)
    fortune = synthesize(chart, claims, chart["suiyun"])
    chart["fortune"] = fortune
    md = render(chart, claims, chart["suiyun"],
                title=f"八字命盘解读 · {a.place or ''} {a.birth}",
                fortune=fortune)

    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(chart, f, ensure_ascii=False, indent=2)
        if not a.quiet:
            print(f"[json] {a.json}", file=sys.stderr)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(md)
        if not a.quiet:
            print(f"[markdown] {a.out}", file=sys.stderr)
    if not a.out and not a.quiet:
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
