$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
python -m venv .reader-env
.\.reader-env\Scripts\python.exe -m pip install .\llm_study_assistant-0.1.0.dev1-py3-none-any.whl
$study = '.\.reader-env\Scripts\llm-study.exe'
& $study doctor --workspace .\my-study --json
& $study init --workspace .\my-study
& $study task create --workspace .\my-study --task-id delivery-reading --title '交付章节阅读'
& $study ask --workspace .\my-study --task delivery-reading --query '为什么保存提示丢失时先查询原来的操作ID？'
