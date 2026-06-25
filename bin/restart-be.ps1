$ROOT = "$PSScriptRoot\.."
$BACKEND = "$ROOT\backend"
$VENV_PY = "$BACKEND\.venv\Scripts\python.exe"

Write-Host "[1/4] Killing old..."
Get-Process -Name "python" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

Write-Host "[2/4] Clearing pycache for engine/graph..."
Get-ChildItem -Path "$BACKEND\engine\graph" -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue | ForEach-Object {
    Get-ChildItem $_.FullName -Filter "chapter_writing_nodes*" -ErrorAction SilentlyContinue | Remove-Item -Force
    Get-ChildItem $_.FullName -Filter "subculture_importer*" -ErrorAction SilentlyContinue | Remove-Item -Force
}
Write-Host "  Done"

Write-Host "[3/4] Starting backend..."
Start-Process -FilePath $VENV_PY -ArgumentList "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8765" -NoNewWindow -PassThru -WorkingDirectory $BACKEND
Start-Sleep -Seconds 4

Write-Host "[4/4] Health check..."
try { $r = Invoke-RestMethod -Uri "http://127.0.0.1:8765/api/health" -Method Get -TimeoutSec 5; Write-Host "OK v$($r.version)" } catch { Write-Host "FAIL: $_" }
