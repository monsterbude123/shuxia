"""
书侠 Process Supervisor — 多 Agent 进程协调守护
协议: .trae/rules/multi-agent-tream-mode.md

用法:
  python bin/supervisor.py                       # 前台运行守护
  python bin/supervisor.py --reset               # 清除状态后运行
  python bin/supervisor.py restart <be|fe|all> [原因]  # 直接重启服务（显示日志）
  python bin/supervisor.py logs <be|fe>           # 实时查看服务日志 (tail -f)
  python bin/supervisor.py status                # 查看运行状态
"""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# 确保 stdout 实时输出（避免 pipe 缓冲导致看不到日志）
sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, "reconfigure") else None

ROOT = Path(__file__).resolve().parent.parent
MSG_FILE = ROOT / ".agent.msg"
STATE_FILE = ROOT / ".agent.state.json"
PID_FILE = ROOT / ".agent.pid"
START_PS1 = ROOT / "bin" / "start.ps1"

POLL_INTERVAL = 2
COOLDOWN_SEC = 60
CIRCUIT_FAIL_THRESHOLD = 3
CIRCUIT_WINDOW_MIN = 5
STOP_TIMEOUT = 15
HEALTH_TIMEOUT = 30
HEALTH_POLL = 2
DEDUP_SIZE = 128
MSG_MAX_LINES = 256
MSG_KEEP_LINES = 64
ARCHIVE_HOURS = 24
STATUS_INTERVAL = 5  # 每 N 秒打印一次状态
MAX_RETRIES = 5          # 单次故障最大重试次数
RETRY_BACKOFF_BASE = 3   # 退避基数 (秒): 3, 6, 12, 24, 48

_state_lock = threading.Lock()
_managed_pids: dict[str, int] = {}  # 由 supervisor 启动的进程 PID


# ── 健康检查与诊断 ──

def check_health(service: str) -> bool:
    try:
        if service == "be":
            r = urllib.request.urlopen("http://127.0.0.1:8765/api/health", timeout=3)
            return r.status == 200
        elif service == "fe":
            r = urllib.request.urlopen("http://127.0.0.1:5173", timeout=3)
            return r.status == 200
    except Exception:
        pass
    return False


def _get_port_owner(port: str) -> int | None:
    """返回占用指定端口的 PID，无占用返回 None"""
    try:
        result = subprocess.run(
            ["netstat", "-ano"], capture_output=True, text=True, timeout=5,
        )
        for line in result.stdout.splitlines():
            if f":{port}" in line and "LISTENING" in line:
                parts = line.strip().split()
                if parts:
                    return int(parts[-1])
    except Exception:
        pass
    return None


def _get_process_name(pid: int) -> str:
    """根据 PID 获取进程名，失败返回 '?'"""
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5,
        )
        if result.stdout.strip():
            name = result.stdout.strip().split(",")[0].strip('" ')
            return name if name else "?"
    except Exception:
        pass
    return "?"


def _check_process_alive(pid: int) -> bool:
    """检查指定 PID 的进程是否存活"""
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _diagnose_service(service: str, managed_pid: int | None) -> str:
    """对服务进行全面诊断，返回诊断摘要字符串。仅在健康检查失败时调用。"""
    port = "8765" if service == "be" else "5173"
    tag = f"[{service.upper()}]"
    lines: list[str] = []

    # 1. 端口占用检测
    port_owner = _get_port_owner(port)
    if port_owner is not None:
        owner_name = _get_process_name(port_owner)
        lines.append(f"{tag} [DIAG] Port {port} occupied by PID={port_owner} ({owner_name})")
        if managed_pid and port_owner != managed_pid:
            lines.append(
                f"{tag} [SECURITY] External process (PID={port_owner}) occupies {service} port!"
                f" Managed PID was {managed_pid}."
            )
        elif managed_pid and port_owner == managed_pid:
            lines.append(
                f"{tag} [DIAG] Managed PID {managed_pid} owns port but HTTP health failed — service may be hung"
            )
    else:
        lines.append(f"{tag} [DIAG] Port {port} is NOT listening — no process on {service} port")

    # 2. 托管 PID 存活检测
    if managed_pid:
        if _check_process_alive(managed_pid):
            lines.append(f"{tag} [DIAG] Managed PID {managed_pid} is ALIVE (but health check failed)")
        else:
            lines.append(
                f"{tag} [DIAG] Managed PID {managed_pid} is DEAD — "
                f"process was externally killed or crashed"
            )
            if port_owner is not None and port_owner != managed_pid:
                lines.append(
                    f"{tag} [SECURITY] Managed PID {managed_pid} replaced by PID={port_owner} "
                    f"({_get_process_name(port_owner)}) — possible external interference!"
                )
    else:
        lines.append(f"{tag} [DIAG] No managed PID recorded — unknown what started {service}")

    result = "\n".join(lines)
    for line in lines:
        print(line)
    return result


