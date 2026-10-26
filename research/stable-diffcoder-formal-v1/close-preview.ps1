$ErrorActionPreference = 'Stop'
$taskRoot = 'D:\零基础入门大模型'
$stageRoot = Join-Path $taskRoot 'research\stable-diffcoder-formal-v1'
$record = Get-Content -LiteralPath (Join-Path $stageRoot 'preview-process.json') -Raw | ConvertFrom-Json
$closeLog = Get-Content -LiteralPath (Join-Path $stageRoot 'browser-close-v1.log') -Raw
if ($closeLog -notmatch 'closed') { throw 'Browser closure not confirmed' }
$preview = Get-Process -Id $record.pid -ErrorAction SilentlyContinue
if ($preview) {
    $identity = Get-CimInstance Win32_Process -Filter "ProcessId = $($record.pid)"
    if ($identity.CommandLine -notlike '*vite.js*preview*4222*') { throw 'Preview process identity differs' }
    if ($preview.StartTime.ToUniversalTime().Ticks -ne ([datetime]$record.started_at).ToUniversalTime().Ticks) { throw 'Preview process start time differs' }
    Stop-Process -Id $record.pid
    $preview.WaitForExit(5000) | Out-Null
}
if (Get-Process -Id $record.pid -ErrorAction SilentlyContinue) { throw 'Preview is still running' }
if (Get-NetTCPConnection -LocalPort 4222 -State Listen -ErrorAction SilentlyContinue) { throw 'Preview port still listening' }
@{ preview_closed = $true; browser_closed = $true; preview_pid = $record.pid; browser_session = 'stableblock'; port = 4222; browser_evidence = 'browser-close-v1.log' } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stageRoot 'closure.json') -Encoding utf8
Get-Content -LiteralPath (Join-Path $stageRoot 'closure.json')
