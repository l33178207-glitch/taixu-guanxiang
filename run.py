#!/usr/bin/env python3
"""八字解析服务 · 启动入口

用法：
  python run.py                    # 监听 127.0.0.1:8000（仅本机）
  python run.py --port 9000        # 改端口
  python run.py --host 127.0.0.1   # 只允许本机访问（本地试用）

也可用环境变量：BAZI_HOST / BAZI_PORT（或 PORT，云平台常用）
"""
from __future__ import annotations

from bazi.web import main


if __name__ == "__main__":
    main()
