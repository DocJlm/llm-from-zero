$ErrorActionPreference='Stop'
$root='D:\零基础入门大模型'
$dir=Join-Path $root 'research\seed-video-formal-v1'
$build=Get-Content -LiteralPath (Join-Path $dir 'build-v1.status.json') -Raw | ConvertFrom-Json
if ($build.exit_code -ne 0) { throw 'Build did not pass' }
if (Get-NetTCPConnection -LocalPort 4227 -State Listen -ErrorAction SilentlyContinue) { throw 'Port already owned' }
$record=Join-Path $dir 'preview-process.json'
if (Test-Path -LiteralPath $record) { throw 'Existing process record' }
$process=Start-Process -FilePath 'C:\nvm4w\nodejs\node.exe' -ArgumentList @('node_modules/vite/bin/vite.js','preview','--config','preview.config.mjs','--port','4227','--strictPort') -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $dir 'preview.stdout.log') -RedirectStandardError (Join-Path $dir 'preview.stderr.log') -PassThru
@{pid=$process.Id;port=4227;workspace=$root;command='node_modules/vite/bin/vite.js preview --config preview.config.mjs --port 4227 --strictPort';started=(Get-Date).ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath $record -Encoding utf8
Get-Content -LiteralPath $record
