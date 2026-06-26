# RemindImpact — Trae PreToolUse Hook
# 编辑文件前提醒 Agent 先跑 impact analysis
# 配置于 .trae/hooks.json → PreToolUse，matcher: "write_to_file|replace_in_file"

$projectRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))

# 获取 hook 传入的参数（文件路径信息由 Trae 传入）
$toolArgs = $env:TRAE_TOOL_ARGS
$toolName = $env:TRAE_TOOL_NAME

Write-Host "[PRE-EDIT] 即将执行: $toolName"
Write-Host "[PRE-EDIT] 提醒: 编辑前必须完成 gitnexus_impact() 影响分析"
Write-Host "[PRE-EDIT] 如未执行 impact analysis，请先取消本次编辑。"

# 非阻断 — 仅提醒
exit 0