def wait_health(service: str, timeout: int) -> bool:
    deadline = time.time() + timeout
    print(f"    Health: waiting up to {timeout}s for {service}...")
    while time.time() < deadline:
        if check_health(service):
            return True
        print("    .")
        time.sleep(HEALTH_POLL)
    return False


# ── 状态管理 ──

def read_state() -> dict:
    if not STATE_FILE.exists():
        return {}
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def get_svc_state(state: dict, service: str) -> dict:
    if service not in state:
        state[service] = {
            "last_restart_ts": None,
            "consecutive_failures": 0,
            "last_failure_ts": None,
            "status": "unknown",
            "last_error": None,
        }
    return state[service]


# ── LRU 去重 ──

_dedup_order: list[str] = []
_dedup_set: set[str] = set()


def add_dedup(token: str):
    if token in _dedup_set:
        _dedup_order.remove(token)
    elif len(_dedup_order) >= DEDUP_SIZE:
        old = _dedup_order.pop()
        _dedup_set.discard(old)
    _dedup_order.insert(0, token)
    _dedup_set.add(token)


def is_dup(token: str) -> bool:
    return token in _dedup_set


# ── 冷却期 ──

def is_in_cooldown(svc: dict) -> bool:
    ts = svc.get("last_restart_ts")
    if not ts:
        return False
    last = datetime.fromisoformat(ts)
    return (datetime.now(timezone.utc) - last).total_seconds() < COOLDOWN_SEC


# ── 熔断 ──

def is_circuit_open(svc: dict) -> bool:
    if svc["consecutive_failures"] < CIRCUIT_FAIL_THRESHOLD:
        return False
    last_fail = svc.get("last_failure_ts")
    if last_fail:
        elapsed_min = (datetime.now(timezone.utc) - datetime.fromisoformat(last_fail)).total_seconds() / 60
        if elapsed_min > CIRCUIT_WINDOW_MIN:
            svc["consecutive_failures"] = 0
            svc["last_failure_ts"] = None
            return False
    return True


# ── 重启 ──

def restart_service(service: str) -> tuple[bool, str]:
    """重启服务。返回 (成功, 错误摘要)。"""
    diag: list[str] = []

    print(f"  [RESTART] {service} -- stopping...")
    r = subprocess.run(
        ["powershell", "-NoProfile", "-File", str(START_PS1), "stop"],
        capture_output=True, text=True, timeout=STOP_TIMEOUT,
    )
    if r.returncode != 0:
        stop_err = r.stderr.strip()[:200] if r.stderr else "unknown"
        diag.append(f"stop exit={r.returncode}: {stop_err}")
    print(f"    stop exit={r.returncode}")

    # 等待端口释放
    deadline = time.time() + STOP_TIMEOUT
    while time.time() < deadline:
        if not check_port(service):
            break
        time.sleep(2)
    else:
        diag.append(f"port still occupied after {STOP_TIMEOUT}s stop timeout")

    print(f"  [RESTART] {service} -- starting...")
    r = subprocess.run(
        ["powershell", "-NoProfile", "-File", str(START_PS1), service],
        capture_output=True, text=True, timeout=60,
    )
    exit_detail = ""
    if r.returncode != 0:
        stderr_tail = r.stderr.strip()[-300:] if r.stderr else ""
        stdout_tail = r.stdout.strip()[-200:] if r.stdout else ""
        exit_detail = f"start exit={r.returncode}"
        if stderr_tail:
            exit_detail += f"\n    stderr: {stderr_tail}"
            diag.append(f"start stderr: {stderr_tail}")
        if stdout_tail:
            diag.append(f"start stdout last: {stdout_tail}")
    print(f"    start exit={r.returncode}")

    ok = wait_health(service, HEALTH_TIMEOUT)
    if ok:
        print(f"    [OK] {service} healthy")
        # 记录启动后端口上的 PID
        port = "8765" if service == "be" else "5173"
        detected_pid = _get_port_owner(port)
        if detected_pid:
            _managed_pids[service] = detected_pid
            pname = _get_process_name(detected_pid)
            print(f"    [PID] {service} managed PID={detected_pid} ({pname})")
        else:
            print(f"    [WARN] {service} healthy but cannot detect PID on port {port}")
            _managed_pids.pop(service, None)
    else:
        diag_text = "\n".join(diag) if diag else f"{service} not responding after {HEALTH_TIMEOUT}s"
        print(f"    [FAIL] {service}: {diag_text}")
        _managed_pids.pop(service, None)
    return ok, exit_detail


