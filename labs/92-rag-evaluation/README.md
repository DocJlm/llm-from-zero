# Lab92：错误停在检索、资料包，还是回答

配套课程：[《这次错误发生在检索，还是发生在回答》](../../docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md)；[运行入口](evaluate.py)。

先用保存的榜单定位支持材料在哪一步消失，再用绑定到具体响应的作者判读区分事实支持、引文支持和任务处理。本实验默认只运行Python标准库，不加载模型或分词器，不访问网络，也不调用自动裁判。

## 运行

在仓库根目录，用Python 3.10或更新版本运行：

```powershell
python -X utf8 -B -m unittest discover -s labs/92-rag-evaluation -p test_evaluate.py -v
python -X utf8 -B labs/92-rag-evaluation/evaluate.py --output results/my-run
```

输出目录必须位于本Lab内且尚不存在。已保存的`results/reference-v1`不会被覆盖。参考运行实际使用Python 3.13；其他支持版本的说明来自代码所用标准库接口要求，并非多版本实测。

评分器先校验`research/application-rag-eval-lab-freeze.json`内13份输入及68份来源的原字节SHA，再读取具体阶段、判读和设计。固定来源缺失或被改变时停止；不能拿旧标签静默评价新资料。迁移时保留Lab90、Lab91的已保存结果和本Lab输入。默认运行无需`.references`中的上游模型文件。

## 怎样读结果

`report.json`保存每题、每阶段和每个k的分子、分母、分数、空值原因，以及DCG的每名贡献和理想榜。输入副本在`inputs`，评分器源码副本在`code`；报告另列它们的原字节身份。核心字段：

| 字段 | 回答的问题 |
|---|---|
| case_results[].ordered_stages | lexical、dense、fusion、reranked、final各自真正的有序前缀 |
| case_results[].set_stages | rerank_pool与packet_registry的集合支持覆盖；不伪装成排序指标 |
| aggregation | C01–C04中有完整正例且检索完成的C01–C03；逐项列入选与排除理由 |
| responses | 原机械状态、人工语义是否适用、逐claim/限制说明、任务判读 |
| math_cases / math_policy_variants | 十个作者算例，以及未知按0和原件组折叠的单独政策 |
| controls | 24臂精确消息设计的身份检查，无token数量、无生成结果 |
| invalid_inputs | 24个具体变更的预期/实际拒绝码；修改的只是深拷贝 |

原始`needs_support_review`不会被覆写为Lab91已经交付。`semantic_acceptance`是本Lab按已冻结作者判读得到的结果。词句是否支持结论由`manual-reviews.json`明确给出，程序只核对身份并算分；它没有“理解文本后自动裁决”的能力。

## 本次保存运行的几个读数

| 案例 | 最终前三项 | 允许范围相关项 | 最终Recall@3 | 池内支持覆盖 |
|---|---|---|---|---|
| C01：学习者问甲组次数 | T05、T06、T03 | T01、T05 | 1/2 | 2/2 |
| C02：学习者问甲组实际系数 | T07、T01、T02 | T01 | 1 | 1/1 |
| C03：学习者问丙组次数 | T04、T03、T01 | T04 | 1 | 1/1 |
| C04：学习者问番茄切片 | T05、T09、T06 | 空集合 | null | null |
| C05：教师问甲组次数 | T05、T06、T03 | T01、T05、T10 | 1/3 | 2/3 |

C01资料池已经有T01和T05，最后只保留T05。因此可以具体检查重排和截断；不能把这次缺失笼统说成“向量模型完全没找到”。但T05本身已能回答8次，记录级Recall只有1/2不代表回答必错。C05多了教师可见同文记录T10，分母也变了；不要把它当学习者榜单突然变差。

C01–C03最终榜在k=3时，宏Recall为5/6，微Recall为3/4，MRR为5/6；这是这三道已知作者题的保存检索结果，不是独立测试集成绩。恰好与两个手算例相同的宏/微Recall不能说明两批实验等价，MRR已经不同。

20份作者响应中，10份停在协议/运行状态；另外10份已有逐项作者判读，7份通过、3份未通过。F03值0.1有整包依据但所附定义引文无依据；F19只支持复合claim的一部分；F06无claims，其支持比例为空，但缺资料说明正确。不要把7/10写成模型准确率，或把另外10份记成“模型事实错误”。

## 改动实验时保留什么

先建立新的明确资料范围、题目、标签与运行身份，再评分。改题、换权限、更新原文、改claim文字或重新打包都可能使旧判读失效。未知标签与全0标签分开；排序先按系统输出固定，禁止根据相关性重新排实际榜。重复/宇宙外ID须拒绝，不能悄悄删掉后报更好分数。

`generation-design.json`给出CPU、单GPU和多GPU的后续方案；`control-specs.json`固定baseline、人工选支持原文、删除支持、空context四种输入。24臂均未重新tokenize或生成，完整1536输入预算仍须在真正生成前检查。新响应要重新做机械检查和语义判读，不能套用这里的F01等结论。

输入出处、分母和范围详见`FIXTURES.md`。这批暴露给开发者的例子用于观察失败路径；后续若调检索器、提示或裁判，另收集与审定未参与调试的问题，不把本批重命名成保留测试集。
