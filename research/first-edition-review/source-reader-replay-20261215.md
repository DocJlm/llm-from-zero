# 实验记录里的原件与读者能查到的副本

一位读者拿着旧的 `small-lm-project-v1.zip` 核对摘要。另一位读者打开的是同名副本，里面的制作端目录已经隐去。两个文件的校验值不同，读者却都应该找到同一份现用实验。类似地，读者打开 Lab111 的记录时，需要验证眼前的副本，同时看得出当时出错的是哪一份原件。

以私有提交 `022b97d4c` 为准，[核对程序](source-reader-replay-20261215.py)在主仓库外构造了临时文件树 `6ace335ae`。[结果记录](source-reader-replay-20261215.json)含完整标识、旧包对照、逐次检查的数量和测试范围。新树没有提交、推送或部署。主仓库仍保留原文件和原历史。

## 哪个摘要跟着副本变

| 用途 | 处理和实际结果 |
| --- | --- |
| [Lab111 的查阅命令](../../docs/zh-cn/course/16-multimodal/flow-matching.md) | 从本次文件树取出索引、程序和 12 份报告。索引只替换 solvers 的 SHA-256。课文三条命令各自核过 12 份，均正常退出。110 个已存案例中 109 个通过，第 11 个求解器案例保留 Double 和 Float 不匹配的错误。后续 FP32 案例仍指向当时失败的原报告。本轮没有运行模型。 |
| 三份旧验收记录 | 取出每份记录首次提交时的目录和文件内容，逐条核对路径、字节数及 SHA-256。三处旧索引摘要仍是原值，没有用今天的摘要覆盖。 |
| 四份历史下载 | 对照原包和副本的实际字节。Lab121 第一、二版，Lab122 第一版与 Lab157 第一版源码的副本摘要写入试改分包表，原值放入同一行的 `previousSha256`。同时更新[读者修订索引](reader-revision-index-20261214.json)的试改副本，核对全部 33 项。 |
| [资源页的查找表](../../docs/.vitepress/theme/data/lab-downloads.data.js) | 四组新旧摘要均命中同一实验入口并标成历史版本，不提供旧包下载。原表能识别 243 种摘要，试改表多 4 种。共 198 种现用、16 种同名修订前原包、21 种单列历史版本和 12 种内嵌文件。3 个同时是历史下载的内嵌文件只计一次。 |

| Lab111 原验收记录 | 首次提交 | 文件清单 | 保留的旧记录 |
| --- | --- | ---: | ---: |
| [第八节](../flow-section8-acceptance-v1.json) | `4aa677cb9` | 21 | 1,251 |
| [交互](../flow-interactions-acceptance-v1.json) | `497e15641` | 70 | 1,266 |
| [正式章节](../flow-formal-acceptance-v1.json) | `b3e431da2` | 85 | 1,330 |

合计 4,023 条，含跨批次重复引用。原索引出现在第八节的文件清单和另两份保留记录中。[上轮的反例](lab-linked-outputs-20261215.md)另有使用旧索引读取新副本、翻转一字节后再读的失败结果。

## 文件树与实际测试目录

- 相对[上轮输入](source-trial-review-20261214.md)有 83 个位置新增或修改，其中 68 个新增。与旧替换表重合的两份记录按本次内容重新处理，分别在 HANDOFF 和 research/PROJECT 隐去 38、15 处已知目录。保留最新交接内容。
- 本次原树和试改树各含 125,096 条路径。逐项比较 Git 模式和文件对象，1,333 项内容变化，123,763 项原样保留。另存每条变化的原件与副本摘要。已核对旧替换表和本次增量，没有重新逐字节扫描全部历史。
- 主分支先跑 717 项 Node 测试，记录到 442 个实验、输出、许可与研究文件位置。另取全部网页、测试、发布工具、改动项、目录代码入口需要的文件及相关记录，共 7,366 个文件。逐个按候选树的对象标识核验才写入独立目录。这里没有 Git 仓库和上游缓存，依赖使用现有 node_modules。独立运行 717 项全部通过，不加载路径记录程序。
- 为 Python 发布工具再取一个被导入的 `part17_reader_zip.py`。19 项发布测试通过。重新生成 549 篇内容与 7 个导航页的目录，核完 198 份现用包、20 份历史包以及分包清单上的 29 份附件。198 份现用包的 Git 文件对象均未变化。最后核完独立目录的 7,367 个文件，共 1,335,773,559 字节，逐一等于试改树对应对象。

## 复核步骤

沿用[前次复跑步骤](source-trial-runbook-20261214.md)生成的 VARIANT、原对象库及其相邻的扫描记录。在固定输入 `022b97d4c` 的工作目录运行，另备本次程序及所引用的审阅记录。将 `$variant` 设为实际 VARIANT 目录，`$work` 设为仓库外新建的空目录，`$program` 设为本次 Python 程序的绝对路径。每个命令成功后再进行下一步。实测先在临时会话执行构树、取样两个函数，落盘后执行 verify。以下为同一组函数的文件入口。

```powershell
$env:BOOK_TEST_INPUTS = Join-Path $work 'test-inputs'
New-Item -ItemType Directory -Path $env:BOOK_TEST_INPUTS | Out-Null
node --require ./research/first-edition-review/source-test-inputs-20261214.cjs --test --test-concurrency=3 tests/*.test.mjs > "$work/primary.log"
$env:BOOK_TEST_INPUTS = $null
python -B -X utf8 $program build $variant $work
python -B -X utf8 $program sample $variant $work
$sample = Join-Path $work 'reader'
$modules = (Resolve-Path -LiteralPath node_modules).ProviderPath
New-Item -ItemType Junction -Path (Join-Path $sample 'node_modules') -Target $modules | Out-Null
Push-Location -LiteralPath $sample
try {
    node --test --test-concurrency=3 tests/*.test.mjs > "$work/replay.log"
} finally {
    Pop-Location
}
python -B -X utf8 $program verify $variant $work
```

本轮验证了文件树、数据加载与命令。浏览器及 HTTP 传输范围仍以[此前的实测版本](download-site-20261215.md)为准。未把本地副本当作可直接公开的完整历史，原始材料的阅读和分发范围、历史中的本机信息、完整首版及线上验证另核。
