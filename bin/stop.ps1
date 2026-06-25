# ── 书侠 ShuXia — 停止所有服务 ──
# 用法: powershell -File bin/stop.ps1

Write-Host "[-] Stopping ShuXia services..."

$stopped = $false
Get-Process -Name "python" -ErrorAction SilentlyContinue | ForEach-Object {
    $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine 2>$null
    if ($cmd -match "uvicorn" -or $cmd -match "main:app") {
        Write-Host "  Stopping Python/PID:$($_.Id)..."
        Stop-Process -Id $_.Id -Force
        $stopped = $true
    }
}
Get-Process -Name "node" -ErrorAction SilentlyContinue | ForEach-Object {
    $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine 2>$null
    if ($cmd -match "vite") {
        Write-Host "  Stopping Node/PID:$($_.Id)..."
        Stop-Process -Id $_.Id -Force
        $stopped = $true
    }
}

if (-not $stopped) {
    Write-Host "  (no ShuXia processes found)"
}

# 清理端口
$ports = @(8765, 5173)
foreach ($p in $ports) {
    $conn = Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue | Where-Object { $_.State -eq 'Listen' }
    if ($conn) {
        Write-Host "  Force-closing port :$p..."
        Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "[OK] All stopped"
