"""终端 WebSocket 端点 — 透传 shell 命令输入/输出

设计决策 D1：WebSocket 透传，asyncio.create_subprocess_shell + 持久 shell。
每次命令启动新子进程（非交互式），stdout/stderr 逐行回传前端。
"""

import asyncio
import logging
import os
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

logger = logging.getLogger("shuxia.terminal")

router = APIRouter(prefix="/api/v1", tags=["terminal"])

# 简单 token 鉴权：环境变量 SHUXIA_TERMINAL_TOKEN 设置后校验；
# 未设置时接受任意 token（开发便利）
_TERMINAL_TOKEN = os.environ.get("SHUXIA_TERMINAL_TOKEN", "")


def _verify_token(token: str) -> bool:
    if not _TERMINAL_TOKEN:
        return bool(token.strip())  # 开发模式：只要有 token 就通过
    return token == _TERMINAL_TOKEN


@router.websocket("/terminal/ws")
async def terminal_ws(websocket: WebSocket, token: str = Query(...)):
    """WebSocket 终端端点

    接收前端发送的命令字符串，通过 asyncio.create_subprocess_shell 执行，
    将 stdout/stderr 逐行回传前端。每条命令 30s 超时。
    """
    if not _verify_token(token):
        await websocket.close(code=4003, reason="Invalid token")
        return

    await websocket.accept()
    logger.info("终端 WS 连接已建立")

    try:
        while True:
            cmd = await websocket.receive_text()
            if not cmd.strip():
                continue

            logger.debug("执行命令: %s", cmd[:80])

            try:
                proc = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )

                try:
                    stdout, stderr = await asyncio.wait_for(
                        proc.communicate(), timeout=30
                    )
                except asyncio.TimeoutError:
                    proc.kill()
                    await websocket.send_json(
                        {"error": "命令执行超时 (30s)"}
                    )
                    continue

                if stdout:
                    await websocket.send_text(
                        stdout.decode("utf-8", errors="replace")
                    )
                if stderr:
                    await websocket.send_json(
                        {"error": stderr.decode("utf-8", errors="replace")}
                    )

            except Exception as e:
                logger.warning("命令执行失败: %s", e)
                await websocket.send_json({"error": str(e)})

    except WebSocketDisconnect:
        logger.info("终端 WS 连接断开")
    except Exception as e:
        logger.error("终端 WS 异常: %s", e)
        await websocket.send_json({"error": f"服务端异常: {e}"})
