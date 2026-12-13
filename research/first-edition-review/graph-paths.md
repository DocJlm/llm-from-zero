# Lab202　同名地点检索与路径核对

2026-12-13。先读[原图及路径排序记录](../reading/rag-svg-20261213.md)。第十五编此前以索引、稀疏与稠密排序、证据、回答为主。本次在[实验页](../../docs/zh-cn/labs/graph-paths.md)引入“两个真引用可以接出错误路径”的例子，从第 1508、1509 节和实验目录进入。正文首次输入 `f23647a44`，窄屏修订后 `9d0eadd91`。两者对 docs、labs、scripts 的差异仅是 [GraphPaths.vue](../../docs/.vitepress/theme/components/GraphPaths.vue) 的换行与间距。全站有 549 篇正文及七个导航页。正文分为课程 180、实验 115、模型 103、论文与博客 150、资源 1。

## 哪一步让答案消失

这是原创的八条记录、四个开关，不包含上游图、边清单或代码。第一步包含社团和课程的关系。第二步若把名称当作编号，01 会接到 V4 的 04。这种接法即使在撤下 03 后仍交出唯一地点，但引用的编号对不上。第三步如果允许经报名台去东厅，07、08 对大厅的两次额外引用加上 06 足以改变名次。只根据终点的入边数以及最后一步是否是上课地点打分。并列不裁掉。这个玩具算式未沿用上游系统的整条路径评分，不外推模型表现、教师评价或生产召回率。

