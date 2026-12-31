# 把已经验收的网页交给 GitHub Pages

网站构建、读者下载和正式部署分开进行。正常推送只备份教材。完整首版通过内容、阅读、实验、网站和分发许可检查后才公开。**本地打包不会发布，预演标签不能部署。**

## 为什么传网页压缩包

如果在服务器上重新安装依赖、重新构建，读者最后拿到的文件还需要和本地审校版本逐件比对。这里把通过审校的网页做成一个带提交号的压缩包。由发布人员从本地记录提供 SHA-256。工作流只读本次提交中的校验程序、页面目录、附件表和 ZIP 摘要。它从公开 Release 取回网页包，验证摘要并解包到新目录。站点不需要额外的 Git 发布分支。

一个 Release 包含两类文件。第一类是教材链接直接指向的独立 ZIP，取自分包目录的 `release/`。第二类是供部署使用的 `llm-from-zero-pages-<完整提交号>.tar.gz`。后者不加入实验下载统计，读者用普通网页即可。其他实验 ZIP 随网页一起分发。站内用[统一校验表](../docs/public/labs/archive-checksums.txt)区分同名的不同路径。

## 只校对目录时不必展开所有 ZIP

在按需检出的作者库根目录运行 `npm run catalog -- --check-sparse`。命令会重新核对页面、先修关系、代码路径和目录内容，再逐份核对现用 ZIP。展开在本地的 ZIP 必须与 Git 索引中的内容相同。只对索引明确标为按需省略且本地不存在的 ZIP，才从本地 Git 对象流式读出。程序重算现用总表的逐包摘要，对独立附件另核长度和分包计划中的摘要。它不会回填 ZIP、生成目录或更新校验表。

[检查程序](../scripts/check-sparse-downloads.mjs)读取的是当前索引，暂存区可能与 HEAD 不同。备份前另核工作区、提交号和远端版本。误删、额外文件或过期清单会报错。默认的 `npm run catalog` 仍面向有实体下载包的工作区，用于正常生成。打包时仍应在隔离目录准备好实际输入，运行下面的发布检查。

## 先核对仓库里的报告和下载包

[打包程序](prepare.py)用同一次提交核对[实验记录](../scripts/verify-records.py)和[路径整理清单](../scripts/verify-profile-copies.py)。两份清单共涉及 4,551 个互不重复的路径。预演允许作者原件，也允许读者副本。两组必须属同一版。使用正式标签时，两组都要通过读者副本校验。

下载包始终给读者使用。即使从作者库做预演，[记录核对](record_sets.py)也按读者摘要逐个打开三个 ZIP 中的 34 个对应成员。模型家族和训练系统两个包从站点目录读取，强化学习包从独立附件目录读取。缺项、重名、内容变化都会停止打包。本机传输前还会重新做一次，结果在 `receipt.json` 的 `records` 中。

这项检查限于两份清单和三个包中列明的记录。它不能代替可达历史审查、原件阅读、技术与许可验收，也不会上传文件或改变仓库可见性。

## 在本地重复检查

