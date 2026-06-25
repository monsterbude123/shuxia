"""分段验收: 亚文化库标签切换"""
import asyncio, base64, json, os
from datetime import datetime
from pathlib import Path
from browser_use import Agent, BrowserProfile, ChatOpenAI
from dotenv import load_dotenv

PROJECT_ROOT = Path(r"D:\workspace\ai-dev\shuxia")
load_dotenv(PROJECT_ROOT / ".env.vision")
SDIR = PROJECT_ROOT / "frontend/debug/screenshots/browser-use/subculture"
SDIR.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:5173"

TASK = f"""导航到 {BASE}/subculture-library 并依次执行:
1. 等待加载完成，确认看到5个标签（术语/梗/风格/参考作品/圈层偏好）
2. 点击"术语"标签，截图并描述术语列表内容或空态文案
3. 点击"梗"标签，截图并描述
4. 点击"风格"标签，截图并描述
5. 点击"参考作品"标签，截图并描述
6. 点击"圈层偏好"标签，截图并描述
7. 总结每个标签下的数据状态（有数据/空态/报错）"""

async def cb(bs, ao, sn):
    if bs and hasattr(bs,"screenshot") and bs.screenshot:
        ts = datetime.now().strftime("%H%M%S")
        fp = SDIR / f"tabs-step-{sn:02d}-{ts}.png"
        with open(fp,"wb") as f: f.write(base64.b64decode(bs.screenshot))
        print(f"  📷 {fp.name}")

async def main():
    llm = ChatOpenAI(
        model=os.getenv("VISION_MODEL_NAME","qwen3-vl-8b-instruct"),
        base_url=os.getenv("VISION_API_BASE_URL","http://localhost:1234/v1"),
        api_key=os.getenv("VISION_API_KEY","lm-studio"),
    )
    print("🚀 分段: 标签切换验收")
    agent = Agent(task=TASK, llm=llm, use_vision=True,
                  browser_profile=BrowserProfile(headless=True),
                  register_new_step_callback=cb, max_failures=3)
    h = await agent.run()
    r = h.final_result()
    print(f"\n✅ 标签切换完成: {str(r)[:300]}")
    ss = sorted(SDIR.glob("tabs-step-*.png"))
    print(f"📊 新增截图: {len(ss)} 张")
    for s in ss: print(f"   {s.name}")

asyncio.run(main())
