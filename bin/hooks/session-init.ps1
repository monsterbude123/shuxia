# SessionInit — Trae SessionStart Hook
# 会话启动时注入项目铁律和架构约束到 Agent 上下文
# 配置于 .trae/hooks.json → SessionStart 事件

$projectRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
$agentsMd = Join-Path $projectRoot "AGENTS.MD"

Write-Host "=== 项目上下文注入 (SessionInit) ==="

# GitNexus 索引状态
$gitnexusIndex = Join-Path $projectRoot ".gitnexus"
if (Test-Path $gitnexusIndex) {
    Write-Host "[GITNEXUS] 索引可用，run 'npx gitnexus status' 获取详情"
    Write-Host "  - 编辑任何 symbol 前必须: gitnexus_impact('symbolName')"
    Write-Host "  - 提交前必须: gitnexus_detect_changes()"
} else {
    Write-Host "[GITNEXUS] 索引不可用，请先运行 'npx gitnexus analyze'"
}

# 项目铁律（精简版，完整见 AGENTS.MD）
Write-Host ""
Write-Host "=== 铁律（6条） ==="
Write-Host "1. NEVER edit code without gitnexus_impact() first"
Write-Host "2. NEVER commit without gitnexus_detect_changes()"
Write-Host "3. NEVER write production code without a failing test (TDD RED first)"
Write-Host "4. NEVER implement without approved Spec"
Write-Host "5. NEVER over-engineer — ponytail first"
Write-Host "6. NEVER skip documentation sync — Doc First, Code Second"

# 后端状态检查
Write-Host ""
Write-Host "=== 服务状态 ==="
try {
    $health = Invoke-RestMethod -Uri "http://localhost:8765/api/health" -TimeoutSec 3 -ErrorAction Stop
    Write-Host "[BACKEND] ONLINE — version $($health.version)"
} catch {
    Write-Host "[BACKEND] OFFLINE — run 'powershell -File bin/start.ps1' 启动"
}

try {
    $frontend = Invoke-WebRequest -Uri "http://localhost:5173" -TimeoutSec 3 -ErrorAction Stop
    Write-Host "[FRONTEND] ONLINE"
} catch {
    Write-Host "[FRONTEND] OFFLINE"
}

Write-Host "=========================================="
exit 0
