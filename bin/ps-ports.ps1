param([string]$Action = "check")

$ports = @(8765, 5173)
$foundAny = $false

foreach ($port in $ports) {
    $line = netstat -ano | Select-String ":$port\s" | Select-String "LISTENING"
    if ($line) {
        $id = ($line -split '\s+')[-1]
        $foundAny = $true
        switch ($Action) {
            "kill"   { 
                taskkill /F /PID $id *>$null
                Write-Host "  Killing port $port (PID: $id)"
            }
            "check"  { Write-Host "  Port $port (PID: $id) in use" }
            "status" { Write-Host "  [ON]  Port $port (PID: $id)" }
        }
    } else {
        switch ($Action) {
            "check"  { Write-Host "  Port $port free" }
            "status" { Write-Host "  [OFF] Port $port" }
            "kill"   { Write-Host "  Port $port free" }
        }
    }
}

if (-not $foundAny -and $Action -eq "kill") {
    Write-Host "  No services running"
}

exit 0
