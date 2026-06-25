# Checklist: 书侠 ShuXia 产品门禁

> 版本: v1.0 | 日期: 2026-06-23 | 来源: spec.md v1.1.0

---

## DOC SYNC GATE（编码前强制门禁）

- [ ] P0 文档已同步：`docs/ARCHITECTURE.md`、`docs/DECISIONS.md`
- [ ] 文档影响清单中所有 P0 项已完成
- [ ] 新模块文档骨架已创建（如需要）
- [ ] 所有子 spec 的 spec.md 状态已更新

## 业务规则检查

- [ ] BR-001: manifest.yaml 契约不变 — roundtrip 测试通过
- [ ] BR-002: 五维验证维度名禁止改 — 常量测试通过
- [ ] BR-003: 9 组术语红线改动需立项 — 代码审查确认
- [ ] BR-004: SQLite 单文件 — 无额外 DB 文件
- [ ] BR-005: DDD 四层不允许跨层依赖 — import 路径合规
- [ ] BR-006: 所有 HTTP 走 api/client.ts — 无绕过调用
- [ ] BR-007: 螺旋门禁 PASS 才进入下一阶段 — 门禁链完整
- [ ] BR-008: roundtrip 一致 — 测试通过
- [ ] BR-009: 5 轮自动修正超限 → 人工接管 — 逻辑就位
- [ ] BR-010: author_seed 不可被 AI 修改 — 保护生效

## 测试门禁

- [ ] `uv run pytest` 全部通过
- [ ] 覆盖率 > 80%，关键路径 100%
- [ ] E2E 测试通过
- [ ] 无 console.error 在 Vue 编译中

## 构建门禁

- [ ] `npm run build` 成功（前端）
- [ ] `uv run tsc --noEmit` 0 errors（如果使用）
- [ ] Docker 镜像构建成功

## 审查门禁

- [ ] code-review skill 通过
- [ ] 安全扫描无 HIGH 级别问题
- [ ] 无密钥泄露
- [ ] 无 console.log 残留

## 部署检查

- [ ] `bash bin/restart.sh` 成功
- [ ] Sidecar 进程正常启动
- [ ] `/api/health` 返回 OK
- [ ] 前端正常访问

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v1.0 | 初始创建 |
