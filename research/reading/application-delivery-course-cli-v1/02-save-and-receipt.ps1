$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$study = '.\.reader-env\Scripts\llm-study.exe'
$askLines = & $study ask --workspace .\my-study --task delivery-reading --query '没有记录为什么不能填零？' --request-id delivery-cli-question --json
if ($LASTEXITCODE -ne 0) { throw '提问未完成，请保留错误记录。' }
$attemptView = ($askLines -join "`n") | ConvertFrom-Json
if ($null -eq $attemptView.draft) { throw '没有可保存草稿。' }
$saveInput = [ordered]@{
    schema_version = 'lab96.v1'
    kind = 'save_note'
    operation_id = 'delivery-cli-save'
    task_id = 'delivery-reading'
    draft_id = $attemptView.draft.draft_id
    note_id = 'delivery-cli-note'
    expected_revision = 0
    title = '未知与零的区别'
    annotation = '这里保存课程原文摘录，另记我自己的阅读疑问。'
}
$saveJson = $saveInput | ConvertTo-Json -Depth 10
[IO.File]::WriteAllText((Join-Path (Get-Location) 'save-note.json'), $saveJson, [Text.UTF8Encoding]::new($false))
& $study note save --workspace .\my-study --input .\save-note.json --json
if ($LASTEXITCODE -ne 0) { throw '先查原保存操作，不要自动换ID。' }
& $study operation --workspace .\my-study --id delivery-cli-save --json
& $study note show --workspace .\my-study --note delivery-cli-note --json