def check_port(service: str) -> bool:
    port = "8765" if service == "be" else "5173"
    result = subprocess.run(["netstat", "-ano"], capture_output=True, text=True)
    for line in result.stdout.splitlines():
        if f":{port}" in line and "LISTENING" in line:
            return True
    return False


# ── 消息读取 ──

def read_messages(last_offset: int) -> tuple[int, list[dict]]:
    if not MSG_FILE.exists():
        return last_offset, []
    text = MSG_FILE.read_text(encoding="utf-8")
    if not text.strip():
        return last_offset, []
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) <= last_offset:
        return last_offset, []
    messages = []
    for line in lines[last_offset:]:
        try:
            messages.append(json.loads(line))
        except json.JSONDecodeError:
            print(f"  [WARN] Bad JSON: {line[:80]}")
    return len(lines), messages


# ── 清理 ──

def cleanup(last_offset: int) -> int:
    if not MSG_FILE.exists():
        return last_offset
    text = MSG_FILE.read_text(encoding="utf-8")
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) > MSG_MAX_LINES:
        trimmed = len(lines) - MSG_KEEP_LINES
        MSG_FILE.write_text("\n".join(lines[-MSG_KEEP_LINES:]) + "\n", encoding="utf-8")
        print(f"  [CLEANUP] Trimmed {trimmed} lines")
        return MSG_KEEP_LINES
    age_hours = (time.time() - MSG_FILE.stat().st_mtime) / 3600
    if age_hours > ARCHIVE_HOURS and lines:
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        archive = ROOT / f".agent.msg.archive.{ts}"
        MSG_FILE.rename(archive)
        print(f"  [CLEANUP] Archived")
        return 0
    return last_offset


# ── 自动重启尝试 ──

def _attempt_restart(svc: str, state: dict, reason: str = "auto") -> bool:
    """尝试重启服务，带冷却期、熔断保护和指数退避重试。返回 True 表示成功或已跳过。"""
    svc_state = get_svc_state(state, svc)
    tag = f"[{svc.upper()}]"

    if is_in_cooldown(svc_state):
        print(f"    [SKIP] {svc} cooldown ({COOLDOWN_SEC}s)")
        return False

    if is_circuit_open(svc_state):
        n = svc_state["consecutive_failures"]
        print(f"    [BLOCKED] {svc} circuit open ({n} fails)")
        svc_state["status"] = "circuit_open"
        save_state(state)
        return False

    svc_state["status"] = "starting"
    save_state(state)

    last_error = ""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            ok, exit_detail = restart_service(svc)
        except Exception as e:
            ok = False
            exit_detail = f"exception: {e}"
            print(f"    [ERROR] restart attempt {attempt}/{MAX_RETRIES}: {e}")

        if ok:
            svc_state["last_restart_ts"] = datetime.now(timezone.utc).isoformat()
            svc_state["consecutive_failures"] = 0
            svc_state["last_failure_ts"] = None
            svc_state["status"] = "running"
            svc_state["last_error"] = None
            save_state(state)
            return True

        last_error = exit_detail
        svc_state["last_error"] = last_error
        save_state(state)

        if attempt < MAX_RETRIES:
            backoff = RETRY_BACKOFF_BASE * (2 ** (attempt - 1))
            print(
                f"{tag} [RETRY] attempt {attempt}/{MAX_RETRIES} failed, "
                f"backoff {backoff}s -- {exit_detail[:120]}"
            )
            time.sleep(backoff)

    # 全部重试失败
    svc_state["consecutive_failures"] += 1
    svc_state["last_failure_ts"] = datetime.now(timezone.utc).isoformat()
    svc_state["status"] = "failed"
    svc_state["last_error"] = last_error
    save_state(state)
    print(
        f"{tag} [FATAL] All {MAX_RETRIES} retries exhausted. "
        f"Failure: {svc_state['consecutive_failures']}/{CIRCUIT_FAIL_THRESHOLD}. "
        f"Error: {last_error[:200]}"
    )
    return False


