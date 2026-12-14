# 在私有目录复查源码副本

配合[范围与结果](source-trial-review-20261214.md)。脚本需要本书的原始 Git 对象和离线工具，不能仅凭导出网页或一个浅克隆复跑。使用带断言的 Python 3.13、Node.js 22 和 Git。本轮在 Windows 上运行。本地文件树依赖原对象库，只适合在维护环境检查，未发布。

## 一、读取原件和生成临时树

在仓库根目录操作。WORK 是仓库外尚不存在的私有目录。原始路径、规则命中位置、引用表和字节副本将写到这里。原始版本为 022154bf8。工具按完整提交号读取对象，不需要切换主分支。

```powershell
$review = (Resolve-Path -LiteralPath research/first-edition-review).ProviderPath
$work = Join-Path $env:LOCALAPPDATA ('llm-from-zero/inspection-' + [guid]::NewGuid().ToString('N'))
python -B -X utf8 "$review/test_source_trial_20261214.py"
python -B -X utf8 "$review/source-tree-inspection-20261214.py" $work
python -B -X utf8 "$review/source-profile-trial-20261214.py" $work
$variant = (Get-ChildItem -LiteralPath $work -Directory -Filter 'variant-*').FullName
python -B -X utf8 "$review/tree-objects-20261214.py" $variant
```

按顺序检查退出状态，每步成功后再进行下一步。先核[工具测试](test_source_trial_20261214.py)的八项人工输入，再做[对象扫描](source-tree-inspection-20261214.py)、[路径试改](source-profile-trial-20261214.py)和[临时树比较](tree-objects-20261214.py)。涉及上游浏览器和 PDF 工具的候选替换见[路径代码](source_tool_paths.py)。试改脚本只检查语法。要运行候选维护工具，可分别用 LLM_BOOK_PLAYWRIGHT_CLI、LLM_BOOK_AGENT_BROWSER、LLM_BOOK_POPPLER_BIN、LLM_BOOK_PDFTOPPM、LLM_BOOK_PDFTOTEXT 和 LLM_BOOK_PDFINFO 指定实际文件或目录。

## 二、确定测试输入

初次记录使用 022154bf8 当时的测试、已安装的依赖与上游快照。复查初次失败时在含这份旧输入的本地副本根目录运行第一组命令。保留上一步的绝对脚本路径。若直接使用当前测试，结果数量及额外文件需求会改变。[读取路径记录器](source-test-inputs-20261214.cjs)只用于确定原测试读取了哪些实验与研究材料，不记录正文。候选测试不带这个预载参数。

```powershell
$env:BOOK_TEST_INPUTS = Join-Path $variant 'test-inputs'
New-Item -ItemType Directory -Path $env:BOOK_TEST_INPUTS | Out-Null
node --require "$review/source-test-inputs-20261214.cjs" --test --test-concurrency=3 tests/*.test.mjs > "$variant/primary.log"
```

回到拥有两次提交历史的工作区。用[取样程序](source-reader-sample-20261214.py)在新目录写出实际输入。先确认生成的目录位于 WORK 内。这里的 node_modules 目录连接指向现有依赖，不经这个连接安装、更新或删除任何文件。第一轮的两个失败和历史包校验失败是要复现的观察值。

```powershell
python -B -X utf8 "$review/source-reader-sample-20261214.py" $variant
$sample = (Get-ChildItem -LiteralPath $variant -Directory -Filter 'reader-*').FullName
$modules = (Resolve-Path -LiteralPath node_modules).ProviderPath
New-Item -ItemType Junction -Path (Join-Path $sample 'node_modules') -Target $modules | Out-Null
Push-Location -LiteralPath $sample
try {
    node --test --test-concurrency=3 tests/*.test.mjs > "$variant/test-before.log"
    python -B -X utf8 scripts/experiment-notices.py
} finally {
    Pop-Location
}
```

## 三、核第二次试改

[二次核对程序](source-bindings-20261214.py)从 a732e0ca8 读取 Lab107 修订。第一次取样时未读取 Lab107 的两份来源清单。把同一提交的下列两个文件按原目录放入 SAMPLE。实际还在这个目录先独立跑了 43 项视频测试和严格在线检查。随后在同一临时目录核验全部选取文件的对象标识。源码树不包含 node_modules 或 .references。

```powershell
foreach ($name in @('research/video-interaction-source-v1.json','research/manifests/multimodal-video-qwen3vl-contract-v1.json')) {
    $dest = Join-Path $sample $name
    New-Item -ItemType Directory -Path (Split-Path -Parent $dest) -Force | Out-Null
    Copy-Item -LiteralPath $name -Destination $dest
}
python -B -X utf8 "$review/source-bindings-20261214.py" $variant $sample
Push-Location -LiteralPath $sample
try {
    node --test --test-concurrency=3 tests/*.test.mjs > "$variant/test-after.log"
    python -B -X utf8 scripts/experiment-notices.py --report "$variant/after-notices.json"
    node --input-type=module -e "import {planDownloads,verifyFile} from './scripts/stage-pages.mjs';import {readFileSync} from 'node:fs';const s=JSON.parse(readFileSync('scripts/pages-downloads.json'));const p=planDownloads('first-edition-rehearsal',s);for(const r of [...s.release,...s.history])verifyFile(readFileSync('docs/public/'+r.path),r);console.log(p.moves.size,p.excluded.size)"
    node scripts/build-catalog.mjs
} finally {
    Pop-Location
}
python -B -X utf8 "$review/source-trial-review-20261214.py" $variant $sample
```

[最后一步](source-trial-review-20261214.py)重读临时 Git 对象、逐项比对测试输入、七份实验报告和两轮实际结果，并写出同名汇总 JSON。没有执行提交、推送、历史重写或远程发布。完整的路径对应表 private-ledger.json 在 VARIANT 里，含维护信息，不要当作读者下载包。
