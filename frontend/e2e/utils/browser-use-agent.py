"""
browser-use 单步执行器 — "眼球"模式
Trae（大脑）逐条发令，眼球每次只执行一个原子操作→截图→回报。

用法:
  uv run python browser-use-agent.py navigate /subculture-library
  uv run python browser-use-agent.py click 新建条目
  uv run python browser-use-agent.py type 名称输入框 | 测试验收条目
  uv run python browser-use-agent.py daemon          # 交互式守护模式
"""
import asyncio
import base64
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from browser_use import Agent, BrowserProfile, ChatOpenAI
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env.vision")

BASE_URL = os.getenv("VISION_BASE_URL", "http://127.0.0.1:5173")
SDIR = PROJECT_ROOT / os.getenv("VISION_SCREENSHOTS_DIR", "frontend/debug/screenshots") / "browser-use"
SDIR.mkdir(parents=True, exist_ok=True)
VIEWPORT = {"width": 1440, "height": 900}

_screenshot_path = None


def _llm():
    return ChatOpenAI(
        model=os.getenv("VISION_MODEL_NAME", "qwen3-vl-8b-instruct"),
        base_url=os.getenv("VISION_API_BASE_URL", "http://localhost:1234/v1"),
        api_key=os.getenv("VISION_API_KEY", "lm-studio"),
        temperature=0.1,
    )


async def _save_screenshot(bs, ao, sn):
    global _screenshot_path
    if bs and hasattr(bs, "screenshot") and bs.screenshot:
        ts = datetime.now().strftime("%H%M%S")
        filename = f"step-{sn:02d}-{ts}.png"
        _screenshot_path = SDIR / filename
        with open(_screenshot_path, "wb") as f:
            f.write(base64.b64decode(bs.screenshot))


async def _run_action(task: str) -> dict:
    global _screenshot_path
    _screenshot_path = None
    agent = Agent(
        task=task, llm=_llm(), use_vision=True,
        browser_profile=BrowserProfile(headless=True, viewport=VIEWPORT),
        register_new_step_callback=_save_screenshot,
    )
    await agent.run()
    return {
        "screenshot": str(_screenshot_path) if _screenshot_path else None,
        "ok": _screenshot_path is not None,
    }


async def daemon():
    """交互式守护模式：stdin 逐条接收命令"""
    print(json.dumps({"status": "ready", "base_url": BASE_URL}))
    sys.stdout.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        cmd = parts[0].lower()

        try:
            if cmd in ("quit", "exit"):
                print(json.dumps({"status": "bye"}, ensure_ascii=False))
                break
            elif cmd in ("navigate", "n"):
                url = parts[1] if len(parts) > 1 else "/"
                full_url = url if url.startswith("http") else f"{BASE_URL}{url}"
                r = await _run_action(f"打开 {full_url} 截图")
            elif cmd in ("click", "c"):
                target = parts[1] if len(parts) > 1 else ""
                r = await _run_action(f'点击"{target}"按钮, 截图')
            elif cmd in ("type", "t"):
                args = parts[1].split("|", 1) if len(parts) > 1 else ["", ""]
                field = args[0].strip()
                text = args[1].strip() if len(args) > 1 else ""
                r = await _run_action(f'在"{field}"输入框填"{text}", 截图')
            elif cmd in ("screenshot", "s"):
                r = await _run_action("截图。")
            else:
                r = {"error": f"未知命令: {cmd}", "ok": False}
        except Exception as e:
            r = {"error": str(e), "ok": False}

        print(json.dumps(r, ensure_ascii=False))
        sys.stdout.flush()


async def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "用法: navigate|click|type|daemon"}, ensure_ascii=False))
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "daemon":
        await daemon()
        return

    try:
        if cmd in ("navigate", "n"):
            url = sys.argv[2] if len(sys.argv) > 2 else "/"
            full_url = url if url.startswith("http") else f"{BASE_URL}{url}"
            r = await _run_action(f"打开 {full_url} 截图")
        elif cmd in ("click", "c"):
            target = sys.argv[2] if len(sys.argv) > 2 else ""
            r = await _run_action(f'点击"{target}"按钮, 截图')
        elif cmd in ("type", "t"):
            field = sys.argv[2] if len(sys.argv) > 2 else ""
            text = sys.argv[3] if len(sys.argv) > 3 else ""
            r = await _run_action(f'在"{field}"输入框填"{text}", 截图')
        else:
            r = {"error": f"未知命令: {cmd}", "ok": False}
    except Exception as e:
        r = {"error": str(e), "ok": False}

    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
