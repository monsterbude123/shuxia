# Checklist: Tauri Sidecar 生命周期管理

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/ARCHITECTURE.md` §8 已更新 sidecar 生命周期内容
- [ ] `src-tauri/src/sidecar.rs` 设计文档已记录

## 实现检查

### 启动与退出
- [ ] sidecar 健康检查轮询（前端 + Tauri 侧双通道）
- [ ] 崩溃自动重启（≤ 3 次/小时，超限弹窗）
- [ ] 端口冲突自动降级（8765→8766→8767）
- [ ] 优雅退出（SIGTERM → 等 5s → SIGKILL）
- [ ] 后端 SIGTERM 信号处理（关闭 DB 后退出）
- [ ] 日志按天滚动（7 天保留）
- [ ] 前端 sidecar 状态展示（启动中/运行中/重连中/已崩溃）
- [ ] 三平台不残留进程

### 异常场景
- [ ] 后端启动慢（3-5s）时前端有 loading 反馈
- [ ] 后端崩溃后前端 502 → 自动重连
- [ ] 端口被占用时自动降级
- [ ] 窗口关闭时 sidecar 进程会被终止

## 测试门禁

- [ ] `uv run pytest tests/test_sidecar.py` 通过
- [ ] Manual 测试：杀死 python 进程 → 自动重启
- [ ] Manual 测试：占用 8765 端口 → 自动降级
- [ ] Manual 测试：关闭窗口 → sidecar 退出

## 审查门禁

- [ ] Rust 代码无 unsafe 块
- [ ] 信号处理平台兼容（Windows/Mac/Linux）
- [ ] 日志文件大小可控

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
