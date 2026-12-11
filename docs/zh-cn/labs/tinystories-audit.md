---
id: lab-tinystories-audit
title: 用CPU把TinyStories的模型身份与测量口径算清楚
description: 复算14项发布配置，用重复词、归一化端点、概率树与缺失评分反例，解释数字究竟在比较什么。
kind: lab
part: 开放模型与研究实验
hardware: "CPU，参数核算、概率树与评分反例"
order: 139
prerequisites:
  - id: lab-count-model-parameters
    title: 不下载模型，也能把参数数清楚
    link: /zh-cn/labs/count-model-parameters
related:
  - model-tinystories
  - paper-tinystories
  - course-small-language-model-project
  - lab-small-language-model-project
goals:
  - 从固定配置复算唯一参数，区分名称、容量、文件与峰值
  - 用具体反例说明归一化、重复计数、贪心与分组缺失
  - 保留完整输入身份和未定义结果，解释实际运行边界
  - 按固定协议设计CPU、单卡和四卡宽深比较
code: labs/125-tinystories-audit/README.md
sources:
  - title: TinyStories原报告
    url: https://arxiv.org/abs/2305.07759v2
    version: v2，2023-05-24；实验问题来源，本实验不复现原分数
  - title: TinyStories-1M固定配置
    url: https://huggingface.co/roneneldan/TinyStories-1M/blob/77f1b168e219585646439073245fe87e56b3023e/config.json
    version: 14项事实表中的一个固定来源；没有包含权重
  - title: 固定GPT-Neo结构实现
    url: https://github.com/huggingface/transformers/blob/04ab5605fbb4ef207b10bf2772d88c53fc242e83/src/transformers/models/gpt_neo/modeling_gpt_neo.py
    version: 构造与初始化指定范围，另核默认权重绑定；非整个文件通读
---

<script setup>
import RecordWeights from '../../.vitepress/theme/components/RecordWeights.vue'
</script>

# 用CPU把TinyStories的模型身份与测量口径算清楚

看到“1M”，先别把100万写进资源表。看到两个不同模型名，也先别把它们当成两次独立训练。这个实验让你从可复算的配置开始，再检查几种容易把结论带偏的数值口径。

模型数据来自固定发布配置和作者文件元数据；评分、概率树与重复词片段是本书原创教学输入。默认程序只做标准库算术，不生成模型文本，也不调用评分服务。

## 1 下载一份能独立运行的练习

下载[Lab125完整练习包](/labs/125-tinystories-audit/tinystories-audit-v2.zip)，解压后保留根目录结构，先读`START.txt`。也可以单独查看[14项事实表](/labs/125-tinystories-audit/facts-v1.json)、[原创教学输入](/labs/125-tinystories-audit/examples-v1.json)、[一次CPU算术结果](/labs/125-tinystories-audit/cpu-report-v1.json)、[完整研究协议](/labs/125-tinystories-audit/research-design-v1.txt)和[下载校验值](/labs/125-tinystories-audit/SHA256SUMS.txt)。

包中有程序、输入、已保存的算术结果、12个待用原创提示、三篇配套页面的Markdown、来源记录及根许可。没有论文PDF、原故事语料、上游源码、分词器、模型权重或依赖。Markdown中的站内导航是完整网站路径；本包支持实验和伴随文档阅读，不是一份离线整站。

## 2 让一次运行留下可核对的输入

已有Python 3.10或更新版本即可。从解压根目录运行：

```sh
python -B -X utf8 labs/125-tinystories-audit/audit.py --out labs/runs/my-tinystories-check
```

`--out`必须是新的目录。输出`report.json`记录程序与两个输入的SHA-256，便于判断两次结果是否来自同一套字节。默认应有14项模型配置、12种声明权重摘要；模型前向、训练更新和裁判调用均为0。

再对同一个输出目录运行一次，程序应拒绝覆盖。换新目录重跑，才是一份新的计算记录。摘要说明字节身份，不替你证明作者原始训练怎样执行，也不等于再分发许可。

## 3 不借模型名字，自己把参数加一遍

打开结果中`models`的TinyStories-1M项。词嵌入3216448、位置嵌入131072、8个block398336、最终归一化128，相加为3745984。Q/K/V没有bias，输出与前馈有bias，默认绑定的输出矩阵只计一次。

到[模型专题的参数互动](/zh-cn/models/tinystories)把词表/位置改成教学假设10000/512，其余沿用d64/N8，得到1071232。减少的是嵌入容量，不是程序偷偷少加了几层。这个条件是本书构造的说明例，不能反推它就是论文原运行。

