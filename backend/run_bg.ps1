$ErrorActionPreference = "Stop"
Set-Location "\backend"
$env:PYTHONUNBUFFERED = 1
& ".\.venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8765 --log-level warning *>&1 | Out-File "uvicorn.log"
