# 分组计数、已发布文件与窄屏阅读

2026-12-11 至 12 日。本轮内容提交 `4b125bb1a`，承接 `8444b584c`。以[核对表](record-weights-verified.json)和[汇总检查](record-weights-verify.py)为准。所有站点检查在本地完成。[普通构建](record-weights-build.json)及[分包预演](record-weights-stage.json)均有压缩后单文件超过 500 kB 的提示。[618 项测试](record-weights-test.json)通过，无跳过。未公开仓库，没有上传分包。

## 读者看到的数字从哪里来

- [拆一行记录](../../docs/zh-cn/labs/practice-audit.md#split-one-record)使用原练习包中的四行数据。每次选定其中一行，穷举两条非空记录的题数和答对数，全部 110 组都保留 28/40。每条练习占同样权重时的平均、每道题占同样权重时的平均与达标次数分列。练习用的是可能的计数组合，没有恢复学习者的逐题历史。
- [遮住一次评分](../../docs/zh-cn/labs/tinystories-audit.md#hide-a-prompt)使用六个原创评分，核 64 种保留方式。两个三分同时消失后，两个平均数都变成 7.5。完整表是 6。练习包中保存了早期章节副本，本轮新增的网页题不在那个历史包中。包内的代码和输入依然能够执行新增操作。
- [多模态末课](../../docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md#review-bounds)沿用原来的六个题号及标题。解答改为原位置展开。补入逐题表，区分待审、定位失败和未回答。若只有两条待审且其余状态不动，全计划中至多有八份已确认支持的回答。这里没有使用 Lab114 的音频作答。
- [TinyStories 文件账单](../../docs/zh-cn/models/tinystories.md#mask-storage)新增[两份 1M 文件的成员核对](../reading/tinystories-storage-20261211.md)和[单层与双层的四次完整读取](../reading/tinystories-pairs-20261211.md)。六个固定版本都另取[版本目录的实际响应](record-weights-new-sources.json)，为每项登记 HTTP 200、标题、时间及网页摘要。部分目录在网页检索工具中不可读，随后按作者公开的固定目录路径直接取回。只核文件结构、字节与来源，未运行这些模型，也没有把其他八个发布项算进权重字节核验范围。

[两个 ZIP 的复算](record-weights-cases.py)先查已冻结的包和成员身份，再从网页 Markdown 取出操作命令。分别用 64 位 Python 3.13.7 和 32 位 3.12.4 在临时目录实跑。[结果](record-weights-cases.json)对回了[独立分数和计数推导](../reading/record-units-20261211.md)，也核过重复编号和已有结果目录两种报错。`record-weights-cases.py` 直接运行只比对，`--write` 用来建立本轮记录。

## 手机横向溢出怎样发现和复测

第一次试读时，练习 8.16 的两个相邻采样时间写在同一个长区间里。手机宽度 320 像素、字号 22 像素时，整页宽度涨到 339 像素。改为分别解释采样时刻和排除边界。继续核对时，发现其他页的长公式以及代码块负外边距也会超出折叠框。

1. [折叠内容扫描](record-weights-layout.js)从 538 页课程、专题、带读与实验的 HTML 提取折叠区块。统一放进普通文章的 272 像素正文栏，全部展开，去掉外部媒体请求，等待字体就绪。在上述宽度与字号下，3044 个区块中有 24 个横向超出 1 像素以上。[修订前及试加样式](record-weights-layout-before.json)含 11 个有长公式的区块和 13 个代码块边距问题。这 3044 个区块含组件自己的折叠内容。
2. [原页逐处打开](record-weights-spot.js)再按原文章、原序号用键盘实际展开对应的 24 处，覆盖 21 页，每处测 16、19、22 像素字号。[修改前](record-weights-spot-before.json)的 22 像素档有 10 次整页超过 320 像素，最长为 459 像素。仅修订折叠框后，视觉序列课的框外正文仍会超宽，因而继续查正文。
3. [行内公式段落检查](record-weights-math.js)把含行内数学且不含陈列公式的段落单独放入相同正文栏。扩展修正前的 [6818 个段落里有 24 个超宽](record-weights-math-before.json)。这次的计数单位是段落，不能与折叠项数相加。最终窄屏样式让长公式在自身范围内横向滚动，并取消折叠题中代码框的横向负边距。
4. 在[普通版](record-weights-ordinary-width.json)与[分包版](record-weights-staged-width.json)分别复测 [相同条件](record-weights-width.py)。两项隔离检查均未再发现超宽，合计核 3044 个折叠区块和 6818 个行内数学段落。24 个原页位置逐处复测通过，长行内公式可滚动至末端。视口为浏览器模拟。片段检查不能替代所有实机、所有控件状态和其他媒体的逐页验收。

## 两套构建的实际范围

[浏览器程序](record-weights.js)对照[普通站](record-weights-ordinary-browser.json)与[分包站](record-weights-staged-browser.json)。两个实验和一节课在 320、390、1280 像素下逐题用键盘开合十二题，含原有六题。390 宽度完整走完 110 种拆分和 64 种评分可见状态。另两种宽度各取 29 种和 6 种。三档都查第十六编七次计数输入和 TinyStories 七套配置的两种条件。实际下载两个 ZIP 再复算。已查看普通版九幅组件截图，分包版中七幅逐字节相同。另两幅已并排核对。[像素比较](record-weights-pixels.json)显示，390 像素视口下缺分练习与末课组件分别只有 6 个和 1 个像素颜色不同，位于控件或面板圆角，尺寸、显示内容和操作结果一致。[复核程序](record-weights-pixels.py)只读截图。四个小节都能通过搜索框直达。[普通站续读](record-weights-ordinary-positions.json)和[分包续读](record-weights-staged-positions.json)各核 360 与 1280 宽度、四个页面、每个页面两种返回方式，最大段内位置偏差 0 像素。另检查收藏及移除。

[核查入口](record-weights.py)复核 [103 个专题的 434 处来源、420 个地址和 145 张带读卡](record-weights-sources.json)，历史访问记录只在来源未变时沿用。[源码入口](record-weights-code.json)核 300 处。[折叠标题与问题](record-weights-entries.json)包含 2805 个源码中写明的折叠项，四类 538 页都至少有一项。这个数量不能当成习题总数或教学质量结论。[页面可达性](record-weights-routes.json)核 3810 条关系，[546 页正文](record-weights-links.json)核 12733 个本地链接和 9863 个页内定位。

[普通搜索](record-weights-index.json)分 182 份，[分包搜索](record-weights-pages.json)分 183 份。两版有 2594 个内部文档编号不同。按页面地址和段落锚点配对后，文档 9456 项、词项 201987 个，核 3949256 条词频记录。654 个查询的命中集合和前 16 名一致，新增四项都排首位。[180 节课](record-weights-pagers.json)双向各 179 次跳转，跨 16 个编界。[分包对照](record-weights-staged.json)核 20580 处公式、155 个站内包与 29 个附件。[普通预览](../reader-archive-audit-v1/production-downloads.json)从 282 个页面取得 184 个 ZIP，核 1063 份说明和许可文件的 768 个相对链接，未见缺失。

## 构建位置

D 盘余量不足以再保存两套构建。本轮使用 C 盘独立临时目录。在新目录模式下，用同一进程环境的 `LLM_BOOK_REVIEW_DIR` 指向已经创建的绝对路径，普通构建输出到其尚不存在的 `normal` 子目录，在 4271 端口预览。`npm run stage:pages -- first-edition-rehearsal` 会另建随机 `pages-` 子目录，分包检查在 4268 端口临时预览。外部目录由本轮运行环境显式指定，原来未设置变量的常规构建路径不变。不同轮次必须使用各自记录的输入树、资源和摘要。不得把较早的 4270 预览当成本次结果。后续工作见[首版清单](../first-edition-remaining-20261021.md)。
