# Third-Party Notices

This project incorporates or depends on the following open-source projects and datasets:

## 1. Python Dependencies

- **lunar-python** (`lunar_python==1.4.9`)
  - Upstream: https://github.com/6tail/lunar-python
  - License: MIT License
- **PyYAML** (`PyYAML>=6.0`)
  - Upstream: https://github.com/yaml/pyyaml
  - License: MIT License

## 2. Geographic Coordinate Dataset (`bazi/data/china_geo.json`)

- **city-geo** (`88250/city-geo`)
  - Upstream: https://github.com/88250/city-geo
  - License: Mulan Permissive Software License, Version 2 (MulanPSL-2.0)
  - Usage: Used solely to provide approximate city/district longitudes for local true solar time (真太阳时) offset calculation.
  - Note: If you require a dataset derived exclusively from international open-data coordinates (e.g., GeoNames CC BY 4.0), you may replace `bazi/data/china_geo.json` with any JSON file following the `{province: {city: {district: [longitude, latitude]}}}` schema.

## 3. Rules & Classical References (`bazi/rules/`, `bazi/data/daypillars.json`, `bazi/data/shensha_plain.json`)

All rule descriptions, plain-language day-pillar summaries, and shensha notes in this repository are original modern Chinese summaries based on traditional public-domain Chinese classics (such as *Sanming Tonghui* 《三命通会》, *Yuanhai Ziping* 《渊海子平》, *Ziping Zhenquan* 《子平真诠》, *Ditian Sui* 《滴天髓》, and *Qiongtong Baojian* 《穷通宝鉴》).
