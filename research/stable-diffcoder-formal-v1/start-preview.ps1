$ErrorActionPreference = 'Stop'
$taskRoot = 'D:\零基础入门大模型'
$stageRoot = Join-Path $taskRoot 'research\stable-diffcoder-formal-v1'
$buildStatus = Get-Content -LiteralPath (Join-Path $stageRoot 'build-v1.status.json') -Raw | ConvertFrom-Json
if ($buildStatus.exit_code -ne 0) { throw 'Production build did not pass' }
if (Get-NetTCPConnection -LocalPort 4222 -ErrorAction SilentlyContinue) { throw 'Port 4222 is already occupied' }
$nodePath = 'C:\nvm4w\nodejs\node.exe'
$preview = Start-Process -FilePath $nodePath -ArgumentList @('node_modules/vite/bin/vite.js', 'preview', '--config', 'preview.config.mjs', '--host', '127.0.0.1', '--port', '4222', '--strictPort') -WorkingDirectory $taskRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $stageRoot 'preview.stdout.log') -RedirectStandardError (Join-Path $stageRoot 'preview.stderr.log') -PassThru
$record = @{ pid = $preview.Id; started_at = $preview.StartTime.ToUniversalTime().ToString('o'); port = 4222; workdir = $taskRoot; browser_session = 'stableblock' }
$record | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $stageRoot 'preview-process.json') -Encoding utf8
$record | ConvertTo-Json
