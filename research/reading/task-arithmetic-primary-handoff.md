# Task arithmetic 研究交接

用途：1009模型合并一手证据；仅研究包。未写或修改docs、labs、已冻结Lab54或其他代理文件，未commit/push/deploy。

## 完成范围

- 原文 `2212.04089v3`（2023-03-31）31页逐页全文TXT+实际PNG，正文、附录、20图、12表全读；参考条目读取不等于105篇被引文献已读。
- 首先实核已有PDF/abstract/31TXT/31PNG共64项身份；原manifest保持原状。PDF SHA `6d8bb9f18b58f6cafae018139746afc90023be5dc18586b665863db5028c4191`。
- 官方仓库固定 `826a64c67082fab0f40628233287948f0f8d7fa3`，26个tracked文件；实际全文21文件2548行，未读5项如实标记。固定代码早于paper v3。先API403、后gitclone成功的实际获取过程保留。
- 22项原创算术/API检查通过。仅CPU标量、原创两个隐藏单元网络和微小tensor；没有载入/微调大模型，没有下载权重或数据，没有质量/耗时/显存实测主张。

## 文件入口

- `research/reading/task-arithmetic-primary-notes.md`：概念/证据/拆分/搜索/预算/未知/教学继承。
- `research/reading/task-arithmetic-primary-page-ledger.md`：31页逐页细目。
- `research/reading/task-arithmetic-primary-code-ledger.md`：实际21源码范围与逐文件要点。
- `research/manifests/task-arithmetic-primary-code.json`：Git来源、文件SHA、行数、AST定义范围及未读状态。
- `research/manifests/task-arithmetic-primary-snapshot-verification.json`：最初64项实核。其“尚未阅读”状态属于最初获取核验时点，后续已读状态在逐页台账，未回填改写历史。
- `research/task-arithmetic-primary-arithmetic.py`、`research/reading/task-arithmetic-primary-arithmetic.json`：22项真实检查及源码SHA。
- `research/reading/task-arithmetic-primary-freeze.json`：本批产物与全部来源身份；生成后只读。

## 最该保留的条件

1. 所有论文实验来自同一预训练起点；同架构/同shape不证明参数坐标语义对齐。两神经元置换反例完整可复算。
2. 图2的98.9%、附录T5的96.7%都是归一化保留，不是原始准确率；图3平均所有8任务，图16只平均纳入任务。多任务联合训练.994高于本法最好.912。
3. λ依验证选择；8任务相加不是终点简单平均。两向量λ=.5才等于两终点平均；8向量λ=.3的基座仿射系数−1.4。
4. B6把梯度上升终点做插值后能比普通FT向量取负有更优tradeoff；不能据主表未插值GA终点崩溃宣称普遍优越性。负向降低准确率不是可靠删除/隐私遗忘保证。
5. E1情感类比需要目标无标注文本；两λ选择使用哪个域标签未完整公开，不能假称任何阶段都不需要目标标签，也不能断言实际泄漏。当前公开代码不补足。
6. E3三独立λ含端点实际1331点，论文的10³/10是约数或计数不精确；表12某些子群降低，只有正确平均层次成立改善。
7. GPT2主表与RTP的提示、评测器、指标均不同；采样温度/top-p/长度未完整公开。图片方法固定head，不是在不同输出头之间自动解决shape不一致。
8. 官方README C+B-A在该SHA缺__sub__，tiny tensor复现TypeError；正确表达可写C+B+(-A)。代码对缺key/shape广播不严格拒绝，也不检查base身份。不能按几十行接口直接承诺任意HF模型合并。

## 下一步边界

Root可将本包用于1009具体设计，比较Model Soups/TIES/DARE等时仍以各自独立已读资料为准。本子任务未制作章节或Lab，不补外部模型训练、模型许可兼容或新模型tokenizer等未经核查细节。官方NLP完整脚本/模型卡和数据条款未继续外扩，缺口已在笔记列出。源快照按仓库约定不提交，研究台账和来源SHA可随root后续备份。
