# 改完七处讲解，原来的链接和搜索还能用吗

[独立读者预演](reader-pairs-20261228-result.md)的文章来自私有作者 `b3be711c3`，对应临时读者 `feaeda6d3`。本文单列预演之后的作者改稿，不把前一次整站构建的成绩移用到后来版本。

- [抽屉标签](../../docs/zh-cn/labs/label-window.md)从无法区分的 704 对推到整套题最多答对 3,520 题。[修订单](../../docs/zh-cn/labs/revision-ledger.md)分开计算 2,670 条只有值对和 4,053 组稳定出错。[Mistral 通用带读](../../docs/zh-cn/papers/mistral-general.md)区分两组选一的自造例子与配置中只有一组的 128 个候选。[复跑与原路由函数实算](window-evidence-20261228.md)列出输入和分母。
- [Phi 的 30 秒边界](../../docs/zh-cn/papers/phi-speech-inputs.md#audio-boundary)对照分块与完整窗口。[Voxtral TTS](../../docs/zh-cn/papers/voxtral-tts.md)解释先减后取舍与先取舍再减的差别。[打包练习](../../docs/zh-cn/labs/codec-packing.md)补明两份文件同名时怎样读回和命令行标准样本为何不同。见[原表与离线复算](audio-boundaries-20261228.md)。
- [同名课](../../docs/zh-cn/labs/graph-paths.md#broken-link)加了一个纸上对照。假定两间教室相同，错误引用照样会断在中间节点。下载包和交互仍用两间不同的教室。[原图的两种接法](../reading/rag-step-joins-20261228.md)分别用逐项枚举与 SQL 核对。

[渲染程序](seven-passages-20261228.mjs)重新生成七页的正常 Markdown 和搜索文本。与改稿前逐页比对，前置元数据相同，保留旧标题锚点，仅增加 `audio-boundary`。新版本合计 61 个标题、27 道带 check-question 标记的自查题、22 处根路径写法的内部链接。链接以目录目标核对，不包含对所有片段的浏览器点击。相关 32 项 Node 测试来自 phi-pairing、paper-links、course-directory、lab-directory、search-markdown、search-reuse、reading-position 七个测试文件。两次渲染结果逐项一致。[版本摘要](seven-passages-20261228.json)

新版 [Phi 控件](../../docs/.vitepress/theme/components/PhiPairing.vue)采用前次浏览器临时覆盖的样式，文件 SHA-256 与 `reader-pairs-20261228.json` 中的 `stylePreview.proposed` 相同。用 Vue 编译器复核脚本、模板和作用域样式。该对照只改变触控高度、断行和平衡排版，没有在旧站点回填新版文件。

## 搜索时新增的一节会挤掉旧结果吗

用[重建脚本](seven-passages-20261228-index.mjs)在内存中分别读取[七处改动前](seven-passages-20261228-index-before.json)和[改动后](seven-passages-20261228-index-after.json)的内容。以目录顺序重建的改前索引与读者版按同一顺序重建的字节摘要一致。新版从 9,688 节到 9,689 节，目录顺序下分为 190 片，211,909 个词项。目录顺序分片数不作为下一次分发时的固定要求。

- 560 个标题都能把对应页面排在首位。758 项常规查询中，0、p、人、DeepSeek、的、分也的命中数量各增减一项，首个结果没有变化。三项预期查空、92 项指定首位和原有 97 条小节查询均保留原来的判断。97 条中有一条目标仍在第三。
- 读者版新加的六个小节定位词均保留首位。另测 480400、4053、默认文件名相同、3.386、两次空答案、topk_group、合唱团也搬到松木教室。这七条改前查空，改后均只有一个结果且指向预定页面，480400 直接落到新增小节。
- 首次误把维护笔记里的“下拉选项”当成了课文用语，查空。单独核分词，正文里没有“下拉”“拉选”“选项”三个连续字对，不能把这个结果报为命中。按实际正文“默认文件名相同”另外核定位。

以上是 Markdown、搜索与组件层的检查。独立读者站点还需接入这些改动，重新构建并实际点击新增入口。
