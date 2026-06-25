# Tasks: 导入导出往返一致性与安全加固

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1
> 状态: 部分实现 → 加固中

---

## 任务分解

### 阶段一：往返一致性测试

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| I1.1 | 🔴RED roundtrip 测试用例 | `tests/test_roundtrip.py` | 🔴 | 导入→导出→再导入，元数据+文档完全一致 |
| I1.2 | 🟢GREEN import_time 字段导出排除 | `backend/subculture/services/export_service.py` | 🟢 | 内部字段不进入导出 ZIP |
| I1.3 | 🟢GREEN ZIP 文件顺序稳定 | `backend/subculture/services/export_service.py` | 🟢 | 按字母序排序 |
| I1.4 | 🟢GREEN roundtrip 自动化测试 CI 集成 | `tests/test_roundtrip.py` | 🟢 | 多种 PlotPilot 兼容包验证 |

### 阶段二：安全加固补充

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| I2.1 | 🔴RED 安全边界测试 | `tests/test_import_security.py` | 🔴 | 软链接/加密/嵌套 ZIP |
| I2.2 | 🟢GREEN 软链接/硬链接跳过 + warning | `backend/subculture/services/import_service.py` | 🟢 | 跳过并记录 warning |
| I2.3 | 🟢GREEN 加密 ZIP 拒绝 | `backend/subculture/services/import_service.py` | 🟢 | 检测加密标志 |
| I2.4 | 🟢GREEN 嵌套 ZIP 拒绝 | `backend/subculture/services/import_service.py` | 🟢 | 递归检测 |
| I2.5 | 🟢GREEN 导入中断清理半成品 | `backend/subculture/services/import_service.py` | 🟢 | try/finally 清理临时目录 |

### 阶段三：前端增强

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| I3.1 | 🟢GREEN 前端展示导入错误 details | `frontend/src/components/ImportDialog.vue` | 🟢 | warning 列表 + details 展开 |

---

## 依赖顺序

```
I1.1 → I1.2 → I1.3 → I1.4
                    ↓
I2.1 → I2.2 → I2.3 → I2.4 → I2.5
                              ↓
                        I3.1
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 spec.md 提取任务 |
