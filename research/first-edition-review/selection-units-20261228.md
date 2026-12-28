# 排名互换时，是换了一道题，还是换了每一道题的权重

在私有作者 `bf58a9657` 上复读 Codestral Embed、Devstral、Shieldstral 三篇带读，另读展签实验及四页共 12 题。对照固定材料、下载件和下方原始位置，未将局部复查记为重新通读外部材料。[程序](selection-units-20261228.py)检查 11 个来源文件和三个 ZIP，[结果](selection-units-20261228.json)记录课文旧版、程序、材料、输出及按仓库计算的精确分数。复跑需原作者提交、固定快照、PyArrow、PyMuPDF 和 Beautiful Soup。ZIP 从 Git 对象取得，先核整包摘要、CRC、运行代码和输入，临时解压目录已撤去。没有下载权重、调用模型或重新提交上游评测。

## 六个类别与两份相关文件

从 [Codestral 发布表](https://mistral.ai/news/codestral-embed/)重算六类基准个数，排序后为 1、1、1、2、3、4。先各类内部等权再平均时，单个基准的一分可以贡献 1/6、1/12、1/18 或 1/24 分。另核[固定 Notebook](https://github.com/mistralai/cookbook/blob/b37f7ebfd08bcc326ad86622585c39648490e9b9/mistral/embeddings/code_embedding.ipynb)从零数的第 14 格检索段、第 18 格循环和保存输出。片段前 100 的截断发生在文件归并前。按 float 默认值取最大时，首次负分会与零比较。第一道实际计分的题后有退出语句。该次输出只见一个题号的 Recall@5。没有加载序列化索引或执行 Notebook。

[Lab173](../../docs/zh-cn/labs/code-file-retrieval.md)核 36 组设置。8 维二值的 count 查询只需一份文件，排第二时 Recall@2 为 1，NDCG@2 约 0.631。换成有两份相关文件的 billing-and-display，同样截断下 8 维只找回第一份，16 维找全。另给[带读](../../docs/zh-cn/papers/codestral-embed.md#equal-gain)加了可手算的换位例子，纠正“顺序改变一定会改分”的误读。此处收益按二值计算。

## 同一批题，分别给每道题和每个仓库一票

[报告表 1–3](https://arxiv.org/pdf/2509.25193v1#page=4)中 30 步和 100 步的分数、温度 0.4 下四种次数以及三轮迭代分开核查。实际轮次数合计 812，累计净增先 14 后 5。核[推理脚本第 878–952 行](https://github.com/OpenHands/OpenHands/blob/dc8fc45e94e32498b026a6b6ea91aa0dcb2aa689/evaluation/benchmarks/swe_bench/run_infer.py#L878-L952)和[结束判断](https://github.com/OpenHands/OpenHands/blob/dc8fc45e94e32498b026a6b6ea91aa0dcb2aa689/openhands/critic/finish_critic.py)，末动作、空白补丁过滤、倒序选择是三个不同位置。用 [Lab165](../../docs/zh-cn/labs/repair-submissions.md) 六道原创题运行、验证并独立再跑，全部 18 个备选中按交付规则消耗 13 个。首次通过、交付通过、消耗过的候选有通过、三份中有通过依次为 2、3、4、5 题。程序的核验入口先打印重跑摘要，再打印验证信息，按两条 JSON 分别解析核对。

新[抽题对照](../../docs/zh-cn/papers/devstral-agents.md#sampling-unit)采用另外两次提交。[大版](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20251209_mini-v1.17.2_devstral-2512)与[小版](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20251209_mini-v1.17.2_devstral-small-2512)元数据各写一次尝试。只读[题集](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a)的仓库名和题号，与两份逐题布尔值一一对应。用 SQLite 按仓库聚合成[十二行四格计数](../../docs/.vitepress/theme/data/repair-weights.json)。Python 按原始题号、每题权重为仓库题数的倒数再除以仓库数，核了全部保留和逐一去掉的 13 种选择。[站点测试](../../tests/evaluation-units.test.mjs)从四格展开进行另一种核对。

| 纳入的仓库 | 每题等权，大版和小版 | 每仓库等权，大版和小版 |
| --- | --- | --- |
| 全部 | 53.800%、56.400% | 54.595%、52.611% |
| 去掉 seaborn | 53.815%、56.627% | 55.012%、57.394% |
| 去掉 Flask | 53.707%、56.313% | 50.467%、48.303% |

逐一去掉任一仓库时每题等权都由小版领先，仓库等权只在去掉 seaborn 时才由小版领先。该操作检验对这批题权重的敏感度，不构造新的公开基准。

## 两个相等的 F1 为何仍需保存原计数

核 [Shieldstral 第 3、4 节](https://arxiv.org/html/2607.25857v2#S4)的材料与问题配法，删除原解释中的“两分”，原文的对照例子没有规定按整对给两分。重新读表 5、7 的验证行。按 HTML 表 9 分层取名，表 12 只取十一列的类别行，排除脚注。90 个名字中 89 行有条目，Physical Property 只给横杠，Drug Operations 未单列，共有 88 个可用数值。只核名册、数值有无和选定验证行，图形与各项历史范围见[原阅读记录](../reading/moderation-shieldstral-20261114.md)。

[Lab174](../../docs/zh-cn/labs/gallery-labels.md#pool-counts)16 种设置共 96 个逐卡判断。保持制作年份和等号判是，阈值从 0.25 提到 0.5 时，只有 D 从误报变为正确排除。A、C、F 柜始终 6/6，B、D、E 柜由 0/2 变 0/1。两柜 F1 的简单均值都是 0.5，合并结果分别为 6/8 和 6/7。阈值 0.95 时，第二柜的 0/0 与全馆的 0/3 分开显示。分柜只用于说明如何读计数，六张卡和手写原始分均未变。
