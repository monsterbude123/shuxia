# Fullstack Acceptance Gate — Trae Stop Hook
# 任务结束前运行 typecheck + lint，不通过则 return exit 2 阻断 Agent 停止
# 配置于 .trae/hooks.json → Stop 事件，loop_limit=3

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
$frontendDir = Join-Path $projectRoot "frontend"

$failures = @()
$warnings = @()

# 1. 前端类型检查
Write-Host "[ACCEPTANCE] vue-tsc --noEmit ..."
Push-Location $frontendDir
try {
    $tscOutput = npx vue-tsc --noEmit 2>&1
    if ($LASTEXITCODE -ne 0) {
        $failures += "vue-tsc exited with code $LASTEXITCODE"
        Write-Host $tscOutput
    } else {
        Write-Host "[ACCEPTANCE] vue-tsc: PASS"
    }
} catch {
    $failures += "vue-tsc failed: $_"
} finally {
    Pop-Location
}

# 2. 前端 ESLint
Write-Host "[ACCEPTANCE] npm run lint ..."
Push-Location $frontendDir
try {
    npm run lint 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        $warnings += "ESLint has warnings/errors"
        Write-Host "[ACCEPTANCE] ESLint: WARN (non-zero exit, not blocking)"
    } else {
        Write-Host "[ACCEPTANCE] ESLint: PASS"
    }
} catch {
    $warnings += "ESLint failed: $_"
} finally {
    Pop-Location
}

# 3. GitNexus detect_changes（如果索引存在）
$gitnexusIndex = Join-Path $projectRoot ".gitnexus"
if (Test-Path $gitnexusIndex) {
    Write-Host "[ACCEPTANCE] gitnexus detect_changes ..."
    Push-Location $projectRoot
    try {
        npx gitnexus detect_changes 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) {
            $warnings += "gitnexus detect_changes returned non-zero"
        } else {
            Write-Host "[ACCEPTANCE] gitnexus detect_changes: PASS"
        }
    } catch {
        $warnings += "gitnexus detect_changes failed: $_"
    } finally {
        Pop-Location
    }
} else {
    Write-Host "[ACCEPTANCE] gitnexus index not found, skipping detect_changes"
}

# 报告
Write-Host ""
Write-Host "=== ACCEPTANCE GATE REPORT ==="
if ($failures.Count -eq 0) {
    Write-Host "BLOCKING: 0 failures"
} else {
    Write-Host "BLOCKING FAILURES ($($failures.Count)):"
    $failures | ForEach-Object { Write-Host "  ❌ $_" }
}

if ($warnings.Count -gt 0) {
    Write-Host "WARNINGS ($($warnings.Count)):"
    $warnings | ForEach-Object { Write-Host "  ⚠ $_" }
}
Write-Host "=============================="

if ($failures.Count -gt 0) {
    Write-Host ""
    Write-Host "[GATE] 门禁未通过。Agent 不得声称完成任务，请修复以上 ❌ 项后重试。"
    exit 2
}

Write-Host "[GATE] 全部通过 ✅"
exit 0
