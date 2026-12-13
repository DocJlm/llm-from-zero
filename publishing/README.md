# 把已经验收的网页交给 GitHub Pages

网站构建、读者下载和正式部署分开进行。正常推送只备份教材。完整首版通过内容、阅读、实验、网站和分发许可检查后才公开。**本地打包不会发布，预演标签不能部署。**

## 为什么传网页压缩包

如果在服务器上重新安装依赖、重新构建，读者最后拿到的文件还需要和本地审校版本逐件比对。这里把通过审校的网页做成一个带提交号的压缩包。由发布人员从本地记录提供 SHA-256。工作流只读本次提交中的校验程序、页面目录、附件表和 ZIP 摘要。它从公开 Release 取回网页包，验证摘要并解包到新目录。站点不需要额外的 Git 发布分支。

一个 Release 包含两类文件。第一类是教材链接直接指向的独立 ZIP，取自分包目录的 `release/`。第二类是供部署使用的 `llm-from-zero-pages-<完整提交号>.tar.gz`。后者不加入实验下载统计，读者用普通网页即可。其他实验 ZIP 随网页一起分发。站内用[统一校验表](../docs/public/labs/archive-checksums.txt)区分同名的不同路径。

## 在本地重复检查

需要 Git 和 Python 3.10 或更高版本。命令在仓库根目录执行。最新一次[197 个读者包的本地传输检查](../research/first-edition-review/lab58-version-transport.md)使用带映射文件的预览目录，复核命令见该记录。

以下命令对应较早的实体分包，须在同一版本的教材输入上执行。check_local.py 的独立命令入口还会严格对照当时的 parallel-pairs-payload.json。清单给出了提交号、网页和独立附件的文件树摘要。上游快照、浏览器缓存或用户凭据都不在分包目录中。

```powershell
python -B -X utf8 -m unittest discover -s publishing -v
$stage = Join-Path $env:LOCALAPPDATA 'llm-from-zero/previews/parallel-pairs-20261213/pages-34gfkd'
python -B -X utf8 publishing/prepare.py $stage --source f91971923425285ee3b05a18aef5c5ad49c5da5b --prior research/first-edition-review/parallel-pairs-stage.json --out tmp/rehearse-transport
python -B -X utf8 publishing/check_local.py $stage tmp/rehearse-transport (Get-Command actionlint).Source
```

`--out` 使用尚不存在的目录。检查程序不会覆盖旧包。最后一步需要 [actionlint](https://github.com/rhysd/actionlint/releases/tag/v1.7.12)，也可以直接给出程序路径。预演时，还可用 `python -B -X utf8 publishing/check_site.py tmp/rehearse-transport --local-port 4314` 对照同一分包在本地预览中的实际响应。这个特定预演以此前同一套网页与输入为准。改动教材后应当构建新的分包并使用对应的新回执。

[准备程序](prepare.py)核对构建输入、路径、站内 ZIP、独立附件和目录中的页面。它读取 [Pages 归档程序](../research/first-edition-review/pages-payload.py)中的确定性打包和回读逻辑，不改网页。生成的 `receipt.json` 仅供本地审校。分包清单不是完成全部验收的证明。

[本地传输检查](check_local.py)把网页包和独立附件限制在临时回环服务器上，使用与工作流相同的字节校验和还原函数。它逐件重读落盘内容，并模拟稀疏检出后仅保留四个文件的目录。它不登录 GitHub，也不会创建 tag、Release、部署或站点。

## 首版验收通过后的操作次序

1. 确定正式版本号，使用形如 `v1.0.0` 的最终版本标签。冻结源提交，确保它包括[手动工作流](../.github/workflows/pages.yml)。先对这份提交运行普通构建、自动测试和 `npm run stage:pages -- <正式标签>`。分包会把标签写入下载地址，不能把预演包改名后直接上线。
2. 在新的分包上完成正式页面、交互、资源、链接、附件与许可复核。用 `python -B -X utf8 publishing/prepare.py <分包目录> --source <源提交的完整哈希> --out <新的暂存目录>` 生成网页包和本地记录。若已有同格式的分包回执，再加 `--prior <回执路径>` 逐一比对。保留本地的源提交、标签、网页树摘要和 `gzip_sha256`。审校后的任何内容改动都要回到受影响的步骤重新确认。
3. 只有在整套首版可公开的前提下，才将原仓库公开并使对应的最终 Release 可用。正式标签指向已验收的源提交。先备齐 `release/` 里每个独立附件和本地生成的网页包，核对文件名、长度、摘要，确保非草稿、非预发布。不要上传暂存目录、研究快照或日志。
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
