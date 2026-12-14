# 太虚观象 · Taixu Guanxiang (v4)

[English](README_EN.md) | 简体中文

[![Tests](https://github.com/l33178207-glitch/taixu-guanxiang/actions/workflows/test.yml/badge.svg)](https://github.com/l33178207-glitch/taixu-guanxiang/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)

一个**纯 Python、零数据库、无外部 LLM/API 依赖**的传统八字排盘与结构化白话解读引擎。支持真太阳时校准、四柱排盘、旺衰与格局判定、YAML 可扩展规则引擎、大运流年推演、双人合盘及本地 Web / CLI 报告生成。

> 传统文化算法与规则引擎开源项目，仅供文化体验与技术研究参考，不用于医疗、投资或其他重大决策。

---

## 界面预览

| 天机罗盘首页 | 结构化命盘解读报告 |
| :---: | :---: |
| ![天机罗盘首页](docs/screenshot-home.png) | ![命盘解读报告](docs/screenshot-report.png) |

---

## 核心特性

- **完全本地运行**：纯 Python + 标准库 HTTP 服务，不依赖外部数据库或在线大模型 API，单机与 Docker 均可一键启动。
- **真太阳时与完整历法**：内置全国省市区经度查询与节气交节计算，支持公历/农历与早晚子时处理。
- **透明可扩展的 YAML 规则引擎**：`bazi/rules/` 采用声明式条件语法（`all` / `any` / `not`）、互斥冲突消解（`conflicts_with`）与分组独占（`group`），方便二次开发与自定义规则扩展。
- **单人命盘 + 双人合盘 + 大运流年**：输出结构化 JSON、Markdown 与交互式 HTML 报告，支持示例预览与本地浏览记录。
- **安全与测试完备**：默认仅监听 `127.0.0.1`，支持严格的公网 HTTPS Origin / 受信任代理校验（见 [DEPLOY.md](DEPLOY.md)），内置 `pytest` 自动化测试套件。

---

## 快速开始

推荐 Python 3.11 / 3.12。Windows 可双击 `start.bat`，Linux / macOS 运行 `bash start.sh`，或手动执行：

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py --host 127.0.0.1 --port 8000
```

浏览器打开 `http://127.0.0.1:8000/` 或 `http://localhost:8000/` 即可体验（首页可直接查看内置示例，无需填写个人资料）。也支持以标准 Python 包方式安装：

```sh
pip install -e .
taixu-web --port 8000
```

### Docker 运行

```sh
docker compose up -d --build
```

详细反向代理与 HTTPS 部署说明请见 [DEPLOY.md](DEPLOY.md)。

---

## 项目结构

```text
├── bazi/
│   ├── core/       # 历法、真太阳时、排盘、五行、旺衰、格局、神煞、刑冲合害、大运流年、合盘
│   ├── rules/      # 声明式 YAML 规则引擎与规则库（用神、六亲、断语、组合、参考扩展）
│   ├── data/       # 经纬度查询与公版典籍原创白话辞典
│   ├── report/     # Markdown/HTML 报告渲染与前端静态资源
│   ├── cli.py      # 命令行入口
│   ├── pipeline.py # 完整分析流水线
│   └── web.py      # 内置 HTTP 服务与 API
├── tests/          # pytest 单元测试（历法、排盘、规则冲突、Web 传输安全）
├── Dockerfile
└── docker-compose.yml
```

---

## 运行测试

```sh
pip install pytest
python -m pytest -q
```

---

## 开源许可与第三方声明

- 本项目源码采用 [MIT License](LICENSE) 开源。
- 第三方依赖（`lunar-python`、`PyYAML`）与地理数据（`88250/city-geo`）的许可声明详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
