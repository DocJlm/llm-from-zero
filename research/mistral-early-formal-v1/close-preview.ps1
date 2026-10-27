$ErrorActionPreference='Stop'
$record=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'preview-process.json') -Raw -Encoding utf8 | ConvertFrom-Json
$target=Get-CimInstance Win32_Process -Filter "ProcessId=$($record.pid)"
if ($target.CommandLine -notlike '*vite*preview*4231*') { throw 'Preview process identity changed' }
$listeners=Get-NetTCPConnection -LocalPort 4231 -State Listen -ErrorAction SilentlyContinue
if (@($listeners | Where-Object { $_.OwningProcess -ne $record.pid }).Count -gt 0) { throw 'Port owner differs' }
Stop-Process -Id $record.pid
Start-Sleep -Milliseconds 300
if (Get-Process -Id $record.pid -ErrorAction SilentlyContinue) { throw 'Preview process still alive' }
if (Get-NetTCPConnection -LocalPort 4231 -State Listen -ErrorAction SilentlyContinue) { throw 'Port still listening' }
@{passed=$true;pid=$record.pid;port=4231;process_exited=$true;port_closed=$true} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'preview-closure.json') -Encoding utf8
Write-Output 'Dedicated preview closed and port verified.'
