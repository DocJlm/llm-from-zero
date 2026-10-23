$taskPreview = Get-Content -LiteralPath 'research/hunyuan-dense-a13b-formal-v1/preview-owner.json' -Raw | ConvertFrom-Json
if ($taskPreview.port -ne 4207 -or $taskPreview.cwd -ne 'D:\零基础入门大模型') { throw 'Unexpected preview owner record' }
$taskProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $($taskPreview.pid)"
if (-not $taskProcess -or $taskProcess.Name -ne 'node.exe' -or $taskProcess.CommandLine -notlike '*node_modules/vite/bin/vite.js*preview*--port 4207 --strictPort*') { throw 'Live process identity mismatch' }
Stop-Process -Id $taskPreview.pid -ErrorAction Stop
Wait-Process -Id $taskPreview.pid -ErrorAction SilentlyContinue
$taskListeners = @(Get-NetTCPConnection -LocalPort 4207 -State Listen -ErrorAction SilentlyContinue)
if ($taskListeners.Count -ne 0) { throw 'Owned port remains listening' }
[ordered]@{ passed = $true; pid = $taskPreview.pid; command_verified_before_stop = $taskProcess.CommandLine; own_preview_only = $true; listener_after = $taskListeners.Count; new_browser_closed = $true } | ConvertTo-Json | Set-Content -LiteralPath 'research/hunyuan-dense-a13b-formal-v1/preview-shutdown.json' -Encoding utf8
Write-Output 'Owned preview stopped; port 4207 no longer listening'
