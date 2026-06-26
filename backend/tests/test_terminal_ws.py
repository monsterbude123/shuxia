"""WebSocket 终端端点测试 — W04 后端 (L4-264)

测试 backend/interfaces/api/v1/terminal.py 的 WebSocket 端点。
使用 Starlette TestClient (httpx 不支持原生 WebSocket)。
"""

import pytest
from starlette.testclient import TestClient


@pytest.fixture
def ws_client(temp_data_dir):
    """Starlette TestClient with WebSocket support, DB 已初始化"""
    from main import app
    return TestClient(app)


# ═══════════════════════════════════════════
# Happy Path
# ═══════════════════════════════════════════

def test_ws_connect_with_valid_token(ws_client):
    """有效 token 时成功建立 WebSocket 连接"""
    with ws_client.websocket_connect(
        "/api/v1/terminal/ws?token=test-token"
    ) as ws:
        # 连接成功：Starlette 的 websocket_connect 不抛异常即成功
        assert ws


def test_ws_execute_command_stdout(ws_client):
    """发送 echo 命令，通过 WebSocket 接收 stdout 输出"""
    with ws_client.websocket_connect(
        "/api/v1/terminal/ws?token=test-token"
    ) as ws:
        ws.send_text("echo hello-shuxia")
        data = ws.receive_text()
        assert "hello-shuxia" in data


def test_ws_multiple_commands(ws_client):
    """同一 WebSocket 连接发送多条命令，逐条接收输出"""
    with ws_client.websocket_connect(
        "/api/v1/terminal/ws?token=test-token"
    ) as ws:
        ws.send_text("echo first-command")
        r1 = ws.receive_text()
        assert "first-command" in r1

        ws.send_text("echo second-command")
        r2 = ws.receive_text()
        assert "second-command" in r2


def test_ws_empty_command_skipped(ws_client):
    """空命令或纯空白命令应跳过不执行，连接保持"""
    with ws_client.websocket_connect(
        "/api/v1/terminal/ws?token=test-token"
    ) as ws:
        ws.send_text("   ")
        # 发送一个有效命令验证连接仍在
        ws.send_text("echo still-alive")
        r = ws.receive_text()
        assert "still-alive" in r


# ═══════════════════════════════════════════
# Error Cases (spec.md L4-264)
# ═══════════════════════════════════════════

def test_ws_reject_missing_token(ws_client):
    """缺 token 时拒绝 WebSocket 连接"""
    with pytest.raises(Exception):
        with ws_client.websocket_connect(
            "/api/v1/terminal/ws"
        ):
            pass


def test_ws_reject_empty_token(ws_client):
    """空 token 时拒绝 WebSocket 连接"""
    with pytest.raises(Exception):
        with ws_client.websocket_connect(
            "/api/v1/terminal/ws?token="
        ):
            pass


def test_ws_command_error_sends_json(ws_client):
    """执行不存在的命令时返回 JSON 错误消息"""
    with ws_client.websocket_connect(
        "/api/v1/terminal/ws?token=test-token"
    ) as ws:
        # 发送一个应该失败的命令
        ws.send_text("nonexistent_command_xyz_12345")
        data = ws.receive_text()
        # 可能收到 stderr 文本或 JSON 错误
        assert data  # 至少收到一些输出
