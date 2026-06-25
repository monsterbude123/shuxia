#!/usr/bin/env bash
# ── 书侠 ShuXia — 导出 Docker 镜像为可分发包 ──
# 用法: bash bin/export_images.sh [tag]
#   tag 默认: latest
# 产出: shuxia-images-{tag}.tar.gz（含镜像 tar + compose + env 模板）

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

TAG="${1:-latest}"
OUTDIR="${ROOT}/dist/docker"
ARCHIVE="shuxia-images-${TAG}.tar.gz"

mkdir -p "${OUTDIR}"

echo "========================================"
echo "  书侠 ShuXia — 导出镜像"
echo "  标签: ${TAG}"
echo "  产出: dist/docker/${ARCHIVE}"
echo "========================================"

# ── 导出镜像 ──
echo ""
echo "[1/3] 导出后端镜像..."
docker save -o "${OUTDIR}/shuxia-backend-${TAG}.tar" "shuxia-backend:${TAG}"

echo "[2/3] 导出前端镜像..."
docker save -o "${OUTDIR}/shuxia-frontend-${TAG}.tar" "shuxia-frontend:${TAG}"

# ── 复制配置文件 ──
echo "[3/3] 打包配置文件..."
cp docker-compose.yml "${OUTDIR}/"
cp .dockerignore "${OUTDIR}/"

# 生成 load + 启动脚本
cat > "${OUTDIR}/load-and-run.sh" << 'LOADSCRIPT'
#!/usr/bin/env bash
# ── 加载镜像并启动 ShuXia ──
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

echo "加载镜像..."
docker load -i shuxia-backend-*.tar
docker load -i shuxia-frontend-*.tar

echo "启动服务..."
docker compose up -d

echo ""
echo "  前端: http://localhost:5173"
echo "  后端: http://localhost:8765"
LOADSCRIPT
chmod +x "${OUTDIR}/load-and-run.sh"

# 生成 load + 启动 .bat（Windows）
cat > "${OUTDIR}/load-and-run.bat" << 'BATSCRIPT'
@echo off
chcp 65001 >nul
echo 加载镜像...
for %%f in (shuxia-backend-*.tar) do docker load -i "%%f"
for %%f in (shuxia-frontend-*.tar) do docker load -i "%%f"
echo 启动服务...
docker compose up -d
echo.
echo   前端: http://localhost:5173
echo   后端: http://localhost:8765
pause
BATSCRIPT

# 生成 .env 模板
if [ -f "backend/.env.example" ]; then
    cp backend/.env.example "${OUTDIR}/.env.example"
elif [ -f "backend/.env" ]; then
    # 从实际 .env 生成模板（脱敏 API Key）
    sed 's/=.*/=你的密钥/' backend/.env > "${OUTDIR}/.env.example"
fi

# ── 打包 ──
cd "${OUTDIR}/.."
tar -czf "${ARCHIVE}" "docker/"
rm -rf "${OUTDIR}"

echo ""
echo "========================================"
echo "  导出完成: dist/${ARCHIVE}"
echo "  $(du -h "dist/${ARCHIVE}" | cut -f1)"
echo ""
echo "  部署步骤:"
echo "    tar -xzf ${ARCHIVE}"
echo "    bash load-and-run.sh"
echo "========================================"