# ── 服务监控线程 ──

def _monitor_service(svc: str):
    """子线程：周期性检查服务健康，诊断故障原因并自动尝试恢复。"""
    tag = f"[{svc.upper()}]"
    consecutive_offline = 0  # 连续离线计数，避免每次循环都重试

    while True:
        try:
            time.sleep(STATUS_INTERVAL)
            alive = check_health(svc)

            with _state_lock:
                s = read_state()
                st = s.get(svc, {}).get("status", "?")

            ts = datetime.now().strftime("%H:%M:%S")
            label = "ONLINE" if alive else "OFFLINE"
            print(f"{tag} {ts} | {label} ({st})")

            if alive:
                consecutive_offline = 0
                if st != "running":
                    with _state_lock:
                        s = read_state()
                        svc_state = get_svc_state(s, svc)
                        svc_state["status"] = "running"
                        save_state(s)
                continue

            # ── 离线处理 ──
            consecutive_offline += 1

            # 获取托管 PID
            managed_pid = _managed_pids.get(svc)

            # 诊断：为什么离线？
            _diagnose_service(svc, managed_pid)

            # 每次离线都尝试恢复（不等待，_attempt_restart 有冷却期保护）
            if st in ("running", "stopped", "failed", "unknown"):
                with _state_lock:
                    s = read_state()
                    svc_state = get_svc_state(s, svc)
                    if st == "running":
                        svc_state["status"] = "stopped"
                        print(f"{tag} running -> stopped (unexpected)")
                        save_state(s)
                    elif st == "unknown":
                        svc_state["status"] = "stopped"
                        save_state(s)

                    print(f"{tag} offline, attempting restart (offline_count={consecutive_offline})...")
                    _attempt_restart(svc, s, reason="auto-recovery")

            elif st == "circuit_open":
                # 熔断状态：检查是否可以尝试重置（窗口期已过）
                with _state_lock:
                    s = read_state()
                    svc_state = get_svc_state(s, svc)
                    if not is_circuit_open(svc_state):
                        print(f"{tag} [UNBLOCKED] circuit window expired, resetting...")
                        svc_state["consecutive_failures"] = 0
                        svc_state["last_failure_ts"] = None
                        svc_state["status"] = "stopped"
                        save_state(s)

        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"{tag} [MONITOR-ERROR] {e}")


# ── 主循环 ──

