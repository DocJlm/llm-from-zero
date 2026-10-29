$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
if (Get-NetTCPConnection -LocalPort 4235 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 4235 already in use' }
$p=Start-Process -FilePath 'C:/nvm4w/nodejs/node.exe' -ArgumentList @('node_modules/vitepress/bin/vitepress.js','dev','docs','--host','127.0.0.1','--port','4235','--strictPort') -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'dev-v1.stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'dev-v1.stderr.log') -PassThru
@{pid=$p.Id;port=4235;url='http://127.0.0.1:4235/llm-from-zero/';purpose='Development control regression only; not final production acceptance'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'dev-process-v1.json') -Encoding utf8
Write-Output "Started hidden dev PID $($p.Id)"
$devReady=$false
for ($readyAttempt=0; $readyAttempt -lt 30; $readyAttempt++) {
 $listener=Get-NetTCPConnection -LocalPort 4235 -State Listen -ErrorAction SilentlyContinue
 if ($listener -and $listener.OwningProcess -eq $p.Id) { $devReady=$true; break }
 Start-Sleep -Milliseconds 250
}
if (-not $devReady) { throw 'Dev observation window ended; inspect recorded PID without restarting.' }
Write-Output 'Dev port belongs to the recorded process.'
