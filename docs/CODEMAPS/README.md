# CODEMAPS — 代码架构地图

> 版本: v0.1 | 日期: 2026-06-23
> 用途: 快速定位代码模块，理解模块间依赖关系

---

## 目录

| 文件 | 覆盖范围 | 说明 |
|------|---------|------|
| [backend-overview.md](backend-overview.md) | `backend/` | 后端 DDD 四层架构 + 模块依赖 |
| [frontend-overview.md](frontend-overview.md) | `frontend/src/` | 前端组件树 + 路由 + 数据流 |
| [subculture.md](subculture.md) | 亚文化域前后端 | 亚文化域组件依赖 + API 端点清单 + 测试文件清单（v0.9） |

## 全局依赖图

```
frontend (Vue 3 + TS)
  │  HTTP via api/client.ts
  ▼
backend FastAPI (sidecar)
  ├── interfaces/api/v1/        ← 路由层
  ├── subculture/routers/       ← 亚文化域路由
  ├── subculture/services/      ← 领域服务
  ├── engine/graph/             ← LangGraph 写作引擎
  ├── infrastructure/ai/        ← LLM Provider + CPMS
  └── infrastructure/persistence/ ← SQLite DDL
```

## 数据流

```
用户操作 → Vue Component → Pinia Store → api/client.ts
  → FastAPI Router → Domain Service → SQLite / ChromaDB
  → Response → Pinia Store → Vue Component
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-26 | v0.2 | 新增 subculture.md（亚文化域组件依赖 + API 端点清单 + 测试文件清单）|
| 2026-06-23 | v0.1 | 初始创建 |