def main():
    reset = "--reset" in sys.argv
    print("=" * 40)
    print(" ShuXia Process Supervisor (Python)")
    print("=" * 40)
    print(f"  PID:      {os.getpid()}")
    print(f"  Root:     {ROOT}")
    print(f"  Poll:     {POLL_INTERVAL}s")
    print(f"  Cooldown: {COOLDOWN_SEC}s")
    print(f"  Circuit:  {CIRCUIT_FAIL_THRESHOLD} fails / {CIRCUIT_WINDOW_MIN}min")
    print("=" * 40)

    if not START_PS1.exists():
        print(f"[FATAL] start.ps1 not found at {START_PS1}")
        sys.exit(1)

    # ── PID 文件锁：防止多实例 ──
    if PID_FILE.exists():
        try:
            old_pid = int(PID_FILE.read_text(encoding="utf-8").strip())
            if old_pid == os.getpid():
                pass
            else:
                try:
                    os.kill(old_pid, 0)
                    if reset:
                        print(f"[KILL] Stopping old supervisor (PID={old_pid})...")
                        try:
                            subprocess.run(
                                ["taskkill", "/PID", str(old_pid)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                timeout=5,
                            )
                            time.sleep(1)
                            try:
                                os.kill(old_pid, 0)
                                subprocess.run(
                                    ["taskkill", "/F", "/PID", str(old_pid)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    timeout=5,
                                )
                                print(f"[KILL] Force killed PID={old_pid}")
                            except OSError:
                                print(f"[KILL] PID={old_pid} terminated")
                        except Exception as e:
                            print(f"[KILL] Failed: {e}")
                    else:
                        print(f"[FATAL] Another supervisor is already running (PID={old_pid}).")
                        print(f"        Use --reset to auto-kill, or delete {PID_FILE} if stale.")
                        sys.exit(1)
                except OSError:
                    print(f"[WARN] Stale PID file found (PID={old_pid} is dead), overwriting.")
        except (ValueError, FileNotFoundError):
            pass
    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    print(f"[LOCK] PID file: {PID_FILE} ({os.getpid()})")

    if reset:
        print("[INIT] Clearing state files")
        MSG_FILE.unlink(missing_ok=True)
        STATE_FILE.unlink(missing_ok=True)

    state = read_state()
    for svc in ("be", "fe"):
        get_svc_state(state, svc)

    # 启动时检测已有进程
    for svc in ("be", "fe"):
        port = "8765" if svc == "be" else "5173"
        port_owner = _get_port_owner(port)
        if port_owner:
            owner_name = _get_process_name(port_owner)
            svc_state = get_svc_state(state, svc)
            _managed_pids[svc] = port_owner
            if check_health(svc):
                svc_state["status"] = "running"
                print(f"[INIT] {svc} already running: PID={port_owner} ({owner_name}) — adopted")
            else:
                print(
                    f"[WARN] {svc} port {port} occupied by PID={port_owner} ({owner_name}) "
                    f"but health check failed — adopting with caution"
                )
                svc_state["status"] = "unknown"
        else:
            svc_state = get_svc_state(state, svc)
            svc_state["status"] = "stopped"
            print(f"[INIT] {svc}: no process on port {port}")

    save_state(state)
    print(f"[INIT] State: {json.dumps(state)}")

    cursor = 0
    if MSG_FILE.exists():
        text = MSG_FILE.read_text(encoding="utf-8")
        if text.strip():
            cursor = len([l for l in text.splitlines() if l.strip()])
    print(f"[INIT] Cursor: {cursor}")
    print("[LOOP] Running. Ctrl+C to stop.\n")

    # 启动监控子线程
    for svc in ("be", "fe"):
        t = threading.Thread(target=_monitor_service, args=(svc,), daemon=True)
        t.start()
        print(f"[THREAD] {svc} monitor started")

    # 主线程：消息总线
    while True:
        try:
            cursor, messages = read_messages(cursor)

            if messages:
                now = datetime.now().strftime("%H:%M:%S")
                print(f"[POLL] {now} -- {len(messages)} new")

                grouped: dict[str, dict] = {}
                for msg in messages:
                    if msg.get("action") != "restart":
                        continue
                    svc = msg["service"]
                    if svc not in grouped:
                        grouped[svc] = msg
                    else:
                        ts_a = grouped[svc].get("token", "").split(":")[1]
                        ts_b = msg.get("token", "").split(":")[1]
                        if ts_b > ts_a:
                            grouped[svc] = msg

                for svc, msg in grouped.items():
                    token = msg.get("token", "")
                    print(f"  >> {svc} : token={token} reason={msg.get('reason', '')}")

                    if is_dup(token):
                        print("    [SKIP] Duplicate")
                        continue

                    add_dedup(token)
                    _attempt_restart(svc, state, reason=msg.get("reason", ""))

            cursor = cleanup(cursor)

        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"[ERROR] {e}")

        finally:
            try:
                time.sleep(POLL_INTERVAL)
            except KeyboardInterrupt:
                break

    print("\n[STOP] Shutting down...")
    save_state(state)
    PID_FILE.unlink(missing_ok=True)
    print("[STOP] Done.")


def cmd_restart(service: str, reason: str = ""):
    """直接重启服务并显示输出（不走消息队列）。service 可以是 be/fe/all。"""
    if service == "all":
        for svc in ("be", "fe"):
            _restart_one(svc, reason)
        return
    if service not in ("be", "fe"):
        print(f"[ERROR] invalid service: {service}, must be be/fe/all")
        sys.exit(1)
    _restart_one(service, reason)


def _restart_one(service: str, reason: str = ""):
    """重启单个服务"""
    safe_reason = reason.encode("ascii", "replace").decode("ascii") if reason else "manual"
    print(f"[RESTART] {service} -- {safe_reason}")
    print("=" * 40)

    if check_port(service):
        print(f"[STOP] {service} is running, stopping...")
        subprocess.run(
            ["powershell", "-NoProfile", "-File", str(START_PS1), "stop"],
            timeout=STOP_TIMEOUT,
        )

    print(f"[START] launching {service}...")
    r = subprocess.run(
        ["powershell", "-NoProfile", "-File", str(START_PS1), service],
    )
    print(f"[EXIT] start.ps1 exited with code {r.returncode}")


def cmd_logs(service: str):
    """实时查看服务日志（tail -f 日志文件）"""
    if not service:
        print("[ERROR] logs requires service: be or fe")
        sys.exit(1)
    log_path = ROOT / "logs" / ("backend.log" if service == "be" else "frontend.log")
    if log_path.exists():
        print(f"[LOGS] tail -f {log_path}")
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                    f"Get-Content -Path '{log_path}' -Tail 50 -Wait"],
            )
        except KeyboardInterrupt:
            pass
    else:
        print(f"[WARN] Log file not found: {log_path}")