从仓库根目录运行，使用项目支持的 Node.js、Git、Python 3.10 或更新版本以及 [actionlint](https://github.com/rhysd/actionlint/releases/tag/v1.7.12)。保持 Python 断言开启。以下 PowerShell 示例只用预演标签，生成的目录、包和报告都放在本地应用数据目录下。需要为完整网页、独立附件、打包和临时还原留出空间。每次新建一个工作目录。

```powershell
$ErrorActionPreference = 'Stop'
$source = git rev-parse HEAD
if ($LASTEXITCODE) { throw '无法确定当前提交' }
$actionlint = (Get-Command actionlint -CommandType Application).Source
$work = Join-Path $env:LOCALAPPDATA ("llm-from-zero/previews/rehearse-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work | Out-Null
$package = Join-Path $work 'package'
$previousReviewDir = $env:LLM_BOOK_REVIEW_DIR
try {
    $env:LLM_BOOK_REVIEW_DIR = $work
    npm.cmd run stage:pages -- first-edition-rehearsal
    if ($LASTEXITCODE) { throw '分包失败' }
} finally {
    $env:LLM_BOOK_REVIEW_DIR = $previousReviewDir
}
$dirs = @(Get-ChildItem -LiteralPath $work -Filter 'pages-*' -Directory)
if ($dirs.Count -ne 1) { throw '需要恰好一份独立分包' }
$stage = $dirs[0].FullName
python -B -X utf8 publishing/prepare.py $stage --source $source --out $package
if ($LASTEXITCODE) { throw '准备压缩包失败' }
python -B -X utf8 publishing/check_local.py $stage $package $actionlint
if ($LASTEXITCODE) { throw '本地还原或核对失败' }
```

[准备程序](prepare.py)按源提交检查网页、实验和构建输入，还会核对工作流与负责还原的代码。它逐个比对 docs/public 目录与已跟踪清单，核对分发文件的原始字节，检查阅读地址与下载包。同时从生成的网页中提取指向本仓库的文件、目录和编辑链接。`main` 按本次选定的源提交核对，固定提交必须能从该提交的历史中到达。检查时需要候选库的完整历史。即使作者的旧工作区能打开链接，也要在实际候选库里确认路径和对象类型。核对数量与摘要写在本地记录的 `repository` 字段中。临时构建目录中生成的网页和脚本由分包树摘要记录。压缩包用[固定顺序与时间戳](../research/first-edition-review/pages-payload.py)生成。记录在 `$package/receipt.json`。若已有同版本的独立分包记录，在准备时使用 `--prior` 比较。

[本地传输检查](check_local.py)重新读取分包、原始文件和已打好的归档，检查与本次记录是否一致。它通过本机回环地址传输全部独立附件与压缩包，还原到临时目录，再逐个打开文件核对。它还会运行发布测试、工作流检查和稀疏检出模拟。正式格式的标签也能在本地核对，使用这种标签不会创建远端标签、发布 Release 或触发部署。

- 临时还原默认在包目录内进行，`--scratch` 可以指定另一个已经存在的目录。
- 新报告默认写入 `$package/transport.json`。重复检查同一份包时，用 `--report` 指向尚不存在的新文件，保留原报告。
- 若要和同一提交此前审过的压缩包独立比对，使用 `--reference-payload` 指定原打包记录。会核对提交、网页树、归档长度与 SHA-256。此前 [parallel-pairs 记录](../research/first-edition-review/parallel-pairs-payload.json)只适用于它自己的历史输入。
- 可另用 `python -B -X utf8 publishing/check_site.py $package --local-port 4314` 比对端口 4314 上已启动的本地分包预览。该命令不负责启动服务器。

上述核对可以识别准备后发生的改动。第一次准备前仍须核实构建来源、审阅网页与材料并保存独立证据。本地结果不证明线上地址和权限已经可用。

## 在 Release 草稿中核对待发布附件

只在整书已有合格的正式分包和本地传输记录，并且已经把待发文件上传到指定 Release 草稿后使用。若采用草稿流程，可在公开前发现误传的旧版 ZIP、额外记录或缺件。工具不会创建草稿、上传、删除、改变可见性或触发部署。

在通过审校的读者提交上，使用能读取该仓库草稿的 GitHub CLI。下方的 `$package` 指向含有 `receipt.json`、`transport.json` 和网页包的本地目录。`$draftId` 是 GitHub 给这份草稿的数字编号，`$reviewedSHA256` 来自独立保留的网页包审校记录。若本机传输记录使用了自选路径，另传 `--transport` 指向那一份。

```powershell
python -B -X utf8 publishing/check_draft.py $package --id $draftId --reviewed-sha256 $reviewedSHA256
```

[草稿检查](check_draft.py)先比对当前提交、读者记录、正式标签、本地传输结果、附件表和网页压缩包，再用 [gh api 的 GET 请求](https://cli.github.com/manual/gh_api)取得[指定 Release](https://docs.github.com/en/rest/releases/releases#get-a-release)和[分页附件列表](https://docs.github.com/en/rest/releases/assets#list-release-assets)。两处的附件编号、名称、上传状态、字节数与摘要都要对上。检查只涵盖查询时刻的元数据。若改了附件，应重新检查。

正式工作流保留标签指向、公开状态、下载地址、匿名取回及逐件比对等检查。两次清单比对均只允许该版实验附件与一个已审网页压缩包。数量由当前分包计划决定，不写死为 30。GitHub [按标签提供的源代码下载](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)不在上传附件列表中，源码与可达历史仍需单独验收。

## 首版验收通过后的操作次序

1. 确定正式版本号，使用形如 `v1.0.0` 的最终版本标签。冻结源提交，确保它包括[手动工作流](../.github/workflows/pages.yml)。先对这份提交运行普通构建、自动测试和 `npm run stage:pages -- <正式标签>`。分包会把标签写入下载地址，不能把预演包改名后直接上线。
2. 在新的分包上完成正式页面、交互、资源、链接、附件与许可复核。用 `python -B -X utf8 publishing/prepare.py <分包目录> --source <源提交的完整哈希> --out <新的暂存目录>` 生成网页包和本地记录。若已有同格式的分包回执，再加 `--prior <回执路径>` 逐一比对。保留本地的源提交、标签、网页树摘要和 `gzip_sha256`。审校后的任何内容改动都要回到受影响的步骤重新确认。
3. 整套首版验收通过后，在 `DocJlm/llm-from-zero` 公开经核验的读者仓库和对应的最终 Release。作者库保留私有。先核对两个仓库各自的身份和远端地址，再对照读者分支、所有标签及可达对象。读者端的分支和标签只能指向已检查的历史。若原地址仍指向作者库，先完成仓库隔离，禁止直接改公开或用强推覆盖历史。参照[实测的批次边界](../research/first-edition-review/reader-scores-20261231-segments.json)时，要按最终源提交更新边界、核对接收结果，并对照公开前的完整版本。正式标签指向已验收的源提交。备齐 `release/` 里每个独立附件和本地生成的网页包，核对文件名、长度、摘要，确保非草稿、非预发布。不要上传暂存目录、研究快照或日志。
4. 将 Pages 的来源设为 GitHub Actions，核对 `github-pages` 环境允许此正式标签部署。用默认分支上已有的工作流，在相应标签上手动触发。输入取自先前验收的本地记录，不从待下载的线上文件反推。参考 [Pages 自定义工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)、[手动运行条件](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)、[工作流可选的标签引用](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event)与[环境部署规则](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)。
5. [工作流](../.github/workflows/pages.yml)的验证任务仅有读权限。[校验程序](site_release.py)核对[标签所指提交](https://docs.github.com/en/rest/commits/commits#get-a-commit)、[发布状态](https://docs.github.com/en/rest/releases/releases#get-a-release-by-tag-name)和[每件附件的元数据](https://docs.github.com/en/rest/releases/assets)，再用匿名下载地址核对全部字节。只有验证通过才交给独立的部署任务。这里固定了第三方动作提交号，升级时一并复核输入及产物格式。
6. 部署成功后使用 `python -B -X utf8 publishing/check_site.py <正式暂存目录> --online`。它只读正式的 docjlm.github.io 地址，用本地网页包里的文件核对每个无扩展名阅读地址、首页引用的脚本和样式、搜索分组及元数据。它要求直接返回 200 并对回内容，收到跳转或占位 HTML 会失败。另从无登录态的浏览器和实际网络对回公开 URL、目录、深链、资源、下载、搜索、公式、交互、手机阅读、进度与书签。记录实际结果。工作流成功不能代替这些检查。

如果使用 GitHub CLI 手动发起上面第 4 步，在已通过首版验收、已经公开且正式 Release 已就绪的项目根目录，指定第 2 步产出的正式记录。仅在发布时执行一次。

```powershell
$release = Get-Content -Raw -Encoding utf8 -LiteralPath $receiptPath | ConvertFrom-Json
if ($release.rehearsal -ne $false -or $release.tag -notmatch '^v[0-9]+\.[0-9]+\.[0-9]+$') { throw '需要正式版标签' }
gh workflow run pages.yml --repo DocJlm/llm-from-zero --ref $release.tag -f "reviewed_sha256=$($release.gzip_sha256)"
```

这里 `$receiptPath` 指向正式暂存目录内的 `receipt.json`。这个命令有远端副作用，不是本地演练的一部分。

[GitHub Pages 限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)区分站点容量和源仓库的建议大小。当前仓库含大量实验与历史备份，仍需在正式发布前确认[仓库容量和推送情况](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits)。稀疏检出和复用网页包只减少部署所需的文件，不会缩减已有 Git 历史。
