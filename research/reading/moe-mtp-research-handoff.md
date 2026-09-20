# 907/908 研究与设计交接

2026-09-20。两篇指定原文研究完成；设计已由 root 全文审阅并批准。Lab49 及两篇草稿进入下一制作阶段，本交接不把其标作已实现。

## 阅读与身份

|材料|固定版本与 SHA|真实完成范围|
|---|---|---|
|Switch Transformers|arXiv2101.03961v3，PDF `f340f6ace31abf7d0730ef461404279f40d3c890e9cc2daeb7068b3304afdbd6`|`/root/read_foundations` 40页全文含全部附录/参考文献；全部图1–16、表1–11的22页原图实际查看|
|Better & Faster LLMs via Multi-token Prediction|arXiv2404.19737v1，PDF `bf067f57a2f7b03180285efa237635ab4a284dc0761e60fa964554fcdcdef8a1`|协作代理 `/root/read_foundations/review_lab48` 29页全文/全部29页原图，17图14表；父代理完整读台账、笔记并亲核p2/3/25/28图文，不称亲读全29页|
|官方 Switch 实现|tensorflow/mesh `e6798a2610a2c2f4c4cd236d8214422cb1ecc00a`|moe.py 380–423、476–561、1303–1442；ops.py 2767–2788。其余文件内容未读，未运行|
|官方 MTP 发布页|公开HTML快照SHA见manifest；README显示其最后变更 `6580f46982ea783120bfe10796717e5c139144b3`|仅公开README技术段与目录。此值不是已核源码HEAD；gated源码/训练/推测cache实现未读|

DeepSeek/Qwen/MiMo既有资料复用记录见 `moe-mtp-source-reuse.md`，没有新增长论文通读次数。引用目录的阅读也不计被引论文已读。

## 主要文件

- `research/reading/moe-mtp-design.md`：知识依赖、907/908逐节细纲、每章6道答案要点、Lab49精确shape/固定输入/参数/目标/边界/oracle/负例/资源条件。
- `research/reading/moe-mtp-switch-primary.md`、`moe-mtp-switch-reading.jsonl`：Switch全文与必要代码范围。
- `research/reading/moe-mtp-mtp-v1-pages.md`、`moe-mtp-mtp-v1-synthesis.md`、`moe-mtp-mtp-v1-reading.jsonl`：MTP协作阅读的逐页、专题和机器格式记录。JSONL只是已完成逐页台账的转换，保留实际阅读者。
- `research/manifests/moe-mtp-switch-v3.json`、`moe-mtp-switch-code.json`、`moe-mtp-mtp-v1.json`：原文/逐页TXT与PNG/代码和公开网页身份。Switch获取manifest的acquired_not_read是原始获取时状态，实际已读状态以逐页ledger为准，不能因未改获取状态反推未读。
- `research/reading/moe-mtp-source-probe.json`：真实标准库Fraction算术结果；`moe-mtp-research-validation.json`：149个不同源/笔记文件哈希及两套ledger字段/范围复核。
- `research/manifests/moe-mtp-research-freeze.json`：本研究包与参考快照完整文件SHA。哈希验证不是阅读证明，阅读观察和读者身份另保留。

## 会影响正文和实验的结论

1. Switch Top1 保留全部专家softmax中的原门权，不能把唯一选中权重改成1后仍说实现等价。容量前hard计数、概率均值和不同group统计必须分清。
2. Switch辅助项不是所有失衡状态的单调刻度：严格Top1的两行分布可给 `E sum(f P)=241/250<1` 而只使用两位专家；这不否认辅助项有用。实际源码使用exclusive cumsum，而纸面伪代码漏参数会少接收token；示例5个接收会错误变3个。
3. 2024并列MTP默认共享trunk与unembedding，head是transformer层；字节模型另用复制输出矩阵。未来head不看真实未来token；DeepSeek逐深度教师输入是另一设计。
4. 2024论文没交代完整padding/跨文档/reduction源码。本书把所有sum/count与每偏移权重明写；Lab49设计的全局有效目标数为 `[7,4,1]`，跨微批量按每偏移相应分母合并。
5. 顺序反传要比较共享输出参数梯度，不只trunk；mask/Jacobian在逐位置连续输入上检查，不能把词表参数共享误判为信息泄漏。
6. 局部logits内存量不等于总峰值显存。论文表S5实际训练开销2%–22%；小模型/选择题/继续训练有负结果。相对互信息恒等式要求同一联合分布的一致边缘/条件，不能单独证明规划能力。

## 实际复验命令

只读验证（不改正式报告，可从任意cwd以绝对脚本路径运行）：

```powershell
.venv/Scripts/python.exe -X utf8 research/moe-mtp-verify-research.py
```

已执行通过：Switch40页/22图页/2部分源码记录，MTP29页/29图页/2部分网页记录，149不同文件SHA与schema；两个Fraction/slot反例由保存值独立重算。`moe-mtp-source-probe.py` 是生成这两项研究算术输出的脚本，不是Lab49实现；它会写自己的研究输出，不应在冻结后无故重生成。

## 尚未完成

本研究交接时未创建Lab49、没有MoE/MTP语言模型训练、GPU资源实测、真实推测验证代码或新正文。root已批准制作后只在新授权路径推进。官方MTP gated实现保持未核；未为本任务申请访问或绕过权限。数据/门权/容量/reduction的明确教学选择与官方论文原条件分开。
