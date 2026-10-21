$ErrorActionPreference = 'Stop'
$taskProof = 'D:\零基础入门大模型\research\glm-formal-v1'
$taskRecord = Get-Content -LiteralPath (Join-Path $taskProof 'preview-process.json') -Raw | ConvertFrom-Json
$taskProcess = Get-Process -Id $taskRecord.pid -ErrorAction Stop
if ($taskProcess.StartTime.ToUniversalTime().Ticks -ne $taskRecord.startUtcTicks) { throw 'Process identity changed; will not stop' }
$taskBrowserLog = Get-Content -LiteralPath (Join-Path $taskProof 'browser-close.log') -Raw
if ($taskBrowserLog -notmatch 'closed') { throw 'Browser closure not confirmed' }
Stop-Process -Id $taskRecord.pid
$taskListening = [bool](Get-NetTCPConnection -LocalPort 4198 -State Listen -ErrorAction SilentlyContinue)
if ($taskListening) { throw 'Port 4198 still listening' }
@{stopped=$true;pid=$taskRecord.pid;verifiedStartUtcTicks=$taskRecord.startUtcTicks;browserClosed=$true;port4198Listening=$taskListening} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $taskProof 'cleanup.json') -Encoding utf8
Get-Content -LiteralPath (Join-Path $taskProof 'cleanup.json')
