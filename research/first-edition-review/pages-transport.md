# 网页验收之后，怎样保证送出的还是那份文件

2026-12-13。原私有仓库在本次工作前没有部署工作流，GitHub API 返回的工作流、运行、标签、Release 计数都为 0，Pages 未启用。网页输入仍是 `f91971923425285ee3b05a18aef5c5ad49c5da5b`。本次工作在网页构建之外。[本地传输记录](pages-transport.json) · [地址核对](pages-local-urls.json) · [实际发布步骤](../../publishing/README.md)

## 把站点和实验附件分开核对

[上一轮预演](parallel-pairs.md)完成了本地网页生成和临时压缩包回读。要使读者浏览的内容与验收时一致，还要能保留被审校的那份包，在另一个目录还原，再拿真实地址核对。这里有三个不同的数字。

- 195 个实验 ZIP。166 个包含在网页里，29 个单放在 Release。只要有一个包被换掉、网页里的路径过期或公开附件不匹配，都不应进入部署。
- 1 个供 Pages 使用的网页压缩包。它的文件名带完整 Git 提交号，不计入 195 个实验 ZIP。
- 30 次本地 HTTP 取件。只传一遍网页包和 29 个单独附件。网页包还原后检查其中的 166 个 ZIP。这里的本地响应不代表任何文件已公开。

[准备程序](../../publishing/prepare.py)在相同输入上重新核对网页和附件树，生成 805,509,120 字节的 tar，经 gzip 压缩后为 298,316,749 字节。SHA-256 为 `4010d86c388b32233f1dc5a62253f73a878d20f091443529225eb456a244428a`，与[上一次归档记录](parallel-pairs-payload.json)相同。网页有 6,238 个文件共 800,772,115 字节。两个仅作版本管理用的 .gitignore 按原规则排除。

[本地接收检查](../../publishing/check_local.py)用临时回环服务器传输 1,036,981,465 字节。还原端按路径在空目录内逐文件写出，再打开磁盘中的每个文件重算。与归档前的路径、字节数和内容摘要逐项一致。回执中的 `tree_deployed` 是待部署文件树的描述，`uploaded` 为 false。第一次模拟稀疏检出时，验证程序把源文件中的 .vitepress 路径也套用了公开包的隐藏目录规则。现在独立限定四个源码路径，在新的临时目录内加载目录和摘要，再跑完整传输。公开包继续排除隐藏目录。

## 页面地址与文件名不同

例如，教材里的 `/llm-from-zero/zh-cn/reading` 需要返回 `zh-cn/reading.html`。即使状态为 200，返回首页或缺页提示仍然失败。[地址检查器](../../publishing/check_site.py)在分包预览端口 4314 逐件比对响应状态、最终地址、长度和 SHA-256，HTML 页面另核 Content-Type。745 次检查含根入口、554 个目录页、站点地图、页面映射、ZIP 摘要表、1 个搜索总索引、181 个搜索分组和 5 个首页依赖。没有向正式域名发访问请求。页面上的操作另见[跨编翻页与续读](course-pass.md)。

## 实际能阻止哪些误发

[手动工作流](../../.github/workflows/pages.yml)不监听推送、标签创建和 Release 创建事件。验证任务要求原仓库公开、手动事件和正式标签。它从源提交读四个文件，用 [Release API](https://docs.github.com/en/rest/releases/releases#get-a-release-by-tag-name) 和[附件摘要](https://docs.github.com/en/rest/releases/assets)对标签与附件逐项检查，随后匿名下载并再次计算。网页包另与本地验收时留下、触发时提供的摘要比较。只有验证成功才运行部署任务。

[11 项本地测试](../../publishing/test_site_release.py)使用微型样例，覆盖正确交付、拒绝覆盖目录、私有仓库、自动事件、错误引用、草稿、预发布、缺失或重复附件、内容变化、错误路径、软硬链接、额外 ZIP 和预演标签。合成响应用于测判断逻辑，实际的 30 次本地传输另外计数。工作流语法由 [actionlint v1.7.12](https://github.com/rhysd/actionlint/releases/tag/v1.7.12) 检查。下载的 Windows amd64 存档 SHA-256 为 `6e7241b51e6817ea6a047693d8e6fed13b31819c9a0dd6c5a726e1592d22f6e9`，核对了发布元数据及配套摘要文件。工具仅在忽略目录保存。

[checkout](https://github.com/actions/checkout/blob/v7.0.1/action.yml)、[upload-pages-artifact](https://github.com/actions/upload-pages-artifact/blob/v5.0.0/action.yml) 和 [deploy-pages](https://github.com/actions/deploy-pages/blob/v5.0.1/action.yml) 均按完整提交号固定。本次未执行 GitHub 托管任务，未核真实的 Actions 检出、正式 Release 文件、环境权限、公开域名或 CDN。正式标签必须重新分包，否则正文仍指向预演标签。技术检查不能确认版权、读完材料或替代完整首版验收。
