# ── 书侠 ShuXia — 一键启停 ──
# 用法:
#   powershell -File bin/start.ps1              → 启动全部
#   powershell -File bin/start.ps1 be           → 仅后端
#   powershell -File bin/start.ps1 fe           → 仅前端
#   powershell -File bin/start.ps1 stop         → 停止全部
#   powershell -File bin/start.ps1 restart      → 重启全部
#   powershell -File bin/start.ps1 status       → 查看状态

param(
    [ValidateSet("", "be", "fe", "stop", "restart", "status")]
    [string]$Action = ""
)

$ROOT = "$PSScriptRoot\.."
$BACKEND = "$ROOT\backend"
$FRONTEND = "$ROOT\frontend"
$LOG_DIR = "$ROOT\logs"
$BE_LOG = "$LOG_DIR\backend.log"
$FE_LOG = "$LOG_DIR\frontend.log"
$VENV_PY = "$BACKEND\.venv\Scripts\python.exe"
$BE_PORT = 8765
$FE_PORT = 5173

# ── helpers ──

function Kill-Port($port) {
    $conn = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue | Where-Object { $_.State -eq 'Listen' }
    if ($conn) {
        Write-Host "  Stopping PID:$($conn.OwningProcess) on :$port..."
        Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 500
    }
}

function Kill-ShuXia {
    Write-Host "[-] Stopping all ShuXia processes..."
    $stopped = $false
    Get-Process -Name "python*" -ErrorAction SilentlyContinue | ForEach-Object {
        try {
            $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)" -ErrorAction Stop).CommandLine
            if ($cmd -match "uvicorn|main:app") {
                Write-Host "  Stopping Python/PID:$($_.Id)..."
                Stop-Process -Id $_.Id -Force
                $stopped = $true
            }
        } catch {}
    }
    Kill-Port $BE_PORT
    Kill-Port $FE_PORT

    Get-Process -Name "node" -ErrorAction SilentlyContinue | ForEach-Object {
        try {
            $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)" -ErrorAction Stop).CommandLine
            if ($cmd -match "vite" -and $cmd -match "$FRONTEND") {
                Write-Host "  Stopping Node/Vite PID:$($_.Id)..."
                Stop-Process -Id $_.Id -Force
                $stopped = $true
            }
        } catch {}
    }

    if (-not $stopped) { Write-Host "  (no running processes)" }
    Write-Host "[OK] Stopped`n"
}

function Test-Backend {
    try { $r = Invoke-RestMethod -Uri "http://127.0.0.1:$BE_PORT/api/health" -TimeoutSec 3; return $r } catch { return $null }
}

function Test-Frontend {
    try {
        $r = Invoke-WebRequest -Uri "http://127.0.0.1:$FE_PORT" -TimeoutSec 3 -UseBasicParsing
        return $r.StatusCode -eq 200
    } catch { return $false }
}

function Start-Backend {
    if (Test-Backend) {
        Write-Host "[OK] Backend already running on :$BE_PORT ($(Test-Backend).version)"
        return
    }
    if (-not (Test-Path $VENV_PY)) { Write-Host "[FAIL] .venv not found, run: cd backend && uv sync"; return }

    Write-Host "[+] Starting backend..."
    if (-not (Test-Path $LOG_DIR)) { New-Item -ItemType Directory -Path $LOG_DIR -Force | Out-Null }
    $proc = Start-Process -FilePath $VENV_PY `
        -ArgumentList "-B", "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "$BE_PORT", "--log-level", "warning" `
        -NoNewWindow -PassThru -WorkingDirectory $BACKEND `
        -RedirectStandardOutput $BE_LOG -RedirectStandardError "$LOG_DIR\backend_error.log"
    Write-Host "  PID: $($proc.Id) | log: $BE_LOG"

    # wait for ready
    Write-Host -NoNewline "  Waiting"
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 1500
        Write-Host -NoNewline "."
        $h = Test-Backend
        if ($h) { Write-Host "`n[OK] Backend ready (v$($h.version))"; return }
    }
    Write-Host "`n[WARN] Backend not responding, check logs"
}

function Start-Frontend {
    if (Test-Frontend) {
        Write-Host "[OK] Frontend already running on :$FE_PORT"
        return
    }
    if (-not (Test-Path "$FRONTEND\node_modules")) { Write-Host "[WARN] node_modules not found, run: cd frontend && npm install" }

    Write-Host "[+] Starting frontend..."
    if (-not (Test-Path $LOG_DIR)) { New-Item -ItemType Directory -Path $LOG_DIR -Force | Out-Null }
    $proc = Start-Process -FilePath "cmd" `
        -ArgumentList "/c", "npx", "vite", "--host", "127.0.0.1", "--port", "$FE_PORT" `
        -NoNewWindow -PassThru -WorkingDirectory $FRONTEND `
        -RedirectStandardOutput $FE_LOG -RedirectStandardError "$LOG_DIR\frontend_error.log"
    Write-Host "  PID: $($proc.Id) | log: $FE_LOG"

    Write-Host -NoNewline "  Waiting"
    for ($i = 0; $i -lt 15; $i++) {
        Start-Sleep -Milliseconds 1000
        Write-Host -NoNewline "."
        if (Test-Frontend) { Write-Host "`n[OK] Frontend ready"; return }
    }
    Write-Host "`n[WARN] Frontend not responding, check logs"
}

# ── main ──

switch ($Action) {
    "stop" {
        Kill-ShuXia
        exit 0
    }
    "restart" {
        Kill-ShuXia
        Start-Sleep -Seconds 1
        Start-Backend
        Start-Frontend
        Write-Host "`n=== 服务已就绪 ==="
        Write-Host "  前端: http://127.0.0.1:${FE_PORT}/"
        Write-Host "  后端: http://127.0.0.1:${BE_PORT}/"
        Write-Host "  API:  http://127.0.0.1:${BE_PORT}/api/health`n"
        exit 0
    }
    "status" {
        $be = Test-Backend
        $fe = Test-Frontend
        Write-Host "=== 书侠 ShuXia 状态 ==="
        Write-Host "  后端 :$BE_PORT — $(if ($be) { "ONLINE v$($be.version)" } else { "OFFLINE" })"
        Write-Host "  前端 :$FE_PORT — $(if ($fe) { "ONLINE" } else { "OFFLINE" })`n"
        exit 0
    }
    "be" {
        Start-Backend
        exit 0
    }
    "fe" {
        Start-Frontend
        exit 0
    }
    default {
        # start all
        Start-Backend
        Start-Frontend
        Write-Host "`n=== 服务已就绪 ==="
        Write-Host "  前端: http://127.0.0.1:${FE_PORT}/"
        Write-Host "  后端: http://127.0.0.1:${BE_PORT}/"
        Write-Host "  API:  http://127.0.0.1:${BE_PORT}/api/health`n"
        exit 0
    }
}
