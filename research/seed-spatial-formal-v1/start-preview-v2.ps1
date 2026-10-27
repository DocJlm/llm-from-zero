$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$status=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'build-v2.status.json') -Raw -Encoding utf8 | ConvertFrom-Json
if ($status.exit_code -ne 0) { throw 'Final build has not passed' }
if (Get-NetTCPConnection -LocalPort 4230 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 4230 already in use' }
$p=Start-Process -FilePath 'C:/nvm4w/nodejs/node.exe' -ArgumentList @('node_modules/vite/bin/vite.js','preview','--config','preview.config.mjs','--host','127.0.0.1','--port','4230','--strictPort') -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'preview-v2.stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'preview-v2.stderr.log') -PassThru
@{pid=$p.Id;port=4230;url='http://127.0.0.1:4230/llm-from-zero/';purpose='Seed spatial local acceptance only'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'preview-process-v2.json') -Encoding utf8
Write-Output "Started hidden preview PID $($p.Id)"
