# ── 书侠 ShuXia 前端 ──
# Node 22 + Vite dev server
# build context: shuxia/frontend/

FROM node:22-alpine

WORKDIR /app

# npm 镜像加速（避免网络超时）
RUN npm config set registry https://registry.npmmirror.com &&     apk add --no-cache curl

# ── 依赖层缓存（package.json 不变则跳过）──
COPY package.json package-lock.json ./
RUN npm install

# ── 源码 ──
COPY . .

EXPOSE 5173

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -sf http://localhost:5173 || exit 1

CMD ["npx", "vite", "--host", "0.0.0.0", "--port", "5173", "--strictPort"]
