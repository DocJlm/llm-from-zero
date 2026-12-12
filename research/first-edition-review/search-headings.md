# 公式小节能不能从搜索和目录找到

2026-12-13。先从上一批 `588239686` 的分包实查，再用 `b38d0b4fd8ebaed9046449cb38abb9f59e566c20` 重建两版。两次用同一份 547 篇正文、7 个导航页的目录。站点根地址另有一个首页入口。[修复前后索引](search-headings-index.json) · [静态核对程序](search-headings-index.mjs) · [双版复查](search-headings-review.json)

## 为什么按页面数查会漏题

[Gemma 练习 4](../../docs/zh-cn/models/gemma-history.md)的分母里有根号。原来的网页能显示这道题，编号也在，搜索却没有这一条。实查锁定的 VitePress 2.0.0-alpha.16，把标题按单行提取。根号的图形标记在这一行中插入了换行。别的公式虽然能找到，去掉标签后却会把 MathML、原始 TeX 与视觉排版里的文字连起来。例如一个变量 d 在搜索标题里变成 ddd。

还有三个入口来自附件目录。Lab104 的来源说明和 Lab159 的两份设计都生成了额外网页，合计进了 13 个小节。原始文件还在静态资源中。这一层与目录没有关系，原有的正文互链检查没有覆盖它。

| 对照项 | 原分包 | 修复后的普通版与本地分包各自结果 |
| --- | ---: | ---: |
| 站点地图与页面映射中的网址数 | 558 | 555 |
| 包含搜索结果的页面数 | 557 | 554 |
| 搜索小节数 | 9,517 | 9,505 |
| 含公式的 15 个标题中有独立搜索结果的个数 | 14 | 15 |

- 依照 [VitePress 的源文件排除选项](https://vitepress.dev/reference/site-config#srcexclude)和[静态目录约定](https://vitepress.dev/guide/asset-handling#the-public-directory)，配置只把 public 从 Markdown 源页扫描中排除。三个附件在两版均经 HTTP 实取，与原始文件逐字节相同。原件校验值在上表对应的索引记录里。
- [标题处理](../../docs/.vitepress/search-markdown.mjs)在生成锚点后才区分展示方式。正文保留 KaTeX 和 MathML。搜索与侧栏取单行表达，页内链接仍使用原 ID。恢复了根号题，纠正了另外 14 处标题。另查三处引号和两处与号，搜索结果的朗读标签只还原一层实体。[标签处理](../../docs/.vitepress/search-status.mjs) · [测试](../../tests/search-markdown.test.mjs)
- 在两个新构建中对齐全部 9,505 个标题锚点和全部结果 ID，逐项核标题和父标题。两版的有序化摘要相同。首页上的两个 Vue 栏名和 281 个组件内生成的标题只作界面内容，未当作可分享的小节。文章数量并不等于 HTML 文件数量。还有站点根入口、404 和独立的流水线实验 HTML。

## 键盘、目录和公式

[20 个案例](search-headings-titles.json)含 15 个标题内的 20 个行内公式，以及五处转义符号。普通版和本地分包版分别在 320 和 1440 像素运行。每次从真实搜索框输入，核第一条命中的可见文本和辅助名称，再按回车。共 80 次，跳转后标题位于视口内并获得焦点。桌面还逐项核对侧栏。公式均保留浏览器排版和 MathML，用于提取目录的隐藏文本没有占据版面。另查看普通版窄屏的根号题搜索与落点截图、桌面损失函数题的截图。检查了辅助标签，未用屏幕阅读器实际听读。[普通版](search-headings-reader-normal.json) · [本地分包](search-headings-reader-pages.json) · [浏览器脚本](search-headings-reader.js) · [检查程序](search-headings-reader.py)

[索引对照](search-headings-search.json)沿用前 699 组查询，增加上述 20 组。两版全部 719 组命中集合和前十六项顺序相同，包含三个预期空结果。这里只对指定查询核名次。全站覆盖数据来自上面的标题与锚点逐项对照。

## 发布前的本地预演

[634 项测试](search-headings-test.json)通过。两版各核 13,074 个正文站内链接和 10,174 处站内片段。根据同一目录和未改动的 labs 子树，重新核对 [308 个源码入口](meta-step-code.json)和[从主线到其余 367 篇的路径](meta-step-routes.json)，并复算展开题记录。实际校验入口为[本次汇总脚本](search-headings-verify.py)。两版构建均有部分脚本压缩后超过 500 kB 的提示。

[普通版](search-headings-build.json)共 1,607,698,982 字节。[下载核对](search-headings-downloads.json)覆盖 194 个 ZIP、1,119 份包内 Markdown 或许可文件和 822 处相对文件引用。按[分包清单](search-headings-stage.json)保留 165 个 ZIP，另 29 份附件共 738,664,716 字节。在 Chromium 中访问 50 个含附件的页面，将这 29 个下载请求定向到本地文件并逐个实取。[分包链接与字节](search-headings-release.json) · [两版链接与校验总表](search-headings-verified.json)

[GitHub Pages 的站点限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)和[上传工具的归档说明](https://github.com/actions/upload-pages-artifact#artifact-validation)分别给出站点与归档要求。针对本地分包，用[归档程序](pages-payload.py)模拟默认不带隐藏文件的方式，只跳过两份未在 HTML 中引用的 .gitignore。6,240 个文件共 800,717,424 字节。仅写普通文件，临时生成单份 gzip 封装的 tar，解压数据流逐个检查路径、长度和 SHA-256。tar 为 805,457,920 字节，gzip 为 298,275,592 字节。[回读记录](search-headings-payload.json)不含发布文件。没有运行 Actions、建标签、上传或改变可见性。正式发布时需要使用正式标签重新构建和验证，当前仍有语音原件的分发问题。

本地新预览位于 `search-headings-20261213`，包括 `normal` 与 `pages-TnWqc9`。为给构建腾出空间，对五批旧预览的普通版和分包版 HTML、JS、JSON、TXT 启用 NTFS 无损压缩，处理前后复算目录摘要，[十份结果](search-headings-ntfs.json)与各自原记录一致。另一个旧目录 `answer-windows-c659653b4f` 与 `42fa87909` 的归档记录不匹配，未改动或用作验收依据。该目录与本次的对照输入 `588239686` 无关。
