# Tasks: Tauri Sidecar 生命周期管理

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1
> 状态: 部分实现 → 完善中

---

## 任务分解

### 阶段一：SidecarManager 封装

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| S1.1 | 🔴RED sidecar 生命周期测试 | `tests/test_sidecar.py` | 🔴 | 启动/健康检查/退出 |
| S1.2 | 🟢GREEN SidecarManager 模块 | `src-tauri/src/sidecar.rs` | 🟢 | 封装启动/停止/监控 |
| S1.3 | 🟢GREEN 优雅退出 (SIGTERM → 等5s → SIGKILL) | `src-tauri/src/sidecar.rs` | 🟢 | 先发 SIGTERM |

### 阶段二：健康检查与恢复

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| S2.1 | 🟢GREEN 健康检查双通道轮询 | `src-tauri/src/sidecar.rs` + `frontend/src/` | 🟢 | Tauri + 前端双通道 |
| S2.2 | 🟢GREEN 崩溃自动重启 (≤3次/小时) | `src-tauri/src/sidecar.rs` | 🟢 | 速率限制 + 超限弹窗 |
| S2.3 | 🟢GREEN 后端 SIGTERM 信号处理 | `backend/main.py` | 🟢 | 收到信号先关闭 DB 再退出 |
| S2.4 | 🟢GREEN 端口冲突自动降级 | `src-tauri/src/sidecar.rs` | 🟢 | 8765→8766→8767 |

### 阶段三：前端状态展示

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| S3.1 | 🟢GREEN 前端 sidecar 状态条 | `frontend/src/App.vue` | 🟢 | 启动中/运行中/重连中/已崩溃 |
| S3.2 | 🟢GREEN 后端启动慢时的前端 loading | `frontend/src/App.vue` | 🟢 | 轮询显示后端状态 |
| S3.3 | 🟢GREEN 日志按天滚动 (7天保留) | `backend/main.py` | 🟢 | Python logging TimedRotatingFileHandler |
| S3.4 | 🟢GREEN 三平台进程不残留 | `src-tauri/src/main.rs` | 🟢 | 窗口关闭保证 sidecar 退出 |

---

## 依赖顺序

```
S1.1 → S1.2 → S1.3
              ↓
S2.1 → S2.2 → S2.3 → S2.4
                    ↓
              S3.1 → S3.2 → S3.3 → S3.4
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 spec.md 提取任务 |
