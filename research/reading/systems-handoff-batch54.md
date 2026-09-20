# Systems reading checkpoint 54

新增21记录：zero-to-sglang九篇英文、all-in-rag三篇英文、hello-agents中英前言、SRE剩余两个核心检索工具及五份fixture/runbook。全文译文按duplicate映射已读中文，不增加独立正文。累计1484记录/546独立全文；2854下载SHA全部通过；剩1612（P1=17/P2=1096/P3=499）。本批 systems-batch54-mixed01、sglang01/02/03、fixtures.jsonl。

本书具体价值与疑点：
- zero-to-sglang九篇英文全部正文、公式、代码、练习实际读完，中文主线此前已读。请求旅程把模块与进程边界、取消回收、增量解码、logits与概率分开，教学可借鉴；外部mini-sglang main仍未固定，不计全文源码。
- KV公式异长总量文字有误，应常数×sum(T_b+l_b)；原MB/GB用二进制实际MiB/GiB。首输出来自prefill，最后采样token是否已写KV需要说明，不能把decode步数与输出token数混同。
- 推理估算两请求合计N却用N²注意力，会计入跨请求项；packed独立序列应按sum(T_i²)计（另计causal实际算法）。Roofline给上界不是实际达到峰值；20tokens/param不能当全部模型必须的配比，无设备价/利用率的美元成本不采用。
- Benchmark清楚区分能力/服务负载、tail和goodput、固定token长度及tokenizer可比性。TTFT却写额外first decode且又把TTFT等同prefill，需修订；bench_one_batch不等同单kernel测时。示例吞吐曲线明确constructed，适合学习诚信标注。
- GPU译文中CPU只能串行、线程固定物理core、block独占SM资源、寄存器零延迟、稀疏自动压缩必两倍等说法不可沿用；A100具体规格需一手datasheet。仅静态原文疑点，不扩大到显卡史审计。
- RAG译文仍把本地库等同不泄露、topk等同精确答案、stop字段等同正常正确；英文query已改而保存log仍中文，两框架默认分块/topk条件不同。准备章云配额/UI未核查，不搬进本书。
- SRE源码证实长runbook query未命中就fallback整本；查到手册不证明匹配正确。五fixture全文：root_cause标签虽与input存同文件，但核心agent传的摘要不含该字段，不能草率称答案泄露；手册本身直接给候选答案，评测需明确信息可见性。当前DB fixture多干扰ERROR，与旧NB四条ERROR输出不同。无真实事故/命令运行。

剩余P1是hello-agents英文16章与Extra答案；图片像素/代码等队列尚未完成。继续既定研究，不修改站点，不发布。
