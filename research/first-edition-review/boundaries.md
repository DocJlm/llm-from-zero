# 一枚编号能不能同时属于问题和回答

2026-12-13。网站输入 `f2a33dd43ca5daeef7638f386a2687f9e945b5d8`。从[第 1002 节](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md#answer-boundary)的截断例题往下看，接着比较没有丢失字符的两份样本。七组自写短例的分词结果来自[固定分词器与问答比对](../reading/cookbook-finetuning-20261213.md)，未使用上游课程的样本或图片作为网页输入。没有变更实验包。

## 三类差异

- 词根和词尾连起来时，独立编码前缀的最后一项是 1239，完整序列的最后一项是 4361。按前缀长度遮住前三格就没有目标。把换行放进前缀，前缀末尾的 187 保留，后面的 272 才是独立的词尾。
- 同一段颜色问答完整编号都是 6573、32、2502。前缀末尾若独占空格，单独编码会多一个 209。问号之后的空格归回答时，给 2502 整格计分才能把空格和正文一并保留。换行、完全移去空格的例子另列。
- 最后一个例子中 2502 同时含问题的尾部和回答的开头，仍有一个编号 80 可以计分，只检查目标数量无法发现漏掉 d。

[网页输入](../../docs/.vitepress/theme/data/answer-boundaries.json)给出文本、各自编码、合并编码和每个编号还原的片段。[位置计算](../../docs/.vitepress/theme/utils/answer-boundaries.mjs)限制在这些 ASCII 例子，从完整还原的片段计算区间。若分词器给出的偏移去掉了空格，直接拿它算区间可能漏判。没有把此展示当作任意语言、模板或跨字节分词的标签生成器。[交互组件](../../docs/.vitepress/theme/components/AnswerBoundaries.vue)明确标记跨界、被遮住与计分。示范错误的按长度屏蔽法，不能把它直接当训练建议。

## 试验记录

- [四项测试](../../tests/answer-boundaries.test.mjs)对回七组留存编号、同文不同边界、换行和漏标，并试过两种错误输入。重新生成目录后 549 篇正文加七个导航页，`npm test` 实际通过 664 项，无跳过。
- 界面测试用[操作脚本](boundaries-ui.js)和[本地入口](boundaries-ui.py)通过 Playwright CLI 打开独立会话。在[普通版](boundaries-ui-normal.json)和[分包规则版](boundaries-ui-pages.json)分别使用宽 320 暗色和 1280 亮色、字号 17 和 22 像素，共 56 组切换。用 Enter 和空格键轮换，另点击空格归属、打开再收起练习。逐枚比对解码文字、编号、身份和计分说明，检查是否水平溢出。查看普通版两张手机截图和一张桌面截图，四对跨版本截图的文件摘要均一致。未测实体设备。
- 两版各从 1509 把新标题搜到第一位，打开 1002，收藏后离开再返回，标题都在顶部以下 85 像素，随后取消收藏。各读到 27 个公式节点且没有渲染错误，未观察到水合不一致、页面脚本错误和 HTTP 错误响应。
- 本次[局部预览](attention-preview.mjs)覆盖 1002、1509、1510 三页。22 个其他页面只检查源文件存在。普通版三个页内的大包链接在分包版按计划改写，核实对应 ZIP 摘要，另检查小包地址保留。去掉已核实的标签差异后，三页正文在两版一致。未访问预定的发布地址。
- [全书检索](attention-scan.mjs)从 [graph-paths](graph-paths-index.json) 的 9,530 个旧标题和 [precision](precision-scan-normal.json) 的 9,531 个标题分别核层级。共 9,532 个标题，187 个分片。两种规则均做 [746 个查询](boundaries-search-cases.json)，80 个指定首项全部通过。[普通版](boundaries-scan-normal.json)与[分包版](boundaries-scan-pages.json)命中集合及前十六项顺序的汇总摘要一致。
- [复算](boundaries-expected.mjs)先提取两套旧站所有公式，再按两种规则分别换入本次渲染三页。1002、1509 的公式逐项未变，合并 1510 后与此前公式预期一致。[下轮预期](boundaries-expected.json)是 556 页、557 个网址、20,761 个公式节点及 4,197 个块级节点，实测篇章数和计算预期分列。旧整站仍对应 `8cecc8903`。本次没有执行最终全站重建、分包和上线。

## 复查命令

在项目根使用 Node 22.23.2、Python 3.13、Playwright CLI。WORK 指新的预览目录，先保留前次结果。REV 为本页开头的输入，OLD 为上次完整站点目录，CLI 是 Playwright CLI 的 JS 文件。两次模式 MODE 传 normal、pages，PORT 用各自回环端口（本轮 4353、4354）。构建设 GOMEMLIMIT 为 320MiB，GOMAXPROCS 和 RAYON_NUM_THREADS 为 3。历史报告按各自提交固定的脚本校验。

1. 执行 `npm.cmd run catalog` 后 `npm.cmd test`，UTF-8 输出存 WORK/test.log。
2. `node --max-old-space-size=2144 research/first-edition-review/attention-preview.mjs MODE WORK REV --boundaries`
3. `node --max-old-space-size=2144 research/first-edition-review/attention-scan.mjs MODE REV boundaries`
4. `python -B -X utf8 research/first-edition-review/boundaries-ui.py WORK MODE PORT CLI`
5. 两版完成后执行 `node research/first-edition-review/boundaries-expected.mjs OLD WORK`。
