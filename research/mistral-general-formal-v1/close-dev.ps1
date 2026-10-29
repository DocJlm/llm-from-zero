$ErrorActionPreference='Stop'
$record=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'dev-process-v1.json') -Raw -Encoding utf8 | ConvertFrom-Json
$target=Get-CimInstance Win32_Process -Filter "ProcessId=$($record.pid)"
if ($target.CommandLine -notlike '*vitepress*dev*4235*') { throw 'Dev process identity changed' }
if (@(Get-NetTCPConnection -LocalPort 4235 -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -ne $record.pid }).Count -gt 0) { throw 'Port owner differs' }
Stop-Process -Id $record.pid
Start-Sleep -Milliseconds 300
if (Get-Process -Id $record.pid -ErrorAction SilentlyContinue) { throw 'Dev process still alive' }
if (Get-NetTCPConnection -LocalPort 4235 -State Listen -ErrorAction SilentlyContinue) { throw 'Dev port still listening' }
@{passed=$true;pid=$record.pid;port=4235;process_exited=$true;port_closed=$true} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'dev-closure-v1.json') -Encoding utf8
Write-Output 'Dedicated dev preview closed.'
