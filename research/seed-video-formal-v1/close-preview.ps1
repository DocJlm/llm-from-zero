$ErrorActionPreference='Stop'
$dir='D:\零基础入门大模型\research\seed-video-formal-v1'
$record=Get-Content -LiteralPath (Join-Path $dir 'preview-process.json') -Raw | ConvertFrom-Json
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($record.pid)"
if (!$process -or $process.CommandLine -notlike '*node_modules/vite/bin/vite.js preview --config preview.config.mjs --port 4227 --strictPort*') { throw 'Preview identity mismatch' }
$listener=Get-NetTCPConnection -LocalPort 4227 -State Listen
if ($listener.OwningProcess -ne $record.pid) { throw 'Port not owned by preview' }
Stop-Process -Id $record.pid
Wait-Process -Id $record.pid -Timeout 10 -ErrorAction SilentlyContinue
if (Get-NetTCPConnection -LocalPort 4227 -State Listen -ErrorAction SilentlyContinue) { throw 'Port still open' }
@{passed=$true;pid=$record.pid;command=$process.CommandLine;owned_preview_stopped=$true;port=4227;port_closed=$true;checked_at=(Get-Date).ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $dir 'preview-closure.json') -Encoding utf8
Get-Content -LiteralPath (Join-Path $dir 'preview-closure.json')
