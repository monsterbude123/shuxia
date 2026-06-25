# UX 专项规范

> **版本**: 1.0.0
> **状态**: approved
> **创建**: 2026-06-23
> **依赖**: MASTER.md §1–§10

---

## 1. 加载态（Loading States）

### 1.1 骨架屏 vs 旋转器

| 场景 | 使用 | 说明 |
|------|------|------|
| 页面初始加载 | 骨架屏（Skeleton） | 占位布局预览，减少感知等待 |
| 卡片列表加载 | 骨架屏 | 卡片形状占位 + shimmer |
| 图表加载 | 骨架屏 | 图表轮廓 + 坐标轴虚线 |
| 按钮操作中 | 内联旋转器 | 按钮内图标替换为 spin |
| 下拉刷新 | 内联旋转器 | 顶部下拉指示器 |
| SSE 连接中 | 脉冲圆点 | 连线状态指示灯 |
| 搜索结果 | 骨架屏 | 结果列表骨架 |

### 1.2 骨架屏规范

- 使用柔和的 shimmer 动画（opacity 0.3 → 0.1 → 0.3）
- 形状匹配真实内容的宽高比
- 不显示在已加载区域
- 超时 10s 未加载完成 → 显示错误提示

### 1.3 禁止

- ❌ 全屏空白等待
- ❌ 全屏旋转器遮罩（除全局初始化）
- ❌ "加载中..."纯文字无动画

---

## 2. Z-Index 管理

### 2.1 分层系统

| 层级 | z-index | 组件 |
|------|---------|------|
| 页面内容 | 0 | 默认文档流 |
| 下拉层 | 10 | Select 弹出、Dropdown、Popover |
| 对话框层 | 20 | Dialog、Drawer、Modal |
| 命令面板层 | 30 | CommandPalette（Ctrl+K） |
| 通知层 | 50 | Toast、Notification |
| 全局遮罩 | 100 | 全屏 Loading 遮罩 |

### 2.2 管理规则

1. **同一层级用文档流**：同级组件不手动 z-index，靠 DOM 顺序
2. **跨层级显式声明**：如 Drawer 内嵌 Dialog，内层 Dialog = 21
3. **禁止魔法数字**：不出现 `z-index: 999` / `9999`
4. **嵌套弹窗**：子窗口 = 父窗口 z-index + 1

### 2.3 CSS 变量

```css
--shuxia-z-dropdown: 10;
--shuxia-z-dialog: 20;
--shuxia-z-command: 30;
--shuxia-z-notification: 50;
--shuxia-z-overlay: 100;
```

---

## 3. 动画规范

### 3.1 许可动画清单

| 动画 | 时长 | 缓动 | 触发 |
|------|------|------|------|
| `page-fade` | 150ms | ease | 路由切换 |
| `panel-slide` | 200ms | ease-in-out | 面板展开/折叠 |
| `dialog-scale` | 300ms | ease-out | 对话框入场 |
| `toast-slide` | 250ms | ease-out | 通知进入/退出 |
| `typewriter` | — | 逐字延迟 30ms | SSE 流式正文 |
| `pulse-glow` | 1.5s | ease-in-out, infinite | 状态指示灯 |
| `shimmer` | 2s | linear, infinite | 骨架屏加载 |

### 3.2 连续动画限制

**唯一允许的连续动画：**
- `pulse-glow`：状态指示灯（`animation: pulse-glow 1.5s ease-in-out infinite`）
- `shimmer`：骨架屏加载动画
- `typewriter`：SSE 流式打字（有限次）

**所有其他场景禁止无限循环动画。**

### 3.3 CSS 实现

```css
/* 骨架屏 shimmer */
@keyframes shimmer {
  0% { background-position: -200% 0; }
  100% { background-position: 200% 0; }
}
.skeleton {
  background: linear-gradient(90deg, var(--shuxia-bg-elevated) 25%, var(--shuxia-bg-surface) 50%, var(--shuxia-bg-elevated) 75%);
  background-size: 200% 100%;
  animation: shimmer 2s linear infinite;
}

/* 脉冲指示灯 */
@keyframes pulse-glow {
  0%, 100% { opacity: 1; box-shadow: 0 0 4px currentColor; }
  50% { opacity: 0.5; box-shadow: 0 0 10px currentColor; }
}
```

---

## 4. 焦点管理

### 4.1 可见焦点环

所有可交互元素在键盘导航时必须显示可见焦点环：

