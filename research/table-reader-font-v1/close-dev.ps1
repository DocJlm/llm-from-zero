$ErrorActionPreference='Stop'
$record=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'dev-process.json') -Raw -Encoding utf8 | ConvertFrom-Json
$target=Get-CimInstance Win32_Process -Filter "ProcessId=$($record.pid)"
if ($target.CommandLine -notlike '*vitepress*dev*4229*') { throw 'Dev process identity changed' }
Stop-Process -Id $record.pid
Start-Sleep -Milliseconds 300
if (Get-Process -Id $record.pid -ErrorAction SilentlyContinue) { throw 'Dev still alive' }
if (Get-NetTCPConnection -LocalPort 4229 -State Listen -ErrorAction SilentlyContinue) { throw 'Dev port still listening' }
@{passed=$true;pid=$record.pid;port=4229;process_exited=$true;port_closed=$true} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'dev-closure.json') -Encoding utf8
