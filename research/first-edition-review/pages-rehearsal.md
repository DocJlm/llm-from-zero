# 让站点装得下，也让实验包找得到

2026-12-10。以 `55fb64235` 的教材、组件和分包脚本做本地预演。常规构建共 1,574,478,972 字节，超过 [GitHub Pages 的 1 GB 站点限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)。用十进制上限比较，第二次预演还剩 232,499,247 字节。没有创建发布标签、上传附件、开启 Pages 或变更仓库可见性。

## 一个实验包从哪里下载

读者点击第三编的 [Lab10](../../docs/zh-cn/labs/document-splits.md) 时，压缩包仍随站点提供。点击潜空间生成课程中的 `conditional-ddim.zip` 时，预演版链接指向同仓库预留的 Release 地址。开发和普通本地预览仍可直接从站内取到两份文件。

| 预演输出 | 文件数 | 字节数 | 处理方式 |
| --- | ---: | ---: | --- |
| pages | 5,832 | 767,500,753 | 站点和其中 119 个当前 ZIP |
| release | 29 | 738,664,716 | 本地准备的独立附件，逐个保留原文件名 |
| 旧版 ZIP | 20 | 68,324,333 | 仅保留在原目录、常规构建和私有备份中 |

[分包清单](../../scripts/pages-downloads.json)固定路径、字节数和 SHA-256。[打包脚本](../../scripts/stage-pages.mjs)在编译链接时改写指定目标，让静态 HTML 与 Vue 导航指向同一处。大小受构建内容影响，表中三个数之和与原站字节数可有差别。仓库本身的大小和流量需要另外评估。[历史包记录](../reader-archive-audit-v1/alternate-versions-20261210.json)只对照路径和字节。本轮没有删除或重新解包旧版。

[GitHub Releases 说明](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)列出每个 Release 最多 1,000 个附件，单个小于 2 GiB。这里最大为 78,222,114 字节。正式发布前要复核当时的限制、文件来源、许可和分发清单。完整首版验收后，用正式标签重新生成，逐一比对 [GitHub 返回的附件名、字节数、摘要及下载地址](https://docs.github.com/en/rest/releases/assets)，再部署匹配的站点，在线验证跳转、实际下载和摘要。不能把本地占位标签原样发布。

## 两次构建之间查出了什么

[第一次预演](./pages-rehearsal-build.json)尽管退出码为零，却只记了 5,831 个文件。独立遍历多出 71,324 字节，正好是站点地图。文件时间戳显示地图比清单晚 91.388 毫秒写完。锁定的 VitePress 2.0.0-alpha.16 结束输入流后，目标文件仍可能在写。现在异步等到 XML 末尾出现闭合标签才开始计数，超时即失败。旧清单只留作故障记录。

[第二次预演](./pages-rehearsal-v2-build.json)与[常规构建](./math-reader-final-build.json)从同一提交开始，[569 项测试](./pages-rehearsal-v2-test.json)全部通过。两套构建均有大分块警告。[逐页与逐包对照脚本](./pages-rehearsal.py)独立遍历目录，得到[文件和链接记录](./pages-rehearsal.json)。148 个当前 ZIP 合计 866,381,826 字节。分别比较常规构建、站内或附件文件与[已测本地下载](../reader-archive-audit-v1/production-downloads.json)的摘要。49 页共 60 个锚点发生预期改写，逐页检查对应的完整客户端模块。未把之前的 HTTP 记录当作本轮重新下载了全部 ZIP。

[再次核验](./pages-rehearsal-verify.py)的[输出](./pages-rehearsal-verify.json)区分三种计数。

- 目录包含 502 篇内容和 7 个导航页。两套成品各检查 12,039 个正文区站内中文链接，其中 9,305 个带页内定位，未发现无目标链接。核对 [502 个来源面板](./math-reader-final-panels.json)共 2,008 条记录，未逐条验证外站可用性或结论时效。
- 站点地图包含 513 个不同地址。目录之外有根页，以及 Lab104 和 Lab159 随包说明生成的三页。再计入 404 和独立流水线示例，共 515 个 HTML 文件。常规构建[统计公式](../proof-pages-v1/production-math.json)得到 428 页共 20,007 处，含 4,166 个行间公式。预演版逐页比较标识符和公式数量。公式的推导和含义仍需人工审校。
- 两个[全文索引](../proof-pages-v1/production-search.json)的构建顺序和文件摘要不同。保留重复项，按页面和锚点排序后，9,123 个搜索定位点一致，覆盖全部目录页。约 40 MB 的索引仍需优化首次使用体验，参见[前一次计时](./local-search-reuse-20261209-reread.md)。

## 在浏览器中复核

在 320 像素深色、360 和 1,280 像素浅色视口分别[从目录进入 Lab10](./pages-rehearsal-routes.json)，逐一对照 Python 算出的 70 种分法，实际下载第三编 ZIP 并验摘要。另检查第 209 节带空格参数的两种展示，以及单页导航和刷新后同一个附件地址，全程未请求该附件。[六次搜索](./pages-rehearsal-search.json)依次使用“把脚本名换回”和“只认文档编号”，点击命中项、检查目标正文，最后用 End 键到第 70 种。

[常规构建复测](./math-reader-final.json)每个视口检查 76 个状态。九张图的文件摘要和三组取色结果与[首轮预演的深色修复版](./math-reader-pages.json)一致。详见[实验设计、复跑与漏检过程](./math-reader-reread.md)。本轮只覆盖模拟视口、指定操作与本地服务，仍需真机、弱网和正式域名验证。

## 如何重做本地预演

在已按锁文件安装依赖的仓库根目录，依次运行以下命令。两次构建共享站点源码和缓存，复跑时可顺序执行。

```sh
npm test
npm run build
npm run stage:pages -- first-edition-rehearsal
```

最后一条命令显示新建的 `tmp/pages-随机后缀` 目录。只预览其中的 `pages` 子目录，避免把 `release` 和 `manifest.json` 暴露在站内。把下面的路径换成实际绝对路径，在另一个终端运行检查。Playwright 脚本的参数是已安装的 CLI 脚本路径。

```sh
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4268 --strictPort --outDir "<结果目录绝对路径>/pages"
```

```sh
python -B -X utf8 research/first-edition-review/pages-rehearsal-routes.py "<playwright-cli.js 路径>"
python -B -X utf8 research/first-edition-review/pages-rehearsal-search.py "<playwright-cli.js 路径>"
```

这两个脚本针对本次冻结输入，会写回同名记录。请在单独复核副本中操作。[下载对照脚本](./pages-rehearsal.py)和[跨构建检查脚本](./pages-rehearsal-verify.py)依次接收结果目录路径，校验本次清单、构建记录、测试、浏览器检查和目录数据。新构建会生成新的清单和内容摘要，需先保存对应的实际构建记录并核实差异。不要沿用旧提交号或旧检查结果。
