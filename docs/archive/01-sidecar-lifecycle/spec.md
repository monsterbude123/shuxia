---
AIGC: {"Label":"1","ContentProducer":"001191110108MA01KP2T5U00000","ProduceID":"5f3ba80c2bd5455d6ff8ff5a8d2ef7be","ReservedCode1":"","ContentPropagator":"001191110108MA01KP2T5U00000","PropagateID":"5f3ba80c2bd5455d6ff8ff5a8d2ef7be","ReservedCode2":""}
---

# Spec: Tauri Sidecar 生命周期管理

**版本**：v0.1
**状态**：部分实现
**痛点优先级**：P0

---

## 目标

Python FastAPI sidecar 的启动/健康检查/崩溃恢复/优雅退出全部可控，99% 场景下用户无感知。

## 非目标

- 不做 sidecar 远程更新（0.4.0）
- 不做多实例
- 不做性能监控仪表盘

## 当前完成情况

**已落地：**
- sidecar 基础启动/退出：`src-tauri/src/main.rs`
- 后端 `/api/health` 返回 `{"status": "ok", "version": "0.2.0"}`
- 架构文档：`docs/architecture.md §8`

**已知问题：**
- Tauri 窗口关闭时 sidecar 可能残留（python 进程）
- 后端启动慢（3-5 秒冷启动）期间前端无反馈
- 后端崩溃后前端持续 502，无自动重启
- 端口 8765 被占用时无降级策略

**待补：**
- [ ] sidecar 健康检查轮询（前端 + Tauri 侧双通道）
- [ ] 崩溃自动重启（≤ 3 次/小时，超限弹窗）
- [ ] 端口冲突自动降级（8765→8766→8767）
- [ ] 优雅退出（SIGTERM → 等 5s → SIGKILL）
- [ ] 后端 SIGTERM 信号处理（关闭 DB 后退出）
- [ ] 日志按天滚动（7 天保留）
- [ ] 前端 sidecar 状态展示（启动中/运行中/重连中/已崩溃）
- [ ] 三平台不残留进程

## 后续计划

1. 新建 `src-tauri/src/sidecar.rs` 封装 SidecarManager
2. 实现健康检查双通道轮询
3. 实现崩溃恢复 + 速率限制
4. 实现优雅退出（SIGTERM → SIGKILL）
5. 前端状态条组件

## 影响范围

- `src-tauri/src/main.rs`
- `src-tauri/Cargo.toml`
- `backend/main.py`
- 前端 `App.vue` + `SettingsView.vue`

---
*AI生成*
