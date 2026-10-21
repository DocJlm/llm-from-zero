$ErrorActionPreference = 'Stop'
$taskRoot = 'D:\零基础入门大模型'
$taskProof = Join-Path $taskRoot 'research/glm-formal-v1'
if (Get-NetTCPConnection -LocalPort 4198 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 4198 is already in use' }
if (Test-Path -LiteralPath (Join-Path $taskProof 'preview-process.json')) { throw 'Existing process record must be resolved first' }
$taskNode = (Get-Command node.exe).Source
$taskPreview = Start-Process -FilePath $taskNode -ArgumentList @('node_modules/vite/bin/vite.js','preview','--config','preview.config.mjs','--port','4198','--strictPort') -WorkingDirectory $taskRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $taskProof 'preview.stdout.log') -RedirectStandardError (Join-Path $taskProof 'preview.stderr.log')
@{pid=$taskPreview.Id;startUtcTicks=$taskPreview.StartTime.ToUniversalTime().Ticks;port=4198;command='node vite preview --config preview.config.mjs --port 4198 --strictPort'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $taskProof 'preview-process.json') -Encoding utf8
Get-Content -LiteralPath (Join-Path $taskProof 'preview-process.json')
