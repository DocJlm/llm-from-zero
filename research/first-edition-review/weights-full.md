# 七处正文修改合入整站后，搜索和练习还能对上吗？

2026-12-14，在私有提交 `c4b23bcb705677ea7c9a894525f47a1d1bad0235` 上顺序构建普通版和带 Pages 下载规则的本地预览。与[上一次整站检查](joined-book.md)相比，课程补上平均精度、回答边界、候选集、优化器对象和任务权重。两个模型专题补上角色编号和专家适配器。两次构建使用同一份已提交的[预期](weights-expected.json)，[联合结果](weights-joined.json)只对应本地演练。

## 从一条查询查到整个索引

搜索“十二道题没变，权重调到多少会打平”，两版的第一项都落在[第 1401 课的任务权重](../../docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md#task-weights)。选 T1 占四成，两组各得 60%。改成逐题等权，再把第三项标为未测，甲的区间为 58.33%–83.33%，乙为 41.67%–66.67%。两条斜线区间相交，页面收回了名次判断。

| 检查 | 实际范围 |
| --- | --- |
| [页面和标题](weights-index.json) | 每版目录 556 页，另有外层入口。原有 9,530 个标题保留层级，新增 7 个标题能在网页和索引中逐个对应。20,761 处 KaTeX 中含 4,197 处块级公式。按页提取 TeX，顺序摘要符合预期。 |
| [正文和词频](weights-postings.json) | 每版 549 个 main 区域与上次同模式整站逐字一致，只有上述七页改变。在七页及相邻一页中，把指定的分包下载链接还原后，八个正文摘要逐个匹配预期。每版 187 个分片均核过文件名与完整性值，重建出 209,714 个词条和 4,032,784 项词与字段、文档的对应关系。按文档网址排序后核对字段长度、存储信息和逐项词频，两版均符合构建前的预测。 |
| [实际加载器](weights-search.json) | 751 条查询在两版得到相同的命中集合和前 16 项顺序。85 个明确指定首项的用例全部符合预期，3 条预设空查询无结果。各读到 186 个分片。6,461 对分数有浮点差，最大绝对差约 3.64 × 10⁻¹²。命中集合相同不能证明每个结果都相关。 |
| [静态网页和目录](weights-checked.json) | 每版正文区 13,152 个站内页面链接，含 10,237 个锚点链接，无未解析目标。866 个先修、2,473 个相关入口、310 个代码入口对上目录。先修显示名与目标标题有 323 处不完全相同，按编号和地址核对。549 个来源面板共 2,204 条记录。项目内 814 个 Git 对象在本地历史中核对。未代替技术命题审校和匿名访问检查。 |

## 在两个浏览器宽度下实际操作

[普通版](weights-browser-normal.json)和 [Pages 路径版](weights-browser-pages.json)各用 320 像素深色与 1,280 像素浅色。四组各点七条搜索首项、逐页打开七个改动页面，再操作注意力矩阵和教室路径练习。收藏两页，从阅读记录返回，章节标题回到距窗口顶端 85 像素，再移除收藏。每组键盘触发三个实验包和三个说明文件的下载，合计 24 份，与源文件逐字节相同。没有发现本轮监听的页面错误、加载失败和水合不匹配。

逐项比对两个字号下的控件。每组都遍历 61 个权重和两种缺测条件，共 976 次。六个[此前分开核过的练习](weights-controls.json)每组另查 16、7、12、12、9、24 个状态，合计 640 次。两版七个练习的 56 张控件截图均与先前局部预览的摘要一致。另有两组整窗截图用来检查注意力和教室路径。四对中只有桌面注意力截图的一处像素不同，位置在左侧栏 (231,464)。已查看对应画面，练习读数、正文和选中项相同。这里使用浏览器视口模拟，未覆盖所有真机。

## 文件、外链和恢复

- [普通下载](weights-downloads.json)核对 198 个压缩包，[分包版](weights-pages-downloads.json)核对 169 个站内包。两版分别核过 828、564 个包内相对引用。另逐项读取 [3,520 个](weights-assets-normal.json)和 [3,483 个](weights-assets-pages.json)映射资产。分包版 29 个预留附件与 20 个历史文件的原地址均返回预期的 404。
- [传输记录](weights-transport.json)包含 11 项发布测试和 actionlint 1.7.12 检查。本地回环传输站点压缩包 298,841,038 字节和 29 个预留附件 738,668,835 字节。恢复站点后，753 个读者路径和其余 5,504 个文件全部通过本地 HTTP 读取并核对，共 803,216,191 字节。没有远端附件、公开标签或线上页面。
- [外部增量](weights-external.json)比对旧版和两份新站的正文链接，5,331 处增至 5,342 处，未删除旧位置。新增的 8 个外部地址均返回 200 并匹配内容标记。四处代码文件按 GitHub blob 校验，另检查行号所指内容。上次超时的 NeurIPS 2017 摘要和论文这次均返回 200，11 页论文与已存原件摘要一致。没有重新访问全部历史外链。
- Node 22.23.2 两次构建进程耗时 408.1 秒与 459.3 秒，三秒采样的进程树私有内存峰值约 5.76 与 5.55 GiB。Pages 版主机可用物理内存一度仅约 85 MiB。两版均出现前端分块超过 500 kB 的提醒。全站 687 项测试全部通过，无跳过。

## 复核入口

工作目录保持开头的构建提交，补入本次 research 下的检查程序。保留旧整站目录 OLD，使用新的空目录 WORK。模式 MODE 依次为 normal 和 pages，端口 PORT 分别为 4339、4340。以下脚本名相对 research/first-edition-review，从仓库根目录执行。依赖沿用[旧版检查环境](joined-book.md)，另需 Pillow 比对截图。

1. 两版分别运行 `python -B -X utf8 joined-build-windows.py WORK MODE`。随后执行 `node local-preview-index.mjs WORK weights graph-paths weights`、`node weights-postings.mjs WORK OLD` 和 `node local-preview-search.mjs WORK weights`。保存 `npm test` 的 UTF-8 输出到 WORK/test.log。
2. 用 `python -B -X utf8 weights-full.py WORK MODE PORT browser CLI` 和同入口的 `WORK MODE PORT files`，CLI 指向 Playwright CLI 脚本。运行 `weights-controls.py WORK CLI` 复查六个练习，使用 4341、4342。再运行 `weights-full-check.py WORK`。
3. 用 `weights-full.py WORK pages 4340 transport ACTIONLINT` 在同卷完成临时打包和恢复。运行 `weights-full-external.py WORK OLD`，需要时附加代理地址。最后 `weights-full-summary.py WORK` 复核各份记录。复跑应另存资料，避免覆盖本次记录。完整首版、对外分发权利和公开站点仍须分别验收。