def cmd_status():
    """查看当前状态"""
    print("=" * 40)
    print(" ShuXia State")
    print("=" * 40)

    # 守护进程状态
    if PID_FILE.exists():
        try:
            sv_pid = int(PID_FILE.read_text(encoding="utf-8").strip())
            try:
                os.kill(sv_pid, 0)
                print(f"  supervisor: RUNNING (PID={sv_pid})")
            except OSError:
                print(f"  supervisor: DEAD (stale PID={sv_pid})")
        except (ValueError, FileNotFoundError):
            print("  supervisor: UNKNOWN (bad pid file)")
    else:
        print("  supervisor: NOT RUNNING")

    state = read_state()
    for svc in ("be", "fe"):
        s = state.get(svc, {})
        print(
            f"  {svc}: status={s.get('status','?')} "
            f"failures={s.get('consecutive_failures',0)} "
            f"last={s.get('last_restart_ts','never')}"
        )
        last_err = s.get("last_error")
        if last_err:
            print(f"    last_error: {last_err[:150]}")

    print("---")
    for svc in ("be", "fe"):
        alive = check_health(svc)
        port = "8765" if svc == "be" else "5173"
        owner = _get_port_owner(port)
        managed = _managed_pids.get(svc)
        detail = "ONLINE" if alive else "OFFLINE"
        if owner:
            owner_name = _get_process_name(owner)
            detail += f" (PID={owner} {owner_name}"
            if managed and owner != managed:
                detail += f" [MISMATCH: managed={managed}]"
            detail += ")"
        print(f"  {svc}: {detail}")
    print("=" * 40)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "restart":
        svc = sys.argv[2] if len(sys.argv) > 2 else ""
        reason = sys.argv[3] if len(sys.argv) > 3 else ""
        cmd_restart(svc, reason)
    elif len(sys.argv) >= 2 and sys.argv[1] == "logs":
        svc = sys.argv[2] if len(sys.argv) > 2 else ""
        cmd_logs(svc)
    elif len(sys.argv) >= 2 and sys.argv[1] == "status":
        cmd_status()
    else:
        main()
