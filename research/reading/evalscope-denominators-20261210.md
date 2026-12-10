# 一份作业中三个零分，各用多少道题作分母

Datawhale 的 `diy-llm` 第六次评测作业附有脚本、保存的题目索引、两组输出和一张看板截图。本次按固定版本 `3afe8d3883167c1417d796f50c24e1f039f34a01` 核对。脚本的实际采样调用是 `sample(count=10)`；上方注释仍写着 100。仓库中的索引有十行。这里从保存的数据推回复核范围，没有再次采样或运行 GPT-2。[固定作业目录](https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment6-evaluation) · [演示脚本](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment6-evaluation/evalscope_demo.py)

| 保存件 | 预测文件有几行 | 有同系列逐题评分的行 | 对应报告 |
| --- | ---: | ---: | --- |
| 0119 目录，`index_testset` | 25 | 10，index 0–9 | Average，0/10；ARC-Challenge、ARC-Easy 各有一条 |
| 0120 目录，`index_testset` | 6 | 3，index 0–2 | Average，0/3；报告三条归在 ceval/logic |
| 0119 目录，`data_collection_default` | 10 | 10，全部可回连固定索引 | acc，0/10；两条 ARC 均为 Easy |

前两行按 answer_id 连接同一目录和同系列的评分文件，又逐条核对输入及模型输出。没有评分的 15 行与 3 行不能直接算进相应分母。评分文件的命名、内部 subset_name 和实际问答身份各自提供一条证据。例如 0120 的三条评分都收在 ceval_logic 文件里，对回原预测的 subset_name 却是两个 main、一个 AIME2025-II。0119 的两条 ARC 评分中，review.gold 都是空字符串。本次保留这些差异。现有保存件不足以判定当时每个文件由哪次执行写入，也不足以把所有评分解释成对同一份当前题表做了正确判题。[逐文件记录及回连结果](evalscope-denominators-20261210.json)

第三行能做更强的检查：每条评分的输入去掉固定用户角色标记后，与题表中的完整提示逐字一致；目标也一致，评分中的预测文本逐字等于预测文件的模型回答。`collection_info.index` 才是对回题表的键。十条中九条的执行编号与集合编号不同，例如集合 0 在执行记录里标为 8，集合 7 标为 0。按数组行号拼接，文件都有十行也会拼错。[固定题表](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment6-evaluation/data/index_testset.jsonl)

题表里逻辑六条、数学四条，逐行权重按两大类汇总却各为 0.5。若构造一个只答对其中一条 ceval/logic 的对照例子，按题数平均得 1/10，按所列权重求和得 1/16；这两个数对应不同问题。保存的答题评分全是零，单看报告的总分无法辨别聚合规则。截图左侧所选报告为 `20260119_232050@@gpt2::index_testset`，右侧外环同时有 ARC-Challenge 和 ARC-Easy，应与上表第一行相读。[作业看板原图](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment6-evaluation/images/evalscope_panel.png)

本次还查看了五份配置中的模型、采样温度、批量、本地索引和缓存字段。一个目录可以保留不止一份配置，缓存路径只能说明相应版本记了这个设置。22 个配套文件各有实际检查内容和 Git 对象标识。只保存原创核查代码、统计和出处；原题、模型生成全文、原图与 YAML 均留在忽略目录。本次不增加 Notebook 或教程正文通读数。[检查程序](evalscope-denominators-20261210.py) · [逐文件覆盖范围](evalscope-denominators-20261210.jsonl)
