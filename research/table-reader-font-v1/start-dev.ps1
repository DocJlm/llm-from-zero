$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
if (Get-NetTCPConnection -LocalPort 4229 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 4229 in use' }
$p=Start-Process -FilePath 'C:/nvm4w/nodejs/node.exe' -ArgumentList @('node_modules/vitepress/bin/vitepress.js','dev','docs','--host','127.0.0.1','--port','4229','--strictPort') -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'dev.stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'dev.stderr.log') -PassThru
@{pid=$p.Id;port=4229;purpose='table font development verification'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'dev-process.json') -Encoding utf8
Write-Output "Started hidden dev server PID $($p.Id)"
