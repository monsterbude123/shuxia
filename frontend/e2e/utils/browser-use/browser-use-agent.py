"""
browser-use 驱动的智能验收 Agent
使用项目已有的 Qwen3-VL-8B-Instruct (OpenAI 兼容协议)

前置条件:
  1. 前后端服务运行中: powershell -File bin/start.ps1 status
  2. .env.vision 已配置 (Qwen3-VL-8B-Instruct)
  3. Playwright chromium 已安装: uv run playwright install chromium

用法:
  # 执行预定义的 walkthrough 7 步验收
  uv run python frontend/e2e/utils/browser-use-agent.py --walkthrough

  # 自定义验收任务
  uv run python frontend/e2e/utils/browser-use-agent.py "打开工作台，点击智能体标签"

  # headless 模式（不看浏览器窗口）
  uv run python frontend/e2e/utils/browser-use-agent.py --walkthrough --headless
"""
import asyncio
import os
import sys
import json
from datetime import datetime
from pathlib import Path

from browser_use import Agent, Browser, BrowserProfile, ChatOpenAI
from dotenv import load_dotenv

# ═══════════════════════════════════════
# 路径与配置
# ═══════════════════════════════════════

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # frontend/e2e/utils/ → 项目根
SCREENSHOTS_DIR = PROJECT_ROOT / "frontend/debug/screenshots/browser-use"
REPORT_DIR = PROJECT_ROOT / "frontend/debug/reports/browser-use"
ENV_PATH = PROJECT_ROOT / ".env.vision"

BASE_URL = "http://127.0.0.1:5173"

# ═══════════════════════════════════════
# 预定义验收场景
# ═══════════════════════════════════════

WALKTHROUGH_TASK = f"""
你正在验收 ShuXia 小说创作引擎的前端页面。基准 URL: {BASE_URL}

按顺序执行以下 7 个步骤，每步完成后截图:

步骤1: 导航到 {BASE_URL}/workbench-unified，等待页面加载完成
步骤2: 点击页面上文字为"智能体"的按钮
步骤3: 点击"+ 新任务"按钮，等待弹窗出现
步骤4: 在弹窗的输入框中填写:
  - 任务名称: "检查第一章伏笔"
  - 描述: "扫描第一章所有已埋伏笔，检查是否有断裂引用"
  然后点击"确定"按钮提交
步骤5: 点击"编辑器"按钮
步骤6: 点击"代码"按钮
步骤7: 点击底部面板中的"终端"标签

重要规则:
- 每次操作前等待页面完全加载
- 如果按钮没找到，尝试滚动页面后再找
- 连续的相似操作需要重复（如步骤4需要填2个字段）
- 所有步骤完成后报告结果
"""

# ═══════════════════════════════════════
# 配置加载
# ═══════════════════════════════════════

def load_vision_config():
    """从 .env.vision 加载 VL 模型配置"""
    if not ENV_PATH.exists():
        print(f"❌ 未找到配置文件: {ENV_PATH}")
        sys.exit(1)

    load_dotenv(ENV_PATH)

    config = {
        "api_base_url": os.getenv("VISION_API_BASE_URL", "http://localhost:1234/v1"),
        "model_name": os.getenv("VISION_MODEL_NAME", "qwen3-vl-8b-instruct"),
        "api_key": os.getenv("VISION_API_KEY", "lm-studio"),
        "timeout": int(os.getenv("VISION_REQUEST_TIMEOUT", "60000")),
    }

    print(f"📋 配置: {config['api_base_url']} | 模型: {config['model_name']}")
    return config


# ═══════════════════════════════════════
# 回调 — 每步保存截图
# ═══════════════════════════════════════

screenshot_counter = 0


async def save_screenshot_callback(browser_state, agent_output, step_num):
    """每步操作后保存截图"""
    global screenshot_counter
    screenshot_counter = step_num

    if browser_state and hasattr(browser_state, 'screenshot') and browser_state.screenshot:
        ts = datetime.now().strftime("%H%M%S")
        filename = f"step-{step_num:02d}-{ts}.png"
        filepath = SCREENSHOTS_DIR / filename
        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

        # browser_state.screenshot 是 base64 字符串
        import base64
        screenshot_data = browser_state.screenshot
        if screenshot_data:
            with open(filepath, "wb") as f:
                f.write(base64.b64decode(screenshot_data))
            print(f"  📷 {filename}")


# ═══════════════════════════════════════
# 核心 — 运行验收任务
# ═══════════════════════════════════════

async def run_acceptance(task: str, headless: bool = False):
    """执行自然语言验收任务"""
    config = load_vision_config()
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # 清空之前该目录的截图
    for f in SCREENSHOTS_DIR.glob("*.png"):
        f.unlink()

    llm = ChatOpenAI(
        model=config["model_name"],
        base_url=config["api_base_url"],
        api_key=config["api_key"],
    )

    print(f"\n🚀 启动 browser-use Agent (headless={headless})")
    print(f"📝 任务: {task[:120]}...")

    agent = Agent(
        task=task,
        llm=llm,
        use_vision=True,
        browser_profile=BrowserProfile(
            headless=headless,
        ),
        register_new_step_callback=save_screenshot_callback,
        max_failures=3,
    )

    try:
        history = await agent.run()
        result = history.final_result()
        print(f"\n✅ Agent 执行完成")
        print(f"   结果: {result}")
    except Exception as e:
        print(f"\n❌ Agent 执行失败: {e}")
        result = str(e)

    # 保存报告
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    report_path = REPORT_DIR / f"browser-use-report-{ts}.json"

    screenshots = sorted(SCREENSHOTS_DIR.glob("*.png"))
    report = {
        "timestamp": datetime.now().isoformat(),
        "task": task,
        "result": result,
        "screenshots": [s.name for s in screenshots],
        "screenshot_count": len(screenshots),
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n📊 截图产出: {len(screenshots)} 张")
    for s in screenshots:
        print(f"   {s.name}")
    print(f"📄 报告: {report_path}")

    return report


# ═══════════════════════════════════════
# CLI 入口
# ═══════════════════════════════════════

def parse_args():
    args = sys.argv[1:]
    opts = {
        "task": None,
        "headless": False,
        "walkthrough": False,
    }

    for i, arg in enumerate(args):
        if arg == "--walkthrough":
            opts["walkthrough"] = True
        elif arg == "--headless":
            opts["headless"] = True
        elif not arg.startswith("--") and opts["task"] is None:
            opts["task"] = arg

    return opts


async def main():
    opts = parse_args()

    if opts["walkthrough"]:
        task = WALKTHROUGH_TASK
    elif opts["task"]:
        task = opts["task"]
    else:
        print("用法:")
        print("  uv run python frontend/e2e/utils/browser-use-agent.py --walkthrough")
        print('  uv run python frontend/e2e/utils/browser-use-agent.py "打开工作台，点击智能体"')
        print("  uv run python frontend/e2e/utils/browser-use-agent.py --walkthrough --headless")
        sys.exit(1)

    report = await run_acceptance(task, headless=opts["headless"])

    screenshot_count = report.get("screenshot_count", 0)
    if screenshot_count == 0:
        print("\n⚠️ 未产出截图，验收未完成")
        sys.exit(1)

    print(f"\n✅ 验收任务结束 — 产出 {screenshot_count} 张截图")


if __name__ == "__main__":
    asyncio.run(main())
