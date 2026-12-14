#!/usr/bin/env python3
"""八字解析服务 · 启动入口

用法：
  python run.py                    # 监听 127.0.0.1:8000（仅本机）
  python run.py --port 9000        # 改端口
  python run.py --host 127.0.0.1   # 只允许本机访问（本地试用）

也可用环境变量：BAZI_HOST / BAZI_PORT（或 PORT，云平台常用）
"""
from __future__ import annotations

import argparse
import os

from bazi.web import serve


def main() -> None:
    ap = argparse.ArgumentParser(description="八字命盘解读 · Web 服务")
    ap.add_argument("--host", default=os.environ.get("BAZI_HOST", "127.0.0.1"),
                    help="监听地址，默认 127.0.0.1；容器可显式设置公开监听并由宿主限制端口")
    ap.add_argument("--port", type=int,
                    default=int(os.environ.get("BAZI_PORT") or os.environ.get("PORT") or 8000),
                    help="端口，默认 8000")
    a = ap.parse_args()
    serve(a.host, a.port)


if __name__ == "__main__":
    main()
