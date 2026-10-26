$ErrorActionPreference = 'Stop'
$taskRoot = 'D:\零基础入门大模型'
$taskStage = Join-Path $taskRoot 'research\seed-prover-formal-v1'
if (Get-NetTCPConnection -LocalPort 4224 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 4224 is already occupied; inspect before starting.' }
$taskProc = Start-Process -FilePath 'C:\nvm4w\nodejs\node.exe' -ArgumentList @('node_modules/vite/bin/vite.js','preview','--config','preview.config.mjs','--port','4224','--strictPort') -WorkingDirectory $taskRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $taskStage 'preview.stdout.log') -RedirectStandardError (Join-Path $taskStage 'preview.stderr.log')
@{pid=$taskProc.Id;port=4224;kind='local_Vite_preview';started=(Get-Date).ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $taskStage 'preview-process.json') -Encoding utf8
$taskProc.Id