- [离线记录](../../labs/202-graph-paths/observed.json)由 [Python](../../labs/202-graph-paths/graph_paths.py) 逐步遍历生成。另写了 [SQLite 连接核对](../../labs/202-graph-paths/test_graph_paths.py)，独立对照 16 组路径、地点、分数、连续性及给定证据是否充分。仅查过 [SQLite SELECT](https://www.sqlite.org/lang_select.html) 关于 FROM 连接、ON 表达式与排序的相应段落。没有另起数据库服务。
- [网页算法](../../docs/.vitepress/theme/utils/graph-paths.mjs)分层推进，按课程名或编号扩展，保留每条路径的原始行号。[Node 检查](../../tests/graph-paths.test.mjs)逐字段对照 16 组结果，并试过颠倒行序、改显示名、去掉两条无关指向和不合法输入。撤掉 07、08 后重排，路径集合未变，第一名从东厅变回松木教室。
- [包内记录与六条命令](graph-paths-package.json)来自空临时目录。下载文件 9,995 字节，七个成员逐个对回原件，含原许可与修改说明。解压后运行四种设置、16 组核对和 5 个 Python 单元测试。复查时重建字节相同。只实跑 Python 3.13.7，最低版本说明依据语法与标准库接口。未实测 Python 3.10。
- `npm run catalog` 重建目录和实验 ZIP 校验表。用 `python -B -X utf8 scripts/experiment-notices.py --write` 更新来源表，再以只读方式复核 198 个现用包、20 个历史包。分包附件计划未改。两次全套 `npm test` 各通过 656 项。

## 键盘、字号、下载和查询

[改前普通版](graph-paths-normal.json)、[改前分包规则](graph-paths-pages.json)的 320 宽截图中，“松木教室”的最后一字另起一行。改成按实体和关系成组换行。修订后[普通版](graph-paths-reflow-normal.json)、[分包规则](graph-paths-reflow-pages.json)各构建新实验、两个主线入口、实验目录、资源页，另核 68 个 Markdown 目标路径存在。均有超过 500 kB 的 chunk 提示。采用回环地址，没有上传。两轮均只构建五页。

下列计数只算修订后的四组浏览器检查。手机模拟 320 像素暗色、桌面 1280 像素亮色，操作窗口高 900 像素，拍完整控件时按需增高。设备宽度模拟不等于实体机。

- 共 12 次从正文入口到指定实验页或小节，64 次设置比对。对 80 条实际显示路径核对行号、终点、名次、分数及诊断。空候选和同分都有覆盖。通过网页的阅读设置从 17 调到 22 像素，分别检查默认组合 12 个节点与关系文本块的行数和右边界。再用大字检查三条候选和撤下记录的场景。还原按钮、三道练习开合、收藏、移除、返回位置均实查。四组返回后标题都在窗口顶部下方 85 像素。没有页面错误或水合报错。
- 两模式的五对控件图中四对逐字节相同。320 宽按名称连接的一对差异限制在编号 04 下沿虚线的 34 × 2 像素区域，逐图检查了对应显示文字。截图只留在本地。四份 ZIP 均由浏览器保存到本地，摘要与原包一致。实际读取两份清单中的文件名和摘要。检查复制使用隔离会话中的剪贴板替身，六行命令逐字对照空目录执行清单。
- [整书普通搜索](graph-paths-scan-normal.json)和[分包模式搜索](graph-paths-scan-pages.json)覆盖 `f23647a44` 的 557 个页面输入。9,530 个标题节点，保留此前 9,525 项层级。两份索引都拆成 187 片，查询各涉及 186 片。744 个查询的命中集合、前 16 项顺序摘要一致，78 个指定首项全部对上，沿用的三个空结果符合预期。全书扫描不包含网页构建。修订后两份局部生产站又各在两种宽度用四个小节查询，16 次均首位并落到对应小节。

## 核对旧站和改动页

[下一轮预期值](graph-paths-expected.json)来自 `50ef040e1` 时两种整站、三批局部渲染及全书检索扫描。对 16 个改动页逐一取对应的固定输出核对，新增实验不含公式。旧基线一共 554 个目录页，新增 Transformer 带读和本实验后，预计 556 个目录页、计入外层入口 557 个网址，20,750 处公式中有 4,195 处块级。页次改变会改变包含页名的公式清单摘要。仍需在同一份完整构建中实际数一遍，旧站加局部不能替代整站验收。

首次比较新批五页的 main 内容时，1508 和 1509 各有一处差异。两页在普通版都指向站内 application-retrieval.zip，分包模式都改成 first-edition-rehearsal 的附件链接并带外链属性。检查器对两处各要求普通版、分包版的完整起始标签各出现一次，核对计划中 6,147,220 字节的包和 SHA-256，再把这两个已验标签对齐。其余 main 内容逐字节相同。没有访问不存在的预演附件。新实验 ZIP 两种模式都从站内下载。

## 复查入口

从仓库根目录使用下列脚本。MODE 取 normal 或 pages，REV 用对应网站输入的完整提交号。预览是本地目录，脚本、运行输出和记录的摘要要对回产生它们的版本。

- 运行 `python -B -X utf8 research/first-edition-review/graph-paths-package.py` 从七个本地输入复核 ZIP 与六条命令。生成时使用了 `--write`。
- 运行 `node research/first-edition-review/attention-preview.mjs MODE WORK REV --graph-paths`，用仓库 preview.config.mjs 在回环地址服务 WORK/MODE。运行 `python -B -X utf8 research/first-edition-review/graph-paths-ui.py WORK MODE PORT PLAYWRIGHT_CLI`。最后一项是本地 Playwright CLI 的 JS 入口。初版浏览器脚本保留在 `9d0eadd91`，初始站点文件来自 `f23647a44`。
- 全书搜索使用 `node --max-old-space-size=2144 research/first-edition-review/attention-scan.mjs MODE REV graph-paths`。五个新增落点在[查询清单](graph-paths-search-cases.json)末尾。与下一次整站比较时，先保留 code-review 的旧层级摘要，再核当前 13 个新增目标和两个新增页面的公式变化。
- `attention-expected.mjs` 依次传四个本地目录，对应完整 code-review、字符集修正后的 zip-notices、八页 attention-decimal、本次修订后的 graph-paths。比较脚本要求原始站点输入与改动页记录对应。

未改动上线工作流，未公开版本或站点。
