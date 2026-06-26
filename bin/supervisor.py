"""
书侠 Process Supervisor — 多 Agent 进程协调守护
协议: .trae/rules/multi-agent-tream-mode.md

用法:
  python bin/supervisor.py                       # 前台运行守护（自动清理旧实例 + 清状态）
  python bin/supervisor.py --reset               # 同上（显式写法）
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
from datetime import datetime, timezone
from pathlib import Path

# 确保 stdout 实时输出（避免 pipe 缓冲导致看不到日志）
sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, "reconfigure") else None

ROOT = Path(__file__).resolve().parent.parent
MSG_FILE = ROOT / ".agent.msg"
STATE_FILE = ROOT / ".agent.state.json"
PID_FILE = ROOT / ".agent.pid"
START_PS1 = ROOT / "bin" / "start.ps1"
LOG_DIR = ROOT / "logs"
FE_DIR = ROOT / "frontend"
BE_DIR = ROOT / "backend"

POLL_INTERVAL = 2
COOLDOWN_SEC = 60
STOP_TIMEOUT = 15
HEALTH_TIMEOUT = 30
HEALTH_POLL = 2
START_WATCH_SEC = 3  # 启动后观察秒数，检测立即崩溃
DEDUP_SIZE = 128
MSG_MAX_LINES = 256
MSG_KEEP_LINES = 64
ARCHIVE_HOURS = 24
STATUS_INTERVAL = 5  # 每 N 秒打印一次状态
CIRCUIT_BREAKER_THRESHOLD = 3  # 连续失败 N 次后熔断，停止自动重启
CIRCUIT_ALERT_CYCLES = 12  # 熔断状态下每 N 个周期（×STATUS_INTERVAL）告警一次

_state_lock = threading.Lock()
_managed_pids: dict[str, int] = {}  # 由 supervisor 启动的进程 PID


# ── 健康检查与诊断 ──

def check_health(service: str) -> bool:
    """深度健康检查：不只检查 HTTP 200，还验证响应内容。
    直接用 http.client（纯 Python，不依赖外部命令），
    timeout=3 确保不会无限阻塞。
    BE: /api/health 返回 JSON，必须包含 version 或 status 字段。
    FE: 页面必须包含 id="app" 和 <script（Vite 正常加载标志）。
    """
    import http.client

    port = 8765 if service == "be" else 5173
    path = "/api/health" if service == "be" else "/"
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        conn.request("GET", path)
        r = conn.getresponse()
        if r.status != 200:
            conn.close()
            return False
        body = r.read().decode("utf-8", errors="replace")
        conn.close()
        if service == "be":
            j = json.loads(body)
            return bool(j.get("version") or j.get("status"))
        return 'id="app"' in body and "<script" in body
    except Exception:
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
    """检查指定 PID 的进程是否存活。用 tasklist 而非 os.kill(pid, 0)，
    因为 os.kill 在 Windows 上行为不可靠（signal 0 可能被误处理）。
    """
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5,
        )
        return bool(result.stdout.strip()) and "No tasks" not in result.stdout
    except Exception:
        return False


def _kill_process(pid: int, force: bool = False) -> bool:
    """杀掉指定 PID 的进程。返回是否成功终止。
    force=False 先温和杀，失败再强杀；force=True 直接强杀。
    """
    if not _check_process_alive(pid):
        return True
    try:
        # 温和杀或强杀
        cmd = ["taskkill"]
        if force:
            cmd.append("/F")
        cmd.extend(["/PID", str(pid)])
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        time.sleep(1)
        if not _check_process_alive(pid):
            return True
        # 温和杀失败 → 强杀
        if not force:
            subprocess.run(
                ["taskkill", "/F", "/PID", str(pid)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5,
            )
            time.sleep(1)
            return not _check_process_alive(pid)
        return False
    except Exception:
        return False


def _find_other_supervisors() -> list[int]:
    """扫描进程列表，查找其他正在运行的 supervisor.py 进程。
    返回 PID 列表（不含自己）。
    """
    my_pid = os.getpid()
    pids: list[int] = []
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
             f"Where-Object {{ $_.CommandLine -match 'supervisor' -and $_.ProcessId -ne {my_pid} }} | "
             "Select-Object -ExpandProperty ProcessId"],
            capture_output=True, text=True, timeout=10,
        )
        for line in result.stdout.splitlines():
            line = line.strip()
            if line.isdigit():
                pids.append(int(line))
    except Exception:
        pass
    return pids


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


# ── 重启 ──

def _stop_via_start_ps1(service: str) -> list[str]:
    """停止服务：优先 taskkill 托管 PID / 端口占用者，fallback 到 start.ps1 stop。"""
    diag: list[str] = []
    port = "8765" if service == "be" else "5173"
    tag = f"[{service.upper()}]"

    # 1. 如果有托管 PID，直接 taskkill 进程树
    managed_pid = _managed_pids.get(service)
    if managed_pid and _check_process_alive(managed_pid):
        print(f"    taskkill /T managed PID={managed_pid}")
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(managed_pid)],
            capture_output=True, timeout=10,
        )
        time.sleep(1)
        if not check_port(service):
            print(f"    stop exit=0 (direct kill)")
            _managed_pids.pop(service, None)
            return diag
        diag.append(f"managed PID={managed_pid} killed but port still busy")

    # 2. 检查端口占用者并杀死
    port_owner = _get_port_owner(port)
    if port_owner:
        owner_name = _get_process_name(port_owner)
        if managed_pid and port_owner == managed_pid:
            print(f"    managed PID={managed_pid} still on port, retry taskkill")
        else:
            print(f"    {tag} [WARN] Port owner PID={port_owner} ({owner_name}) != managed PID={managed_pid}")
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(port_owner)],
            capture_output=True, timeout=10,
        )
        time.sleep(1)
        if not check_port(service):
            print(f"    stop exit=0 (port-owner kill)")
            _managed_pids.pop(service, None)
            return diag
        diag.append(f"port owner PID={port_owner} killed but port still busy")

    # 3. Fallback: start.ps1 stop（比 taskkill 更全面但更慢）
    print(f"    fallback: start.ps1 stop (direct kill didn't work)")
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-File", str(START_PS1), "stop"],
            capture_output=True, text=True, timeout=30,
        )
        if r.returncode != 0:
            stop_err = r.stderr.strip()[:200] if r.stderr else "unknown"
            diag.append(f"stop exit={r.returncode}: {stop_err}")
        print(f"    stop exit={r.returncode}")
    except subprocess.TimeoutExpired:
        diag.append("start.ps1 stop timed out after 30s")
        print(f"    stop timed out")
    _managed_pids.pop(service, None)
    return diag


def _start_fe() -> tuple[subprocess.Popen | None, str, str]:
    """直接启动 Vite 前端，不经过 start.ps1。
    返回 (进程对象, 日志路径, 错误摘要)。
    """
    import shutil

    LOG_DIR.mkdir(exist_ok=True)
    fe_log = LOG_DIR / "frontend.log"

    # 定位 npx（Windows 上可能是 npx.cmd）
    npx_path = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx_path:
        return None, str(fe_log), "npx not found on PATH (Node.js installed?)"

    log_fh = open(str(fe_log), "w", encoding="utf-8")
    log_fh.write(f"=== FE started by supervisor at {datetime.now().isoformat()} ===\n")
    log_fh.write(f"    npx: {npx_path}\n")
    log_fh.flush()

    try:
        proc = subprocess.Popen(
            [npx_path, "vite", "--host", "127.0.0.1", "--port", "5173"],
            cwd=str(FE_DIR),
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            text=True,
        )
        print(f"    vite launched (PID={proc.pid}), log: {fe_log}")
        return proc, str(fe_log), ""
    except Exception as e:
        log_fh.write(f"[FATAL] {e}\n")
        log_fh.close()
        return None, str(fe_log), str(e)


def _read_log_tail(log_path: str, lines: int = 20) -> str:
    """读取日志文件尾部 N 行。"""
    try:
        p = Path(log_path)
        if not p.exists():
            return "(log file not found)"
        content = p.read_text(encoding="utf-8", errors="replace")
        all_lines = content.splitlines()
        return "\n".join(all_lines[-lines:]) if all_lines else "(empty)"
    except Exception:
        return "(cannot read log)"


def _record_pid(service: str):
    """健康检查通过后记录托管 PID。"""
    port = "8765" if service == "be" else "5173"
    detected_pid = _get_port_owner(port)
    if detected_pid:
        _managed_pids[service] = detected_pid
        pname = _get_process_name(detected_pid)
        print(f"    [PID] {service} managed PID={detected_pid} ({pname})")
    else:
        print(f"    [WARN] {service} healthy but cannot detect PID on port {port}")
        _managed_pids.pop(service, None)


def restart_service(service: str) -> tuple[bool, str]:
    """重启服务。FE 用直接 subprocess 启动 vite，BE 走 start.ps1。"""
    diag = []

    print(f"  [RESTART] {service} -- stopping...")
    diag.extend(_stop_via_start_ps1(service))

    # 等待端口释放
    deadline = time.time() + STOP_TIMEOUT
    while time.time() < deadline:
        if not check_port(service):
            break
        time.sleep(2)
    else:
        diag.append(f"port still occupied after {STOP_TIMEOUT}s stop timeout")

    print(f"  [RESTART] {service} -- starting...")

    exit_detail = ""
    fe_proc = None
    fe_log_path = ""

    if service == "fe":
        # ── FE: 直接启动 vite，不走 start.ps1 ──
        fe_proc, fe_log_path, start_err = _start_fe()
        if start_err:
            diag.append(f"FE start error: {start_err}")
            exit_detail = start_err
        if fe_proc:
            # 等待 3 秒检测立即崩溃
            try:
                fe_proc.wait(timeout=START_WATCH_SEC)
                # vite 在 3 秒内退出 → 立即崩溃
                rc = fe_proc.returncode
                log_tail = _read_log_tail(fe_log_path)
                exit_detail = f"vite crashed immediately (exit={rc})"
                print(f"    vite exited immediately (code={rc})")
                print(f"    --- fe log tail ---\n{log_tail}\n    --- end ---")
                diag.append(f"vite exit={rc}")
                diag.append(f"log tail: {log_tail[:500]}")
                fe_proc = None
            except subprocess.TimeoutExpired:
                # vite 仍在运行 → 正常
                print(f"    vite running (PID={fe_proc.pid})")
    else:
        # ── BE: 走 start.ps1 be ──
        proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-File", str(START_PS1), service],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        try:
            proc.wait(timeout=START_WATCH_SEC)
            stdout, stderr = proc.communicate()
            stderr_tail = stderr.strip()[-300:] if stderr else ""
            stdout_tail = stdout.strip()[-200:] if stdout else ""
            exit_detail = f"start exit={proc.returncode}"
            if stderr_tail:
                exit_detail += f"\n    stderr: {stderr_tail}"
                diag.append(f"start stderr: {stderr_tail}")
            if stdout_tail:
                diag.append(f"start stdout last: {stdout_tail}")
            print(f"    start exited immediately (code={proc.returncode})")
        except subprocess.TimeoutExpired:
            print(f"    start launched (PID={proc.pid}), process running")

    # ── 健康检查 ──
    ok = wait_health(service, HEALTH_TIMEOUT)

    if ok:
        print(f"    [OK] {service} healthy")
        _record_pid(service)
    else:
        # 失败时输出 FE 日志尾部
        if service == "fe" and fe_log_path:
            log_tail = _read_log_tail(fe_log_path)
            print(f"    --- fe log tail (after {HEALTH_TIMEOUT}s) ---\n{log_tail}\n    --- end ---")
            diag.append(f"log tail: {log_tail[:500]}")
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
    """尝试重启服务，单次尝试。冷却期内跳过。连续失败 N 次后熔断。"""
    svc_state = get_svc_state(state, svc)
    tag = f"[{svc.upper()}]"

    # 熔断状态：停止自动重启
    if svc_state.get("status") == "circuit_open":
        return False

    if is_in_cooldown(svc_state):
        print(f"  [SKIP] {svc} cooldown ({COOLDOWN_SEC}s)")
        return False

    # 检查外部干扰：端口被非托管进程占用则拒绝重启
    port = "8765" if svc == "be" else "5173"
    port_owner = _get_port_owner(port)
    managed_pid = _managed_pids.get(svc)
    if port_owner and managed_pid and port_owner != managed_pid:
        owner_name = _get_process_name(port_owner)
        print(
            f"  [SECURITY] {svc} port {port} occupied by external PID={port_owner} ({owner_name}). "
            f"Managed PID={managed_pid}. Refusing to restart — external interference detected."
        )
        svc_state["status"] = "interference"
        svc_state["last_error"] = f"port taken by PID={port_owner} ({owner_name})"
        save_state(state)
        return False

    svc_state["status"] = "starting"
    save_state(state)

    try:
        ok, exit_detail = restart_service(svc)
    except Exception as e:
        ok = False
        exit_detail = f"exception: {e}"
        print(f"  [ERROR] restart {svc}: {e}")

    if ok:
        svc_state["last_restart_ts"] = datetime.now(timezone.utc).isoformat()
        svc_state["consecutive_failures"] = 0
        svc_state["last_failure_ts"] = None
        svc_state["status"] = "running"
        svc_state["last_error"] = None
        save_state(state)
        return True

    # 失败：累计计数 + 熔断判定
    svc_state["consecutive_failures"] += 1
    svc_state["last_failure_ts"] = datetime.now(timezone.utc).isoformat()
    svc_state["last_error"] = exit_detail
    failures = svc_state["consecutive_failures"]

    if failures >= CIRCUIT_BREAKER_THRESHOLD:
        svc_state["status"] = "circuit_open"
        save_state(state)
        print(f"{tag} {'!' * 40}")
        print(f"{tag} [CIRCUIT-OPEN] {svc} failed {failures} times. Auto-restart SUSPENDED.")
        print(f"{tag} [CIRCUIT-OPEN] Last error: {exit_detail[:200]}")
        # 输出诊断日志
        if svc == "fe":
            log_tail = _read_log_tail(str(LOG_DIR / "frontend.log"))
            print(f"{tag} [DIAG] fe log tail:\n{log_tail}")
        print(f"{tag} [CIRCUIT-OPEN] Manual recovery: python bin/supervisor.py restart {svc}")
        print(f"{tag} {'!' * 40}")
        return False

    svc_state["status"] = "failed"
    save_state(state)
    print(
        f"{tag} [FAIL] restart failed ({failures}/{CIRCUIT_BREAKER_THRESHOLD}). "
        f"Will retry. Error: {exit_detail[:200]}"
    )
    return False


# ── 服务监控线程 ──

def _monitor_service(svc: str):
    """子线程：周期性检查服务健康，诊断故障并自动尝试恢复。
    熔断状态下停止自动重启，每 60s 告警一次。
    """
    tag = f"[{svc.upper()}]"
    circuit_quiet_cycles = 0

    while True:
        try:
            time.sleep(STATUS_INTERVAL)
            alive = check_health(svc)

            with _state_lock:
                s = read_state()
                st = s.get(svc, {}).get("status", "?")

            # ── 熔断状态：不刷屏，每 60s 告警一次 ──
            if not alive and st == "circuit_open":
                circuit_quiet_cycles += 1
                if circuit_quiet_cycles >= CIRCUIT_ALERT_CYCLES:
                    circuit_quiet_cycles = 0
                    print(
                        f"{tag} [CIRCUIT-OPEN] still offline. Auto-restart suspended. "
                        f"Manual: python bin/supervisor.py restart {svc}"
                    )
                continue
            circuit_quiet_cycles = 0

            ts = datetime.now().strftime("%H:%M:%S")
            label = "ONLINE" if alive else "OFFLINE"
            print(f"{tag} {ts} | {label} ({st})")

            if alive:
                if st != "running":
                    with _state_lock:
                        s = read_state()
                        svc_state = get_svc_state(s, svc)
                        svc_state["status"] = "running"
                        save_state(s)
                continue

            # ── 离线处理 ──
            managed_pid = _managed_pids.get(svc)

            # 诊断：为什么离线？
            _diagnose_service(svc, managed_pid)

            # 外部干扰检测：端口被非托管进程占用 → 跳过重启
            port = "8765" if svc == "be" else "5173"
            port_owner = _get_port_owner(port)
            if port_owner and managed_pid and port_owner != managed_pid:
                with _state_lock:
                    s = read_state()
                    svc_state = get_svc_state(s, svc)
                    owner_name = _get_process_name(port_owner)
                    svc_state["status"] = "interference"
                    svc_state["last_error"] = f"port taken by PID={port_owner} ({owner_name})"
                    save_state(s)
                print(
                    f"{tag} [SECURITY] External PID={port_owner} ({owner_name}) occupies port. "
                    f"Managed PID={managed_pid}. Skipping restart."
                )
                continue

            # 正常离线：更新状态并尝试恢复
            if st in ("running", "stopped", "failed", "unknown"):
                with _state_lock:
                    s = read_state()
                    svc_state = get_svc_state(s, svc)
                    if st in ("running",):
                        svc_state["status"] = "stopped"
                        print(f"{tag} {st} -> stopped (unexpected)")
                        save_state(s)
                    elif st == "unknown":
                        svc_state["status"] = "stopped"
                        save_state(s)

                    print(f"{tag} offline, attempting restart...")
                    _attempt_restart(svc, s, reason="auto-recovery")

        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"{tag} [MONITOR-ERROR] {e}")


# ── 主循环 ──

def main():
    # 无参默认走 --reset（杀旧实例 + 清状态），避免残留旧 supervisor
    reset = len(sys.argv) <= 1 or "--reset" in sys.argv
    print("=" * 40)
    print(" ShuXia Process Supervisor (Python)")
    print("=" * 40)
    print(f"  PID:      {os.getpid()}")
    print(f"  Root:     {ROOT}")
    print(f"  Poll:     {POLL_INTERVAL}s")
    print(f"  Cooldown: {COOLDOWN_SEC}s")
    print(f"  Protection: interference detection + PID tracking")
    print("=" * 40)

    if not START_PS1.exists():
        print(f"[FATAL] start.ps1 not found at {START_PS1}")
        sys.exit(1)

    # ── 实例锁：PID 文件 + 进程扫描双重检查 ──
    # 1. 读 PID 文件
    old_pid_from_file: int | None = None
    if PID_FILE.exists():
        try:
            old_pid_from_file = int(PID_FILE.read_text(encoding="utf-8").strip())
            if old_pid_from_file == os.getpid():
                old_pid_from_file = None
        except (ValueError, FileNotFoundError):
            old_pid_from_file = None

    # 2. 扫描进程列表兜底（PID 文件丢失/损坏时仍能检测）
    scanned_pids = _find_other_supervisors()

    # 3. 合并：PID 文件记录的 + 扫描到的
    all_old_pids: set[int] = set(scanned_pids)
    if old_pid_from_file and _check_process_alive(old_pid_from_file):
        all_old_pids.add(old_pid_from_file)

    if all_old_pids:
        pid_list = sorted(all_old_pids)
        if reset:
            print(f"[KILL] Found {len(pid_list)} old supervisor(s): {pid_list}")
            failed_kills: list[int] = []
            for pid in pid_list:
                print(f"[KILL] Stopping supervisor PID={pid}...")
                if _kill_process(pid):
                    print(f"[KILL] PID={pid} terminated")
                else:
                    print(f"[KILL] FAILED to kill PID={pid}")
                    failed_kills.append(pid)
            if failed_kills:
                print(f"[FATAL] Could not kill: {failed_kills}. Refusing to start.")
                sys.exit(1)
            time.sleep(1)
        else:
            print(f"[FATAL] Another supervisor is already running: PIDs={pid_list}")
            print(f"        Use --reset to auto-kill, or delete {PID_FILE} if stale.")
            sys.exit(1)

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
    """直接重启服务并显示输出（不走消息队列）。service 可以是 be/fe/all。
    手动 restart 会清除熔断状态。
    """
    # 清除熔断状态，让用户能手动恢复
    state = read_state()
    svcs_to_clear = ("be", "fe") if service == "all" else (service,)
    for svc in svcs_to_clear:
        svc_state = get_svc_state(state, svc)
        if svc_state.get("status") == "circuit_open":
            print(f"[CLEAR] {svc} circuit_open -> cleared (manual restart)")
        svc_state["consecutive_failures"] = 0
        svc_state["status"] = "starting"
    save_state(state)

    if service == "all":
        for svc in ("be", "fe"):
            _restart_one(svc, reason)
        return
    if service not in ("be", "fe"):
        print(f"[ERROR] invalid service: {service}, must be be/fe/all")
        sys.exit(1)
    _restart_one(service, reason)


def _restart_one(service: str, reason: str = ""):
    """重启单个服务。FE 走直接启动，BE 走 start.ps1。"""
    safe_reason = reason.encode("ascii", "replace").decode("ascii") if reason else "manual"
    print(f"[RESTART] {service} -- {safe_reason}")
    print("=" * 40)

    if check_port(service):
        print(f"[STOP] {service} is running, stopping...")
        subprocess.run(
            ["powershell", "-NoProfile", "-File", str(START_PS1), "stop"],
            timeout=STOP_TIMEOUT,
        )

    if service == "fe":
        print(f"[START] launching vite directly...")
        fe_proc, fe_log_path, start_err = _start_fe()
        if start_err:
            print(f"[ERROR] {start_err}")
            return
        if fe_proc:
            try:
                fe_proc.wait(timeout=START_WATCH_SEC)
                log_tail = _read_log_tail(fe_log_path)
                print(f"[FAIL] vite crashed (exit={fe_proc.returncode})")
                print(f"--- log tail ---\n{log_tail}\n--- end ---")
            except subprocess.TimeoutExpired:
                if wait_health(service, HEALTH_TIMEOUT):
                    print(f"[OK] FE healthy on :5173")
                else:
                    log_tail = _read_log_tail(fe_log_path)
                    print(f"[FAIL] FE not responding after {HEALTH_TIMEOUT}s")
                    print(f"--- log tail ---\n{log_tail}\n--- end ---")
        return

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
