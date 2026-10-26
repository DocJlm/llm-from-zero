$ErrorActionPreference = 'Stop'
$taskRoot = 'D:\零基础入门大模型'
$taskStage = Join-Path $taskRoot 'research\seed-prover-formal-v1'
$taskRecord = Get-Content -LiteralPath (Join-Path $taskStage 'preview-process.json') -Raw | ConvertFrom-Json
$taskExisting = Get-CimInstance Win32_Process -Filter "ProcessId = $($taskRecord.pid)"
if ($taskExisting) {
  if ($taskExisting.Name -ne 'node.exe' -or $taskExisting.CommandLine -notmatch 'preview.config.mjs' -or $taskExisting.CommandLine -notmatch '4224') { throw 'PID no longer identifies this preview; do not stop it.' }
  Stop-Process -Id $taskRecord.pid
}
$taskRemaining = Get-Process -Id $taskRecord.pid -ErrorAction SilentlyContinue
if ($taskRemaining) { throw 'Preview is still running' }
@{pid=$taskRecord.pid;port=4224;preview_stopped=$true;stopped=(Get-Date).ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $taskStage 'preview-stop.json') -Encoding utf8
'Preview stopped after verifying its process identity.'
