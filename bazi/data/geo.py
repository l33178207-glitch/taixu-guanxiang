"""省市区三级查询（含经纬度）。

数据来源：88250/city-geo（基于 modood/Administrative-divisions-of-China + 百度地图坐标）
结构：{省: {市: {区县: [经度, 纬度]}}}
"""
from __future__ import annotations

import json
import os

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "china_geo.json")
_TREE: dict | None = None


def _tree() -> dict:
    global _TREE
    if _TREE is None:
        with open(_PATH, encoding="utf-8") as f:
            _TREE = json.load(f)
    return _TREE


def provinces() -> list[str]:
    return list(_tree().keys())


def cities(province: str) -> list[str]:
    return list(_tree().get(province, {}).keys())


def areas(province: str, city: str) -> list[str]:
    return list(_tree().get(province, {}).get(city, {}).keys())


def lookup(province: str, city: str | None = None, area: str | None = None) -> dict:
    """按省/市/区县查经纬度。缺省时退回上一级。

    返回 {name, lng, lat, level}
    """
    t = _tree()
    if province not in t:
        raise KeyError(f"未知省份：{province}")
    prov = t[province]
    if not city:
        # 取省会（第一个市）的代表点
        c0 = next(iter(prov))
        lng, lat = next(iter(prov[c0].values()))
        return {"name": province, "lng": lng, "lat": lat, "level": "province", "city": c0}
    if city not in prov:
        raise KeyError(f"{province} 下无此市：{city}")
    city_map = prov[city]
    if not area:
        lng, lat = next(iter(city_map.values()))
        return {"name": f"{province}{city}", "lng": lng, "lat": lat, "level": "city", "city": city}
    if area not in city_map:
        raise KeyError(f"{city} 下无此区县：{area}")
    lng, lat = city_map[area]
    cn = "" if city in ("市辖区", "县", "省直辖县级行政区划") else city
    return {"name": f"{province}{cn}{area}", "lng": lng, "lat": lat,
            "level": "area", "city": city, "area": area}


def stats() -> dict:
    t = _tree()
    return {
        "provinces": len(t),
        "cities": sum(len(v) for v in t.values()),
        "areas": sum(len(c) for v in t.values() for c in v.values()),
    }
