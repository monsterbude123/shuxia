# ── 书侠 ShuXia — 健康检查 ──
# 用法: powershell -File bin/health.ps1
$BE = "http://127.0.0.1:8765"
$FE = "http://127.0.0.1:5173"

Write-Host "ShuXia Health Check" -ForegroundColor Cyan
Write-Host "==================="

# Backend
try {
    $r = Invoke-RestMethod -Uri "$BE/api/health" -Method Get -TimeoutSec 5
    Write-Host "  Backend :8765  [OK] v$($r.version)" -ForegroundColor Green
} catch {
    Write-Host "  Backend :8765  [OFF]" -ForegroundColor Red
}

# Frontend
try {
    $null = Invoke-RestMethod -Uri $FE -Method Get -TimeoutSec 5
    Write-Host "  Frontend :5173 [OK]" -ForegroundColor Green
} catch {
    Write-Host "  Frontend :5173 [OFF]" -ForegroundColor Red
}

# Port usage
Write-Host ""
Write-Host "Port usage:"
$ports = @(8765, 5173)
foreach ($p in $ports) {
    $conn = Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue | Where-Object { $_.State -eq 'Listen' }
    if ($conn) {
        $proc = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
        Write-Host "  :$p -> $($proc.ProcessName) (PID: $($conn.OwningProcess))"
    } else {
        Write-Host "  :$p -> (free)"
    }
}