再看单层和双层模型的声明摘要分组。包内程序只读取配置表。完成手算后，去[专题的文件账单](../models/tinystories#mask-storage)检查两份 1M 存档和两对重名文件。那里另行读取了实际字节。换个页面名称不会平白增加一次独立训练。

## 4 改一处输入，看数值为什么变

复制`examples-v1.json`为自己的一份，运行时用`--examples`指定副本、用新的`--out`保存结果。每次只改一处，先预测，再对照结果。

1. 把`overlap.reference`从`red boat`改为`red boat red boat`。默认候选的三个二元组都有足够的参照次数，存在式与裁剪式均为3/3。若参照仍只有一次`red boat`，两者分别是2/3与1/3。
2. 把`normalization.new_maximum`改为8。原分7、最小3不变，新旧端点相同，都得到4/5。若把最大值改为3，分母为0，结果为`null`，不该把它显示成0分。
3. 把概率树中B后x/y从0.9/0.1改为0.5/0.5，保持每行概率和为1。此时A→x的0.3仍是贪心结果，也成为完整路径最大值；原反例B→x的0.36不再存在。不是所有概率树都使贪心失败，但一个成立的反例足以否定“总能整段最优”。

原文没有公开到足以逐项核定本批采用的重叠实现，因此这里明确列出自己的定义；不把一个同名指标当成相同算法。网页[归一化与重复计数互动](/zh-cn/papers/tinystories)可以先帮你形成预期，Python保存完整结果。

## 5 缺少一次评分，平均值会怎样偏移

先看每个提示的两份答案各得了几分，再决定把每次评分还是每个提示算作一份。

程序同时记录应有6条、取得5条、缺失1条。它不会把缺失补成0，也不会伪造第六次评分。按提示平均只是重新赋权，不自动消除“困难输出更容易评分失败”的偏差。

可以把某个提示两次都设为`null`，观察哪些条件均值变得未定义、哪一种平均只覆盖剩下的提示。报告时保留这些分母，说明目标是同一提示的新采样还是新提示上的表现。这里没有模型输出或统计区间实验。

### 两个平均数相等就没漏掉提示吗 {#hide-a-prompt}

假设一次评测给三个提示各生成两份答案。第一组都得 9 分，第二组都得 3 分，第三组都得 6 分。这里的六个分数是本书设计的例子。先点“少一次 3 分”，再点“少一整组”。留意第二组在什么时候彻底退出计算。

<RecordWeights mode="missing" />

想用下载包复算，在 `labs/125-tinystories-audit` 里把 `examples-v1.json` 复制为 `missing-pair.json`。只改副本 `missingness_example` 中第二个提示的 `scores`，把 `[3, null]` 改成 `[null, null]`。`null` 表示没拿到分数。保留上面那组完整评分作对照。下载包里随附的旧版章节没有这段网页交互，这一步只需要它的输入和程序。

~~~powershell
python -B -X utf8 labs/125-tinystories-audit/audit.py --examples labs/125-tinystories-audit/missing-pair.json --out labs/runs/missing-pair
~~~

读取 `labs/runs/missing-pair/report.json` 里的 `missing_scores`。先看 `prompts` 各行的 `observed` 和 `observed_mean`，再读下面的两个平均数。重复试验时换一个新的输出目录。

<details class="check-question"><summary>只少一次三分，哪个分母先变了？</summary>

可见评分从六次降到五次，分数和从 36 降到 33。按输出平均是 $33/5=6.6$。三个提示仍然各有评分，先算每组均值仍是 9、3、6，再按提示平均为 6。少掉的那次三分没有被填成零。若填零，按输出平均会是 $33/6=5.5$，那是在回答另一个问题。

</details>

<details class="check-question"><summary>两个平均数都是 7.5，为什么还要查缺失？</summary>

第二组的两个分数都不见了。原计划六份输出，取得四份，第二组的 `observed_mean` 为 `null`。按输出平均得到 $30/4$，按仍有分数的提示平均得到 $15/2$。两项相同，整个低分组却消失了。真实评测里看不到被遮住的值，不能由剩下两组推断第三组得几分。

</details>

<details class="check-question"><summary>三个提示都在，两种平均数就一定相同吗？</summary>

只少一次三分已经给出了反例。设第 $i$ 组还有 $n_i$ 次评分，组内均值是 $m_i$。按输出平均时每组的分量是 $n_i$，按提示平均时每组的分量是 1。两次求和都只取还有分数的组，记这样的组数为 $K$。

$$
\bar m_{\mathrm{output}}=\frac{\sum_i n_i m_i}{\sum_i n_i},\qquad
\bar m_{\mathrm{prompt}}=\frac{\sum_i m_i}{K}.
$$

如果每组都只留一个分数，两种平均又会相同。把六格全部遮住，两项都没有分母。对照[拆开一次练习](./practice-audit#split-one-record)，想想这次改变了记录的分组，还是改变了能看到的记录。

</details>

## 6 把下一步写成一份完整研究协议

包内`RESEARCH-DESIGN-V1.md`另立宽深比较：两配置d64/N8与d128/N2，共享字节词表、固定材料和目标预算。两者矩阵主项相等，但总参数447808与494720不同；这不是纯深度效应，也不是原论文复现。

协议规定每配置三个初始化seed、1024次更新、每次32768目标。单卡每微批2条×累积32×长度512；四卡每rank每微批2条×累积8×长度512，全球目标相同。普通DDP每卡仍保留完整模型和优化器状态，不能将单卡参数显存简单除以4。

先在CPU检查数据分母与保存恢复，再按相同长度做单卡短预检；多卡使用Linux/CUDA/NCCL，核rank、分发、梯度缩放和共同保存。损失、NaN、尾段、OOM、计时窗和失败身份均有规定。现有CPU算术脚本没有实现这一训练执行器，协议也没有训练结果。

12个原创待用提示每次保留完整输出、生成ID、采样与停止原因。六个计划训练各12题、每题一份贪心与三份采样，共288条是未来设计数；提示文件的`outputs`仍为`null`。不能把这个计划数写进实测分母。

## 7 把本实验接回真正的问题

[Lab121](/zh-cn/labs/small-lm-project)已有材料准备、真实小规模CPU训练和保存恢复链路。它的去重对照因为两条训练流相同而停止，这条历史决定继续保留。TinyStories的新宽深比较需要新协议和执行结果；不通过换标题来改变旧实验结论。

本实验结束时，你应能交出参数各项、不同重叠定义、原分与端点、概率树完整路径和评分缺失分母，并逐项说明它们没有测到什么。接下来读[模型专题](/zh-cn/models/tinystories)辨认发布物，读[原文带读](/zh-cn/papers/tinystories)追查研究证据，再决定哪些模型行为值得实际测量。
