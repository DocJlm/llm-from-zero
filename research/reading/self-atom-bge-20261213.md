# 从 427 条变成 974 条，只差一次改名吗

2026-12-13。按固定版 [self-llm 的 BGE-M3 课](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/BGE-M3-finetune-embedding-with-valid)核对说明页、两个 Notebook 的留存输出与配图，另核 [Atom 两篇应用课](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Atom)的例图和封装代码。此次增量是看图、核输入与复算，不增加历史全文篇数。未执行上游脚本、题库中的程序或模型训练。

## 文件名改对，记录也可能选错

[说明页第 936–974 行](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/BGE-M3-finetune-embedding-with-valid/README.md#L936-L974)配了三种画面。图 141 的数据预览选中完整集，题面列是 text。图 142、144 的下载页列出两个 JSONL 文件。图 143 的本地目录中，清洗版换成了以 .json 结尾的文件。

逐一核了截图里的短版本号 b2103544 对应的 [ModelScope 目录](https://modelscope.cn/datasets/opencompass/mbpp/tree/b2103544c01d5083f4e05ccb325087d06cf3dd6d)及 [Google Research 的固定目录](https://github.com/google-research/google-research/tree/4f8b1d34ffe4f6440b4ed5a14af16b22699e8546/mbpp)。两边的完整集逐行解析后 974 条一致。清洗版在前者是 427 行 JSON 对象，在后者是包含 427 个对象的数组。按各自格式解析后，六个字段、列表内容和记录次序逐条一致。两个文件首条记录也都对上第 1 格的打印结果。这里只检查结构和内容对应，未逐题判定答案正确性。

训练 Notebook 第 3 格用一次 json.load 读本地清洗版。直接把下载的 JSONL 内容交给同样的解析器，第 2 行第 1 列出现额外数据。改名也一样。代码捕获异常后，若原始文件还在，便转去读取完整集。

| 进入打乱步骤的材料 | 题面字段 | 训练 | 验证 | 前两份保存结果能否对上 |
| --- | --- | ---: | ---: | --- |
| 清洗版，按行读成列表或使用原始 JSON 数组 | prompt | 341 | 86 | 与第 3 格打印的划分和第 7 格的验证数相符 |
| 清洗版按单份 JSON 解析失败，退回完整集 | text | 779 | 195 | 与留存数字不同 |

若想复现清洗版练习，可以只传清洗版路径，读取后先核字段和条数，再打乱。以下用 Python 读取固定版本的原始下载名，遇到格式错误立即停在该行。

```python
import json
from pathlib import Path

path = Path("mbpp_sanitized.jsonl")
with path.open(encoding="utf-8") as source:
    items = [json.loads(line) for line in source if line.strip()]
if len(items) != 427 or any(not r["prompt"].strip() or not r["code"].strip() for r in items):
    raise ValueError("请核对清洗版的版本、格式和字段")
```

按第 3 格的种子 42 及 0.8 比例另算两次。清洗版训练部分有两对完全相同的题面，题号分别为 71 与 141、569 与 104。前一对的答案用了不同的排序算法，后一对对字符串按首字符和按完整内容排序，这两个规则在首字符相同时可能不同。**题面相同值得复查，不能因此自动合并答案。** 若两道题恰好同批而只把对角线当正确项，另一份答案会被当成负例。本次未还原训练批次的实际同批关系。完整集分支里，602 与 217 同题面且分处两边。

[原始评测约定](https://github.com/google-research/google-research/blob/4f8b1d34ffe4f6440b4ed5a14af16b22699e8546/mbpp/README.md#evaluation-details)给清洗版沿用原题号划分。上述 341 条里有 206 条的编号在原代码生成测试段 11–510 内。这是新建的检索练习划分。它不等于原论文测试协议，也不能把用过这些训练题的模型当作没见过原测试集的模型来比较。没有训练文件原件与完整执行环境，不能声称作者一定用了这次复算的顺序。

## 一行图里有三个分母

原[训练单元逐格记录](systems-batch34-self01.jsonl)与[说明页记录](systems-batch64-self-companions.jsonl)已有静态疑点。此次把它们和保存数字核在一起。

1. **比较对象有多少？** 第 5 格取查询与文档向量的两两内积，除一次温度，正确列用行号指定。整批 80 条时每行另有 79 个候选。分两批累积梯度不会把两个矩阵拼成一个 160 列矩阵。只有一个候选时归一化后概率为 1，单独这项交叉熵和它对分数的梯度都为零。
2. **何时尝试更新？** 假设 341 条均参与、每轮末批保留，五批为 80、80、80、80、21。循环只在批号 2 和 4 调用更新并清梯度。第 5 批留下，下一轮头两批一起进入第一次更新，三份批均值仍各除以 2。十轮中共有 11 组 160 条和 9 组 181 条，第十轮末尾另剩 21 条。计划给调度器的是 25 次，照控制流会调用 20 次。混合精度如跳过更新，参数实际改变次数还会不同。图中横轴的 50 个点对应 50 个微批。
3. **损失平均了几次？** 从第 11 格最后五个损失逐项复算。五项算术平均为 0.026944，与打印的最后一轮平均相符。若按上述样本数加权则为 0.031458。后者没有改变各行原有的候选集合，不能拿来冒充一次 341 列的训练损失。

图 149 的四个分数若按图 148 正例在前的顺序排列，是 0.9、0.8、0.5、0.2。把温度从 1 降至 0.25 再降至 0.1，第二项的概率从 0.2946 升至 0.3468 再降至 0.2652。只看原图两端会漏掉中间的变化。

## 验证最优、最后一轮和说明页截图

- 训练文件第 7 格保留十轮验证值。第 3 轮的 MRR 最高，为 0.9160。第 9 格取的是最后一轮模型，起名 baseline。第 10 轮与单独评估打印的 MRR 同为 0.8886，图签四舍五入为 0.889。目录图 136 是 0.893，左边训练曲线也不同。不能用其中一张图补齐另一张的运行细节。第 5 格还在本轮验证前写历史文件，不能从那次写入推断本轮验证已经保存。
- 86 项按行号认定唯一目标，打印的首位命中比例 0.8372 和 0.7791 分别只与 72、67 个命中相容。第 9 格用原模型减微调模型，负号表示原模型在这张表上较低。两项 MRR 只显示四位小数，从显示值相减与程序用原值相减的最后一位可能不同。
- [第二个 Notebook 的逐格记录](systems-batch34-self02.jsonl)与目录图 137 都指向 T2Retrieval。第 25 格只打印原模型的完整指标字典。第 26、27 格执行计数为 41、16。两图各自从图例下方沿连续色柱向上量到柱顶，比较全部 20 对，微调后橙柱均较短。记录像素高度和原模型已有的文本值，未从图反推微调后精确值。不能由这一个任务推断所有通用能力都下降。

## 把截图放回调用代码

Atom 图 133 和 134 的输出带有用户问题与角色标记。[封装](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Atom/03-Atom-7B-Chat%20接入langchain搭建知识库助手/LLM.py#L37)解码返回序列的整行。图 134 还显示请求四项、索引只有两项。问答链开启了返回来源，[界面](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Atom/03-Atom-7B-Chat%20接入langchain搭建知识库助手/run_gradio.py#L35-L59)只在对话里追加问题与结果字段。看到原材料出现在长文本中，不能据此断定界面把每个断言和出处配好了。

## 范围和复查

[逐图笔记](self-atom-bge-20261213.jsonl)基于[原媒体表](systems-corpus-media-audit.jsonl)行号。self-llm 第 122–149 行实际查看 28 个对象，另从固定树核对 8 个相同对象路径。123、125 与早期表里的 105、118 也重复。另将 llm-universe 的 1418、1553 对回已看过的 1643、1721，并查看 C3 Markdown 第 515 行及 Notebook 第 40 格第 9 行。共补 38 个路径。原 2,106 个待记路径扣除[此前四批](cookbook-figures-20261213.md)与本批，还余 1,902 个。另看三个 Notebook 输出，与目录图同尺寸但编码分别为 PNG、JPEG。遮盖、被截掉的部分不补写，未连接画面中的主机。

[复核入口](self-atom-bge-20261213.py)配合[媒体核对函数](systems_media_evidence.py)，使用 Python 3.13 和 Pillow。上游资料仍在本地固定缓存。[结果清单](../manifests/self-atom-bge-20261213.json)的 mbpp.downloads 给出四份文件各自的固定地址、本地文件名、Git 对象号与摘要。放入 .references/self-llm-bge-check-20261213 后，在有原版本缓存的项目根运行 `python -B -X utf8 research/reading/self-atom-bge-20261213.py`。其中有固定版本、单元与输出序号、图文引用、数值和实际检查范围。self-llm 清单报 Apache-2.0，另两份课程树许可字段为空。数据平台许可栏不推及第三方图片。未转载原题库、截图、模型、账号资料或上游代码。
