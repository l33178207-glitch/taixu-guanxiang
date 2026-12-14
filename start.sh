#!/usr/bin/env bash
# Linux / macOS 启动脚本
set -e
cd "$(dirname "$0")"

PY=${PYTHON:-python3}
PORT=${PORT:-8000}

if [ ! -d .venv ]; then
  echo "[1/3] 创建虚拟环境…"
  $PY -m venv .venv
fi

echo "[2/3] 安装依赖…"
. .venv/bin/activate
python -m pip install -q -r requirements.txt

echo "[3/3] 启动服务： http://127.0.0.1:${PORT}"
exec python run.py --port "${PORT}"
