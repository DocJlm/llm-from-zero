# 第六编601/602与Lab25冻结交接

交接日：2026-09-19。已完成本批两篇原创主线草稿、标准库CPU实验、来源精读与局部验证。只修改获分配的 attention 草稿、研究、缓存、manifest及Lab25路径；未改docs、共享配置/依赖、catalog/build，未发布。请根代理审校后移动；此后子代理冻结这些路径，等具体修正反馈。

## 正文与目标路径

| 草稿 | ID/order | 建议目标 |
|---|---|---|
| research/reading/attention-drafts/sequence-models.md | course-sequence-models /601 | docs/zh-cn/course/06-transformer/sequence-models.md |
| research/reading/attention-drafts/causal-attention.md | course-causal-attention /602 | docs/zh-cn/course/06-transformer/causal-attention.md |

601正文7202字符，602正文8251字符；各6题及details答案。先修ID和链接与当前实际catalog交叉核查，601承接506。603多头/位置内容只作自然衔接，不写占位页或不存在的链接。

601从同末词的不同历史解释bigram能力边界，给出共享参数RNN逐步状态、矩阵形状与输出头；标量实际递推、梯度连乘条件；区分训练位置并行/样本并行/生成依赖以及路径长度/总计算量。

602完整手算三位置QKV、缩放、逐行mask/softmax、V混合；明确位置分布与词表分布区别；加入mask错误、前处理未来泄漏、标签复制捷径、无位置单层末查询前缀置换条件。不能将该不变性推广到所有深层因果网络。方差推导明确iid条件，而本例Q=K不满足该条件。

## Lab25与检查

核心文件：

- `labs/25-attention/attention.py`：标准库矩阵运算、稳定softmax、三投影/单头方形因果注意力、bigram表、单层RNN、NLL、扰动和数值导数、真实JSON报告。
- `labs/25-attention/check_examples.py`：22项测试通过。闭式两项/三项权重比例、常值V、凸组合范围、QK和V不同宽度、因果前缀一致性、未来扰动/导数、上游泄漏反例、复制策略独立NLL公式等。
- `labs/25-attention/README.md`：命令、字段、手算、变体、排错和边界。
- `labs/25-attention/validation/default/report.json`：已实际运行的报告，含程序SHA与Python3.12.10；没有训练日志或模型能力宣称。

实际输出：

| 核查 | 结果 |
|---|---|
| 两段标量RNN末状态 | ±0.36339948438905245 |
| 固定两类输出头概率 | [0.6741024356,0.3258975644]及互换 |
| 因果attention输出 | [2,0]；[0.6604769013,2.6790461973]；[1.5034898435,3.0069796870] |
| 未来输入数值导数 | 因果0；无mask0.9144141303707441 |
| 提前加入下一行后的第1行输出 | 原[2,7.2177187300]；未来改变后[20,-16] |
| 同位标签/正确下一位标签平均NLL | 0.00009079573746717529 /10.000090795737467 |

无多头/位置/残差/归一化/完整Transformer训练，未下载模型权重、运行上游代码或API。上游SDPA仅用于核查标准机制，不伪称标准库循环实现了融合内核。

## 原始阅读

`research/reading/attention-primary.md` 保存详细证据、论文内部差异、源码对应；`attention-source-records.jsonl` 共18条实际范围：

- Attention Is All You Need **arXiv v1**全部15页文字及15页渲染图，包括正文、参考列表、4表5图。SHA `0a9bff1be3575cf9fe26a4a3d3a9175bc791ecec90de8b9deba4cff75d2b9476`。引用列表内的论文并未因此标为通读。
- nanoGPT固定提交 `3adf61e154c3fe3fca428ad6bc3818b27a3b8291` 的model.py前90行，核心CausalSelfAttention第29—77行完整；文件整体状态partial，未把其他GPT方法计入本批。
- PyTorch2.8 RNN和SDPA两个完整API正文（含参考代码/形状/说明/示例），缓存HTML主体也已提取复核；链接的内部算子源码与CUDA内核未读。

四个来源下载manifest为 `research/manifests/attention-*.json`，获取时的acquired_not_read不冒充完成状态；实际范围以reading为准。所有源SHA通过复核。缓存 `.references/attention-primary/**` 不提交。

后续603作者须注意原v1内部信息：p4多头公式漏写输出W^O但图2有输出Linear；p5FFN内部宽度2048，p9表3base却写1024，且C行1024/53M与base65M亦不一致。当前601/602不采用这两个配置争议，不自行订正成作者说法；后续需要核后版本或对应实现再引用。单头比最佳设置低0.9BLEU是dev/未checkpoint平均的指定消融，不能与测试主表拼比。

## 局部验证与复验

`research/reading/attention-validation.json`：两页frontmatter/先修/相关ID/内部链接通过；12个details答案；166处数学经KaTeX与Vue编译通过；两段Python正文代码分别独立执行，实际stdout在 `attention-snippet-validation.json`。本子任务没有做全站构建、搜索或手机浏览器验证，交根代理集成。

从仓库根目录复验：

```bash
python -X utf8 labs/25-attention/check_examples.py
python -X utf8 labs/25-attention/attention.py --out labs/25-attention/runs/recheck
python -X utf8 research/reading/attention-check-snippets.py
node research/reading/attention-validate.mjs
```

后两条当前针对草稿路径；移动后须由根代理调整或仅保留为交付时证据。不要运行旧的language-generation草稿验证器，它们已由根代理移入docs。

冻结清单：`research/reading/attention-freeze.json`。关键SHA：

- 601：`4209f54b987db4422fd280810c48fe39471eaa1fd3aab186887885d51d4f29ba`
- 602：`6566ced54119c917e775e400a92c7769943d48770a15eea8013c33d7ebb6cce7`
- attention.py：`edc734056ce47d9c00cb1979c614afbd399ed9b4a9c6ab1346d81a01a8bb28d6`
- checks：`b7b7c991555268f21cb0e188568e7dc0a47dc255c3c39be3a3355ba868f8b15c`

原Datawhale余项保持后续队列；本次只交付此有界单元，不标记整书或总体goal完成。
