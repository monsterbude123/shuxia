#!/bin/bash
# === 书侠 ShuXia 重启 ===
# 用法: bash shuxia/bin/restart.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

echo ""
echo "=== 书侠 ShuXia 重启 ==="

# 1. 杀端口
echo "[1/3] 清理端口..."
for port in 8765 5173; do
    pid=$(netstat -ano 2>/dev/null | grep ":$port " | awk '{print $NF}' | sort -u)
    if [ -n "$pid" ]; then
        echo "  kill port $port (pid: $pid)"
        taskkill //F //PID $pid 2>/dev/null
    fi
done
sleep 1

# 2. 启动后端
echo "[2/3] 启动后端..."
cd "$BACKEND"
.venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8765 &
sleep 2

# 3. 启动前端
echo "[3/3] 启动前端..."
cd "$FRONTEND"
npx vite --host 127.0.0.1 --port 5173 &
sleep 2

echo ""
echo "=== 服务已就绪 ==="
echo "  前端: http://127.0.0.1:5173/"
echo "  后端: http://127.0.0.1:8765/"
echo "  API:  http://127.0.0.1:8765/api/health"

cd "$ROOT"
wait
