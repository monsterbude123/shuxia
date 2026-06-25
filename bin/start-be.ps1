# ── 书侠 ShuXia — 启动后端（非阻塞） ──
# 用法: powershell -File bin/start-be.ps1
param([switch]$Wait)

$ROOT = "$PSScriptRoot\.."
$BACKEND = "$ROOT\backend"
$VENV_PY = "$BACKEND\.venv\Scripts\python.exe"

if (-not (Test-Path $VENV_PY)) {
    Write-Host "[FAIL] .venv not found, run: cd backend && uv sync"
    exit 1
}

# 检查是否已在运行
try {
    $null = Invoke-RestMethod -Uri "http://127.0.0.1:8765/api/health" -Method Get -TimeoutSec 2
    Write-Host "[OK] Backend already running on :8765"
    exit 0
} catch {}

Write-Host "[+] Starting backend on :8765..."
$proc = Start-Process -FilePath $VENV_PY `
    -ArgumentList "-B", "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8765", "--log-level", "warning" `
    -NoNewWindow -PassThru -WorkingDirectory $BACKEND

if ($Wait) {
    Write-Host "[*] Waiting for backend to be ready..."
    for ($i=0; $i -lt 15; $i++) {
        Start-Sleep -Seconds 2
        try {
            $r = Invoke-RestMethod -Uri "http://127.0.0.1:8765/api/health" -Method Get -TimeoutSec 3
            Write-Host "[OK] Backend ready (v$($r.version))"
            exit 0
        } catch {}
        Write-Host -NoNewline "."
    }
    Write-Host "`n[WARN] Backend may still be starting..."
} else {
    Write-Host "[OK] Backend starting (PID: $($proc.Id))"
    Write-Host "      Check: powershell -File bin/health.ps1"
}
