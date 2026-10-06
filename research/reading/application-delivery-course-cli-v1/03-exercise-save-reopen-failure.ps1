$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$study = '.\.reader-env\Scripts\llm-study.exe'
& $study task create --workspace .\my-study --task-id reader-exercise --title '我的交付练习'
$okLines = & $study ask --workspace .\my-study --task reader-exercise --query '资料改版以后，旧笔记能不能直接当作当前资料的结论？' --request-id reader-fresh-question --json
if ($LASTEXITCODE -ne 0) { throw '先检查本次提问错误。' }
$okView = ($okLines -join "`n") | ConvertFrom-Json
$okView.attempt.attempt_id
$okView.packet.evidence | Select-Object evidence_id, revision, start, end, text
$saveInput = [ordered]@{
    schema_version = 'lab96.v1'
    kind = 'save_note'
    operation_id = 'reader-save-one'
    task_id = 'reader-exercise'
    draft_id = $okView.draft.draft_id
    note_id = 'reader-note-one'
    expected_revision = 0
    title = '未知与零的区别'
    annotation = '这里保存课程原文摘录，另记我自己的阅读疑问。'
}
$saveJson = $saveInput | ConvertTo-Json -Depth 10
[IO.File]::WriteAllText((Join-Path (Get-Location) 'save-note.json'), $saveJson, [Text.UTF8Encoding]::new($false))
& $study note save --workspace .\my-study --input .\save-note.json --json
if ($LASTEXITCODE -ne 0) { throw '先查原保存操作，不要自动换ID。' }
& $study operation --workspace .\my-study --id reader-save-one --json
& $study note show --workspace .\my-study --note reader-note-one --json
$badLines = & $study replay --workspace .\my-study --task reader-exercise --fixture receipt-duplicate-key --request-id reader-duplicate-key --json
$badExit = $LASTEXITCODE
$badView = ($badLines -join "`n") | ConvertFrom-Json
$badExit
$badView.attempt | Select-Object attempt_id, status, stop_reason, transport_state
$badView.check.layers | Format-Table layer, status, code
$badView.artifacts | Select-Object artifact_id, role, complete, byte_count, sha256
& $study show --workspace .\my-study --attempt $badView.attempt.attempt_id --json

$utf8 = [Text.UTF8Encoding]::new($false)
function Write-Record($name, $value) {
  [IO.File]::WriteAllText((Join-Path (Get-Location) $name), ($value | ConvertTo-Json -Depth 100), $utf8)
}
if ($badExit -ne 1) { throw 'Expected failed replay exit 1.' }
if ($badView.attempt.status -ne 'failed') { throw 'Expected failed attempt.' }
if ($null -ne $badView.draft) { throw 'Failed replay must not make a draft.' }
Write-Record 'fresh-attempt.json' $okView
Write-Record 'failed-attempt.json' $badView
$receipt = (& $study operation --workspace .\my-study --id reader-save-one --json | Out-String) | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Receipt read failed.' }
$note = (& $study note show --workspace .\my-study --note reader-note-one --json | Out-String) | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Note read failed.' }
Write-Record 'reopened-receipt.json' $receipt
Write-Record 'reopened-note.json' $note
$artifact = $badView.artifacts | Where-Object { $_.role -eq 'fixture_candidate' } | Select-Object -First 1
if ($null -eq $artifact) { throw 'Missing fixture artifact.' }
$rawView = (& $study show --workspace .\my-study --attempt $badView.attempt.attempt_id --artifact $artifact.artifact_id --json | Out-String) | ConvertFrom-Json
Write-Record 'failed-artifact-view.json' $rawView
exit 0

