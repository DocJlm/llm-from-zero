# 验证集有 26081 处标注，为何评分时只剩 22393 处

2026-12-12。复核 Datawhale [base-llm 第八章](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter8/01_named_entity_recognition.md#L114)与第十四章引用的同类处理代码。原教程已经指出单层序列标注处理不了嵌套。这里追踪这个限制在固定版本的两个数据文件上实际影响多少条结果。[图页复核](base-image-evidence-20261212.md)记录调试器与接口返回截图，以下全部统计见[原始结果](base-ner-spans-20261212.json)。

## 先追一条原创标注

“去蓝桥书店吧”里，“蓝桥”标成地名，“蓝桥书店”标成店名。把“去”当第 0 个字。按[训练文件的闭区间](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter8/02_data_processing.md#L71)，两处是 [1,2] 和 [1,4]。代码转换后，计分用的右端点不包括在内，分别变成 [1,3) 和 [1,5)。

一个字只放一个标签。B 代表开始，M 代表中间，E 代表结束，S 表示单个字，O 表示不在任何片段内。依次把两份标注写进同一行，后写的会盖掉前面的。

| 写入顺序 | 蓝 | 桥 | 书 | 店 | 严格读回 |
| --- | --- | --- | --- | --- | --- |
| 地名，再店名 | B 店 | M 店 | M 店 | E 店 | 蓝桥书店 |
| 店名，再地名 | B 地 | E 地 | M 店 | E 店 | 蓝桥 |

第二行的“书、店”没有对应的店名开头，不能自己拼成另一家店。两种顺序都能原样复制这行标签，两种顺序也都只找回一处原标注。以两处原标注为参考，精确率 1、召回率 1/2、F1 为 2/3。若以已经读回的一处作为参考，三项都变成 1。

## 数据进出各数一次

[脚本](base-ner-spans-20261212.py)用同一提交 `b46efecd456cde9b3b0a572d289996dd106a1425` 的[数据加载器](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C8/src/data/dataset.py#L18)、[计分器](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C8/src/metrics/entity_metrics.py#L2)和[接口使用的解码逻辑](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C14/ner_deployment/predict.py#L57)。训练和验证文件全部逐行计算，未抽样。每一处标注都先核起止范围和原文切片。匹配按样本、类型、起点和右开终点，跨样本不合并。同一句内按这四个量去重后，标注总数没有改变。

| 核对项 | 训练文件 | 验证文件 |
| --- | ---: | ---: |
| 记录数 | 15000 | 5000 |
| 原始标注 | 82649 | 26081 |
| 有重叠的记录 | 5659 | 1722 |
| 单层最多可保留 | 71205 | 22620 |
| 按原顺序写入后读回 | 70166 | 22393 |
| 倒序写入后读回 | 67488 | 21555 |
| 原顺序读回少于单层上限的记录 | 910 | 199 |
| 原顺序和倒序各自读出的额外片段 | 0 | 0 |

在两个文件内，颠倒的是同一条记录中标注的写入顺序，正文字符次序与样本次序不变。所有没有重叠的记录，两个方向都完整还原。其余记录里，交换顺序后读回的集合都有改变。原顺序还分别对过第十四章的解码方法。两种顺序都用独立的完整标签串匹配检查过，读回数量按片段计，不能把一行中丢掉的几个片段算成几次独立试验。

**单层上限如何复算？** 从还可以选的片段里取结束最早的一条，删掉和它重叠的候选，重复直到没有可选的片段。任一最优方案中最早结束的那条，都能换成刚选的这条而不挤掉后面的片段。再独立用前缀动态规划复核。设前 j 个字符最多能容纳 D(j) 条。最后一个字符可以闲着，于是有 D(j−1)。也可让某条 [i,j) 占据末尾，于是有 D(i)+1。取所有候选的最大值。空前缀取 0。两种算法在 20000 条记录上逐条相同。目标只按完整保留的原标注个数计，没给类型、片段长度或重要程度额外权重。

验证文件的差额可拆成两笔。26081 减 22620 得到 3461，这是在此单层、不允许重叠的约束下至少要放弃的数目。22620 再减 22393 得到 227，这是原写入规则距离按数量取最大值还有多远。不能由总数反推必须舍弃哪几条。允许多层或直接预测片段时，约束已经改变。

**评分器的对照。** [训练入口](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C8/05_train.py#L79)用按位置取最大值的预测和 [Trainer 汇集的标签与掩码](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C8/src/trainer/trainer.py#L140)计分。此次没有训练或加载模型。用原数据加载函数将验证文件按每批 32 条打包，157 批共 270417 个有效字符。将同一批标签同时送入指标函数的预测端与参考端，实体精确率、召回率和 F1 都等于 1。此项只检查转换后的参考与其自身是否相同。22393/26081 约为 85.86%，描述的是原标注保留比例，不能当作模型的召回率。

## 哪些编号与坐标还能沿用

[类型构建](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C8/01_build_category.py)在单独训练文件和合并两个文件的条件下都给出同样的 37 个标签。[字符表构建](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C8/02_build_vocabulary.py)则不同。训练文件有 2837 种原字符，规范化后 2831 种，加两个特殊编号是 2833。按配套脚本把验证材料也用于建表，得到 2970 个编号。两种表共有的 2833 项中，2748 项改变了编号。只由训练材料建表时，验证里的 181 个位置要用未知符号，合并建表则为零。若研究问题要求验证材料完全保留到评测时才见到，应单独用训练文件建表，并重新生成所有依赖这张表的编号。这个对照不能估算成绩会变多少。

[接口入口](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C14/ner_deployment/main.py#L33)先去掉首尾空白；[字符处理](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C8/src/tokenizer/char_tokenizer.py)再做一对一替换。两份文件的逐字符处理都保持长度。原顺序下仍有 601、266 处被读回的实体，解码文字与原位置的字符不完全相同。例如原始请求 `"  去Ａ区！  "` 去掉外侧空白后，“Ａ区”在 [1,3)，回到最初请求应取 [3,5)。输出可能显示成“A区”。实验用合成标签直接调用解码函数，保留了两种坐标，没有发送网络请求。

## 来源和重放

- [上游 README](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/README.md)列明 CC BY-NC-SA 4.0。这里保留署名、路径和摘要，不分发两个数据集或权重，也没有据仓库根许可推断数据的单独分发权。[清单](../manifests/datawhalechina--base-llm.json)固定 Git 对象。第十四章两表与第八章对应条目有相同 Git 对象，按对象复用。新建表统一 LF 后与原表字节相同。
- `.references/datawhalechina/base-llm` 是同版代码和文档根，缺少的四个 `code/C8/data` 文件及 `code/C14/ner_deployment/checkpoints/config.json` 在 `.references/base-llm-figures-20261212` 按原路径保存。核对原件后，从仓库根目录用 `python -B -X utf8 research/reading/base-ner-spans-20261212.py` 复算。脚本只从已核文件提取列明的定义，不调用上游训练、服务器启动或权重加载入口。
- 本轮回读第八章嵌套限制、字符表和评分段落，第十四章请求、结果、解码相关代码。阅读与执行范围按上述条目记录。所有行做了程序检查，没有逐字人工阅读数据集，新增教程通读数为零。
