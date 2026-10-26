$ErrorActionPreference = 'Stop'
$previewRoot = 'D:\零基础入门大模型'
$previewDir = Join-Path $previewRoot 'research\seed-vision-formal-v1'
$buildState = Get-Content -LiteralPath (Join-Path $previewDir 'build-v1.status.json') -Raw | ConvertFrom-Json
if ($buildState.exit_code -ne 0) { throw 'Production build has not passed.' }
if (Test-Path -LiteralPath (Join-Path $previewDir 'preview-process-v2.json')) { throw 'Preview already has a recorded process; inspect it first.' }
if (Get-NetTCPConnection -LocalPort 4225 -State Listen -ErrorAction SilentlyContinue) { throw 'Port4225 is already occupied; no process was stopped.' }
$previewProc = Start-Process -FilePath 'C:\nvm4w\nodejs\node.exe' -ArgumentList @('node_modules/vite/bin/vite.js','preview','--config','preview.config.mjs','--host','127.0.0.1','--port','4225','--strictPort') -WorkingDirectory $previewRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $previewDir 'preview-v2.stdout.log') -RedirectStandardError (Join-Path $previewDir 'preview-v2.stderr.log') -PassThru
$previewRecord = @{pid=$previewProc.Id; started=$previewProc.StartTime.ToUniversalTime().ToString('o'); port=4225; host='127.0.0.1'; kind='local_Vite_preview'; cwd=$previewRoot}
$previewRecord | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $previewDir 'preview-process-v2.json') -Encoding utf8
$previewRecord | ConvertTo-Json
