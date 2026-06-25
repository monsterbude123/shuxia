"""
browser-use 亚文化管理模块全面验收
覆盖：亚文化库 → 新建条目 → 包提取 → 分类标签 → 包浏览器 → 包详情 → 导入页面
"""
import asyncio
import base64
import json
import os
from datetime import datetime
from pathlib import Path

from browser_use import Agent, BrowserProfile, ChatOpenAI
from dotenv import load_dotenv

PROJECT_ROOT = Path(r"D:\workspace\ai-dev\shuxia")
load_dotenv(PROJECT_ROOT / ".env.vision")

BASE_URL = "http://127.0.0.1:5173"
SCREENSHOTS_DIR = PROJECT_ROOT / "frontend/debug/screenshots/browser-use/subculture"
REPORT_DIR = PROJECT_ROOT / "frontend/debug/reports/browser-use"

TASK = f"""你正在对 ShuXia 小说创作引擎的"亚文化管理"模块进行全面的 UI/UX 验收审计。按顺序执行以下操作，每步完成必须截图。

步骤1: 导航到 {BASE_URL}/subculture-library，等待页面完全加载。截图并描述：
  - 页面标题是否显示"亚文化库"
  - 是否看到5个分类标签：术语/梗/风格/参考作品/圈层偏好
  - "从亚文化包提取"和"新建条目"按钮是否可见
  - 页面整体布局是否合理

步骤2: 点击"新建条目"按钮，等待弹窗出现。截图并描述：
  - 弹窗标题
  - 可见的表单控件（类型下拉框、名称输入框、entries列表、"添加条目"按钮、"标签"输入、"取消"和"保存"按钮）
  - 在名称输入框输入"测试验收条目2025"
  - 点击"取消"关闭弹窗（不要保存）

步骤3: 点击"从亚文化包提取"按钮。截图并描述：
  - 弹窗界面内容
  - 是否显示包列表或空态
  - 点击"取消"关闭弹窗

步骤4: 点击"术语"分类标签，截图描述该标签下的数据列表或空态

步骤5: 点击"梗"分类标签，截图描述

步骤6: 导航到 {BASE_URL}/writing/packages，等待加载。截图并描述：
  - 页面标题
  - 包选择下拉框和"导入亚文化包"按钮
  - 下拉框中是否有可用包

步骤7: 如果下拉框中有可用包，点击选择第一个包。截图描述包详情页面显示的内容

步骤8: 如果页面有关系图入口，点击进入关系图视图，截图描述

步骤9: 导航到 {BASE_URL}/import，等待加载。截图描述：
  - 页面标题和导入说明
  - 上传区域和格式说明

步骤10: 总结审计结果，按以下维度列出问题：
  - 按钮缺失或文字截断
  - 空态缺少引导文案
  - 布局偏移或对齐问题
  - 弹窗交互流畅度
"""


async def save_screenshot(browser_state, agent_output, step_num):
    """每步回调：保存截图"""
    if browser_state and hasattr(browser_state, "screenshot") and browser_state.screenshot:
        ts = datetime.now().strftime("%H%M%S")
        filename = f"subculture-step-{step_num:02d}-{ts}.png"
        filepath = SCREENSHOTS_DIR / filename
        with open(filepath, "wb") as f:
            f.write(base64.b64decode(browser_state.screenshot))
        print(f"  📷 {filename}")


async def main():
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # 清空旧截图
    for f in SCREENSHOTS_DIR.glob("*.png"):
        f.unlink()

    config = {
        "api_base_url": os.getenv("VISION_API_BASE_URL", "http://localhost:1234/v1"),
        "model_name": os.getenv("VISION_MODEL_NAME", "qwen3-vl-8b-instruct"),
        "api_key": os.getenv("VISION_API_KEY", "lm-studio"),
    }
    print(f"📋 配置: {config['api_base_url']} | {config['model_name']}")
    print("🚀 启动亚文化管理全面验收 (10 步)...")

    llm = ChatOpenAI(
        model=config["model_name"],
        base_url=config["api_base_url"],
        api_key=config["api_key"],
    )

    agent = Agent(
        task=TASK,
        llm=llm,
        use_vision=True,
        browser_profile=BrowserProfile(headless=True),
        register_new_step_callback=save_screenshot,
        max_failures=3,
    )

    try:
        history = await agent.run()
        result = history.final_result()
        print(f"\n✅ Agent 执行完成")
        print(f"   结果摘要: {str(result)[:300]}")
    except Exception as e:
        print(f"\n❌ 失败: {e}")
        result = str(e)

    screenshots = sorted(SCREENSHOTS_DIR.glob("*.png"))
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    report = {
        "timestamp": datetime.now().isoformat(),
        "module": "subculture-management",
        "task_summary": "亚文化管理全模块 UI/UX 验收（10步）",
        "result": str(result)[:1000],
        "screenshots": [s.name for s in screenshots],
        "screenshot_count": len(screenshots),
    }
    report_path = REPORT_DIR / f"browser-use-subculture-{ts}.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n📊 截图: {len(screenshots)} 张")
    for s in screenshots:
        print(f"   {s.name}")
    print(f"📄 报告: {report_path}")


if __name__ == "__main__":
    asyncio.run(main())
