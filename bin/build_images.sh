#!/usr/bin/env bash
# ── 书侠 ShuXia — 构建 Docker 镜像 ──
# 用法: bash bin/build_images.sh [tag]
#   tag 默认: latest，示例: bash bin/build_images.sh v0.3.0

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

TAG="${1:-latest}"
DATE_TAG="$(date +%Y%m%d)"

echo "========================================"
echo "  书侠 ShuXia — 构建镜像"
echo "  标签: ${TAG} / ${DATE_TAG}"
echo "========================================"

# ── 后端 ──
echo ""
echo "[1/2] 构建后端镜像..."
docker build \
  -f Dockerfile.backend \
  -t shuxia-backend:${TAG} \
  -t shuxia-backend:${DATE_TAG} \
  .

# ── 前端 ──
echo ""
echo "[2/2] 构建前端镜像..."
docker build \
  -f frontend/Dockerfile \
  -t shuxia-frontend:${TAG} \
  -t shuxia-frontend:${DATE_TAG} \
  ./frontend

echo ""
echo "========================================"
echo "  构建完成"
echo "========================================"
docker images --filter "reference=shuxia-*" --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}\t{{.CreatedAt}}"
