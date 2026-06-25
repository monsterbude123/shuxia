"""分段验收: 亚文化库提取弹窗 + 包浏览器 + 导入页面"""
import asyncio, base64, os
from datetime import datetime
from pathlib import Path
from browser_use import Agent, BrowserProfile, ChatOpenAI
from dotenv import load_dotenv

PROJECT_ROOT = Path(r"D:\workspace\ai-dev\shuxia")
load_dotenv(PROJECT_ROOT / ".env.vision")
SDIR = PROJECT_ROOT / "frontend/debug/screenshots/browser-use/subculture"
SDIR.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:5173"

TASK = f"""从 {BASE}/subculture-library 开始执行:
1. 点击"从亚文化包提取"按钮，等待弹窗。截图描述弹窗内容（是否显示包列表还是空态）
2. 点击弹窗的"取消"按钮关闭
3. 导航到 {BASE}/writing/packages，截图描述页面：标题、包选择下拉框、导入按钮
4. 如果下拉框有包，点击下拉框选择一个包
5. 如果看到关系图入口，点击它，截图描述
6. 导航到 {BASE}/import，截图描述导入页面
7. 总结发现的UI问题"""

async def cb(bs, ao, sn):
    if bs and hasattr(bs,"screenshot") and bs.screenshot:
        ts = datetime.now().strftime("%H%M%S")
        fp = SDIR / f"packages-step-{sn:02d}-{ts}.png"
        with open(fp,"wb") as f: f.write(base64.b64decode(bs.screenshot))
        print(f"  📷 {fp.name}")

async def main():
    llm = ChatOpenAI(
        model=os.getenv("VISION_MODEL_NAME","qwen3-vl-8b-instruct"),
        base_url=os.getenv("VISION_API_BASE_URL","http://localhost:1234/v1"),
        api_key=os.getenv("VISION_API_KEY","lm-studio"),
    )
    print("🚀 分段: 提取弹窗 + 包浏览器 + 导入")
    agent = Agent(task=TASK, llm=llm, use_vision=True,
                  browser_profile=BrowserProfile(headless=True),
                  register_new_step_callback=cb, max_failures=3)
    h = await agent.run()
    r = h.final_result()
    print(f"\n✅ 包模块验收完成: {str(r)[:300]}")
    ss = sorted(SDIR.glob("packages-step-*.png"))
    print(f"📊 新增截图: {len(ss)} 张")
    for s in ss: print(f"   {s.name}")

asyncio.run(main())
