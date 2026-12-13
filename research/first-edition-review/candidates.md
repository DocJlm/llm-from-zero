# 四对资料，第一问能看到几份

2026-12-13。网站输入 `60388b973d9bda026ae92dcc44989e8648f05809`。沿用 [Lab89 的四份资料](../../labs/89-retrieval-vectors/corpus.json)及[第一问可接受的证据](../../labs/89-retrieval-vectors/queries.json)。在[第 1507 节](../../docs/zh-cn/course/15-applications/retrieval-vectors.md#candidate-batch)比较每批一对、两对、四对的差别。选题来自[固定数据与界面复查](../reading/self-atom-bge-20261213.md)，输入是教材原有情境和新设内积，没有引入上游题库。可回看 [DPR 的批内负例](https://aclanthology.org/2020.emnlp-main.550.pdf#page=3)。

## 哪些数可以单独核对

- [算式](../../docs/.vitepress/theme/utils/candidate-batch.mjs)只取第一问，固定顺序，每次在微批内归一化。只认 T01 与同时认可 T01、T05 时，候选概率一样。温度 1、四对同批时，T05 对应分数的偏导数由约 +0.6439 变到 −0.0871。只保留前两份资料，标记后一批的正例不会改变这一问。当前集合不包含另一份可用材料 T10。
- [五项测试](../../tests/candidate-batch.test.mjs)包括逐项核资料、单候选、同分数两份标签、边界输入及 12 种设置的中心差分。对每个参与的分数分别增减 0.00001，差商与解析梯度之差小于 0.00000001。它是单行对分数的梯度，未训练检索模型。运行目录生成后有 549 篇正文、七个导航页。全套 669 项通过，无跳过。

## 浏览器和索引

[组件](../../docs/.vitepress/theme/components/CandidateBatch.vue)在普通版和分包规则版都通过浏览器搜索定位。先从 1509 进入，键盘切换选项，再用鼠标切换，展开和收起推导，检查每个按钮选中状态、四行的内容、条长、损失与梯度方向。Python 另算指数和与梯度给[浏览器脚本](candidates-ui.js)比对。宽 320 暗色、1280 亮色各试 17、22 像素，合计 96 组。收藏返回后新小节位于视窗顶部以下 85 像素。无记录到页面错误、横向溢出或公式错误，目标页有 35 个公式节点。查看普通版两张手机截图和一张桌面截图，四对跨版截图摘要逐对一致。[普通版记录](candidates-ui-normal.json)及[分包版记录](candidates-ui-pages.json)保留构建、测试脚本和截图摘要。

每种规则分别从全部 Markdown 生成搜索索引。9,533 个标题，去掉本节后其余标题层级与 [1002 批次](boundaries.md)对上。187 个分片全部校验，747 个查询实际打开 186 个分片。81 个指定首项通过，命中集合和前 16 项顺序的摘要相同。见[查询](candidates-search-cases.json)、[普通版结果](candidates-scan-normal.json)和[分包结果](candidates-scan-pages.json)。

[下次全站预期](candidates-expected.json)由旧站 `8cecc8903` 和这次四页局部生产输出复合计算。逐页换入 1002、1510、1509、1507，核对应用实验包与微调包的下载目标和哈希，前三页经下载地址归一后的正文与上批相同。预计 556 页、557 个网址、20,761 个公式节点、4,197 个块级节点。首次复算在 800 MiB 老生代上限遇到堆耗尽，调整为单独保留每段公式文本后同一上限通过。Vite 输出仍有大于 500 kB 的分块提示。没有完整重建、验证全部外链、生成公开分包或上线。

## 复查入口

使用 Node 22、Python 3.13 与 Playwright CLI。在项目根选择新的 WORK，OLD 指向旧站的本地完整预览，CLI 指 Playwright CLI 的 JS 入口，REV 为上面的输入提交。环境设置 GOMEMLIMIT 为 176MiB，GOMAXPROCS 与 RAYON_NUM_THREADS 均为 2，NODE_OPTIONS 为 `--max-semi-space-size=8`。MODE 依次取 normal、pages，PORT 取不同空闲回环端口，本轮为 4357、4358。以后复查历史结果要对应当批脚本。

1. `npm.cmd run catalog`，接着 `npm.cmd test`，UTF-8 输出保存在 WORK/test.log。
2. `node --max-old-space-size=1100 research/first-edition-review/attention-preview.mjs MODE WORK REV --candidates`
3. `python -B -X utf8 research/first-edition-review/candidates-ui.py WORK MODE PORT CLI`
4. `node --max-old-space-size=1750 research/first-edition-review/attention-scan.mjs MODE REV candidates`
5. 两版结束后执行 `node --max-old-space-size=800 research/first-edition-review/candidates-expected.mjs OLD WORK`。
