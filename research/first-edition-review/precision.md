# 第 1510 节，平均精度与截断名次

2026-12-13。网站输入 `4ec728c66f18304ee17c2c2f7197a77d0468e635`。本次只改[检索评价](../../docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md#average-precision)一课及相应目录、[网页交互](../../docs/.vitepress/theme/components/PrecisionSteps.vue)、[计算](../../docs/.vitepress/theme/utils/precision-steps.mjs)和[测试](../../tests/precision-steps.test.mjs)。计算分母的来源和课外练习见[语义检索补读](../reading/cookbook-semantic-20261213.md)。没有更改已有的 Lab92 或 ZIP，也未用保存截图中的分数代替新实验。

## 三份材料如何计分

从 [H01、H02 原输入](../../labs/92-rag-evaluation/metric-cases.json)出发，H01 含 A、B、C 三个二元正例。网页只移动 D，其他项保持 B、A、C 的原先顺序。每次命中记下当时的查准率。因为名次只可能是 1 到 4，网页把每个加数用十二分之几精确累加，最终除以 3。H02 首项命中唯一正例，各档 AP 都是 1。用两题等权求 MAP，未纳入没有正例的题。

以第三名为截断点时，D 在第二位或第三位都得到 P 为 2/3、RR 为 1，AP 分别为 5/9 和 2/3。改看前两名，D 在第三位时 AP 是 2/3，完整分母保留了 C。恢复 H01 可读到 7/18 和 25/36。代码拒绝四个位置之外的名次和深度。全书目录 549 篇加七个导航页，`npm test` 共 660 项通过，无跳过，含新增四项。未用 AP 结果推断生成答案质量。

## 实际浏览与回读

[预览器](attention-preview.mjs)的 `--precision` 模式选第 1509、1510 节，保留本地搜索和附件改写。普通版、Pages 规则版各渲染两页。另有 14 个站内 Markdown 目标只核实文件存在。两页的应用包在普通版为站内链接，另一版改指本地预演标签的预定附件地址。逐项检查两处标签次数及下载计划所列 ZIP 摘要，只有这两处链接对齐后再比较正文，其余相同。本次没有访问虚构附件或发起发布。

- [浏览器操作](precision-ui.js)由[本地运行入口](precision-ui.py)通过 Playwright CLI 调用，每版独立临时服务和浏览器配置，结束即关。宽度 320 暗色与 1280 亮色，各试 17、22 像素两档。四个位置乘四种深度，一共 128 次。用另写的 Python Fraction 逐档核次序、每行加数、P、RR、AP 和 MAP，另核重置、按钮按下状态、整页和组件横向尺寸。用键盘 Enter 和空格切换，点击恢复按钮。未做实体手机或读屏器实测。
- [普通站浏览记录](precision-ui-normal.json)和[分包站浏览记录](precision-ui-pages.json)均从第 1509 节打开搜索，首项点到新标题。收藏、换页和重新打开后，标题返回距顶部 85 像素，随后取消收藏。每次读到第 1510 节 29 个公式节点，无公式渲染错误。四对截图摘要分别相同，查看了普通版两张手机宽度和一张桌面宽度的组件截图。未发现脚本错误、水合不一致或 HTTP 错误响应。
- [全目录扫描](attention-scan.mjs)对[原有用例加新标题](precision-search-cases.json)在普通和分包规则下分别构建搜索索引，旧 9,530 个标题的层级摘要不变。共 9,531 个标题，187 片，745 个查询，79 个指定首项全部通过。[普通版](precision-scan-normal.json)和[分包版](precision-scan-pages.json)每次命中集合和前十六项顺序的总摘要一致。
- [增量核对](precision-expected.mjs)从上次两个整站的实际页面逐页提取原公式。第 1510 节原有 18 个表达式仍按原顺序出现，增加 11 个，含两处块级。两种模式独立得出相同的[下一轮预期](precision-expected.json)，目录页 556、含外入口 557 个网址、预计 20,761 个公式节点与 4,197 个块级节点。尚未按本次输入重建整站、逐件解包或在线核验。上次完整站点的结果仍归 `8cecc8903`。

## 重做

以本次网站输入与本批复核脚本，使用 Node 22.23.2、Python 3.13 和 Playwright CLI，在仓库根目录运行。保存输出时先把既有记录另存。WORK 取新空目录，OLD 是上轮完整预览根目录，REV 为本文开头的提交，CLI 为 Playwright CLI 的 JS 文件。MODE 分别用 normal、pages。PORT 为临时本地端口，本轮用 4353、4354。以下只列出命令模板。

1. `npm.cmd test` 的 UTF-8 输出保存在 WORK/test.log。测试执行前已运行 `npm.cmd run catalog` 并确认目录改动仅两行。
2. `node --max-old-space-size=2144 research/first-edition-review/attention-preview.mjs MODE WORK REV --precision`。对两版再运行 `node --max-old-space-size=2144 research/first-edition-review/attention-scan.mjs MODE REV precision`。构建与扫描均设 GOMEMLIMIT 为 320MiB，GOMAXPROCS 和 RAYON_NUM_THREADS 均为 3。
3. `python -B -X utf8 research/first-edition-review/precision-ui.py WORK MODE PORT CLI`。完成两种模式后运行 `node research/first-edition-review/precision-expected.mjs OLD WORK`。
4. 下一次统一重建以上轮 `graph-paths` 为完整基准，新增查询和预期使用 `precision`。历史脚本输入按各自提交取，旧报告不改。
