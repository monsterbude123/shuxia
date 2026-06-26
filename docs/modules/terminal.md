# 模块: 终端 (terminal)

> 域: terminal | 层级: 前后端协同
> 创建: 2026-06-26 | 版本: v0.1
> 关联: [docs/modules/workbench-layout.md](./workbench-layout.md) | Spec L4-264

---

## 职责

提供工作台内置终端面板，通过 WebSocket 连接后端持久 shell 会话，支持实时命令收发，并在连接不可用时自动降级到本地命令模式。

---

## WebSocket 端点

| 属性 | 值 |
|------|-----|
| 端点 | `ws://localhost:8000/api/v1/terminal/ws` |
| 协议 | WebSocket（FastAPI WebSocket endpoint） |
| 鉴权 | token 通过 query param 传递（复用现有认证中间件） |
| 后端实现 | `asyncio.create_subprocess_shell` 持久 shell 会话 |
| 实现文件 | `backend/interfaces/api/v1/terminal.py` |

### 消息格式

```
前端 → 后端:  纯文本命令（如 "ls -la"）
后端 → 前端:  纯文本 stdout/stderr 输出（流式逐字符透传）
```

### 生命周期

```
WS 连接建立
  │
  ├─ 后端 token 校验 → 拒绝无效连接
  │
  ├─ 创建 subprocess shell
  │   - Windows: cmd.exe
  │   - Linux/macOS: /bin/bash
  │
  ├─ 双向 relay
  │   ├─ websocket.receive_text() → proc.stdin.write()
  │   └─ proc.stdout.readline() → websocket.send_text()
  │
  └─ WS 断开 → 进程终止（proc.kill()）
```

---

## xterm 集成

前端 `TerminalPanel.vue` 使用 xterm.js 渲染终端界面：

```
TerminalPanel.vue
  ├─ xterm.js Terminal 实例（渲染 shell 输出）
  ├─ xterm-addon-fit（自适应面板尺寸）
  ├─ WebSocket 连接管理
  │   ├─ 连接成功 → WS 模式
  │   ├─ xterm.onData() → ws.send()
  │   └─ ws.onmessage() → xterm.write()
  └─ 降级模式 fallback
      └─ child_process.exec (非持久 shell)
```

---

## 断线降级

### 降级流程

```
TerminalPanel.vue onMounted
  │
  ├─ 1. 创建 WebSocket → ws://localhost:8000/api/v1/terminal/ws?token=xxx
  │
  ├─ 2. 启动 3s 探活计时器
  │   │
  │   ├─ ws.onopen 在 3s 内触发
  │   │   └─ 清除计时器 → WS 模式（持久 shell，最佳体验）
  │   │
  │   └─ 3s 超时未连接
  │       └─ 降级本地模式
  │
  ├─ 3. 降级本地模式：
  │   ├─ 顶部黄色提示条："⚠️ 终端离线（后端未连接），仅支持本地命令"
  │   ├─ 用户输入 → child_process.exec 执行
  │   ├─ stdout/stderr → xterm.write()
  │   └─ 非持久 shell：每次命令新进程，不支持 cd/环境变量保持
  │
  └─ 4. WS 重连策略：
      ├─ WS onclose/onerror 触发
      ├─ 每 5s 重试一次
      ├─ 最多 3 次重试
      └─ 3 次仍失败 → 保持本地模式，顶部黄色提示持续显示
```

### 降级模式 UI 指示

| 模式 | 顶部提示 | 提示颜色 | xterm 可用 |
|------|---------|---------|-----------|
| WS 已连接 | 无提示 | — | ✅ 持久 shell |
| 3s 超时降级 | "⚠️ 终端离线（后端未连接），仅支持本地命令" | 黄色 | ✅ 本地命令 |
| WS 断开降级 | "⚠️ 终端离线（后端未连接），仅支持本地命令" | 黄色 | ✅ 本地命令 |
| 重连成功 | 黄色提示消失 | — | ✅ 恢复持久 shell |
| 3 次重连失败 | "⚠️ 终端离线（后端未连接），仅支持本地命令" | 黄色 | ✅ 本地命令 |

---

## 安全

| 措施 | 说明 |
|------|------|
| token 鉴权 | WebSocket 连接时 query param 携带 token，后端校验 |
| 进程超时 | 30 分钟无活动自动 kill 进程 |
| WS 断开即终止 | WebSocket 连接关闭 → 对应进程立即终止 |
| 输出 buffer 限制 | 单次命令输出最大 64KB，防止 OOM |
| 无命令注入防护 | 纯透传模式，不做命令解析/过滤（信任已认证用户） |

---

## 关联

- 工作台布局：[docs/modules/workbench-layout.md §终端](./workbench-layout.md#终端-terminal)
- 后端实现：`backend/interfaces/api/v1/terminal.py`
- 前端实现：`frontend/src/components/workbench/TerminalPanel.vue`
- Spec：L4-264 终端 WebSocket 连接完整场景

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-26 | v0.1 | Round 2 W04：新建模块文档（WS 协议、xterm 集成、断线降级、3s 探活 + 5s 重连） |