```css
:focus-visible {
  outline: 2px solid var(--shuxia-accent);
  outline-offset: 2px;
}
```

### 4.2 键盘导航优先级

| 区域 | 优先级 | 快捷键 |
|------|--------|--------|
| 命令面板 | P0 | `Ctrl+K` |
| 全局搜索 | P0 | `Ctrl+Shift+F` |
| Tab 切换 | P1 | `Tab` / `Shift+Tab` |
| 菜单导航 | P1 | `↑` `↓` `Enter` `Esc` |
| 树导航 | P1 | `↑` `↓` `→` `←` `Enter` |
| 面包屑跳转 | P2 | 鼠标优先 |

### 4.3 焦点陷阱

- 对话框/命令面板打开时，焦点锁定在组件内
- 按 `Esc` 关闭并恢复之前焦点
- Tab 循环不过界

### 4.4 焦点顺序

- 遵循视觉顺序（左上→右下）
- 使用 `tabindex="0"` 将自定义组件加入自然顺序
- 使用 `tabindex="-1"` 禁用非关键元素

---

## 5. 减小动画偏好

### 5.1 prefers-reduced-motion

用户系统设置了“减少动画”时，必须尊重该偏好：

```css
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

### 5.2 特殊处理

| 场景 | 默认行为 | reduced-motion 行为 |
|------|---------|-------------------|
| SSE 打字动画 | 逐字延迟 | 直接全部展示 |
| 脉冲指示灯 | 闪烁 | 静态常亮 |
| 骨架屏 shimmer | 动画 | 静态占位 |
| 对话框入场 | 缩放淡入 | 直接显示 |
| 页面过渡 | fade 150ms | 直接切换 |

---

## 6. 懒加载策略

### 6.1 路由懒加载

所有视图组件使用动态导入：

```
/home          → () => import('../views/HomeView.vue')
/packages/:id  → () => import('../views/PackageDetailView.vue')
/writing/*     → () => import('../views/writing/WritingWorkspaceView.vue')
...
```

路由级别的懒加载确保首屏只加载当前视图的代码。

### 6.2 虚拟滚动

| 场景 | 阈值 | 库 |
|------|------|-----|
| 目录树子节点 | > 50 项 | Naive UI Tree（已内置） |
| 文档列表 | > 100 项 | `vue-virtual-scroller` |
| 对话历史 | > 50 条 | `vue-virtual-scroller` |
| 角色列表 | > 100 个 | 虚拟滚动 |
| 伏笔列表 | > 100 条 | 虚拟滚动 |

### 6.3 图表数据采样

- 力导向图节点 > 200 → 显示 / 采样策略见 chart-guidelines.md
- 时间轴数据点 > 500 → 按时间窗口聚合

### 6.4 图片/图标

- Lucide 图标按需导入，不全局注册
- 不使用大尺寸位图作为图标
- Favicon 用 SVG

---

## 7. 错误处理 UX

### 7.1 错误分级

| 级别 | 展示方式 | 示例 |
|------|---------|------|
| 内联错误 | 输入框下方红色文字 | 验证失败 |
| Toast 提示 | 右上角 3s 自动消失 | 保存成功/失败 |
| Notification | 右上角可关闭 | 导入完成 |
| 状态栏 | BottomBar 文本 | AI 连接断开 |
| 全屏错误 | 占位页 + 重试按钮 | 页面崩溃 |

### 7.2 错误文案规范

- ✅ "无法加载世界观数据，请检查后端服务是否运行"
- ❌ "Error: Network request failed"
- ✅ "保存失败，请稍后重试"
- ❌ "500 Internal Server Error"

---

## 8. 空态规范

### 8.1 空态组件

所有列表、表格、图表区域在无数据时必须显示空态占位：

- 使用 `n-empty` 组件
- 描述文字说明当前无数据的原因
- 如有可行操作，提供行动按钮（如"创建第一个作品"）

### 8.2 空态文案示例

| 场景 | 文案 |
|------|------|
| 无作品 | "还没有作品，点击右上角创建" |
| 无导入包 | "尚未导入亚文化包，拖拽 .zip 文件到此处" |
| 无角色 | "该分卷暂无角色分配，请在角色分配矩阵中添加" |
| 无伏笔 | "暂无伏笔记录，章节规划时会自动播种" |
| 无审计结果 | "尚未运行全局审计" |
| 无对话 | "暂无对话记录" |

---

## 9. 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | 1.0.0 | 初始创建 UX 专项规范 |
