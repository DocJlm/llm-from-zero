---
id: paper-llm-blender
title: 带读 LLM-Blender，五份回答怎样选出第一名
description: 沿图 3 的联合输入、图 4 的五人比较和表 3 的名次相关，复算两个不同的榜首，再追踪选优之后的生成。
kind: paper
part: 偏好与后训练
originalTitle: "LLM-Blender: Ensembling Large Language Models with Pairwise Ranking and Generative Fusion"
originalUrl: https://aclanthology.org/2023.acl-long.792/
order: 351
sourceChecked: 2026-11-14
code: labs/187-answer-order
prerequisites:
  - id: course-preferences-reward-models
    title: 两个回答哪个好：偏好数据与奖励模型
    link: /zh-cn/course/10-finetuning/preferences-and-reward-models
related: [model-pairrm, lab-answer-order]
sources:
  - title: LLM-Blender（ACL 2023）
    url: https://aclanthology.org/2023.acl-long.792.pdf
    version: PDF 第 5、6、8 页，图 3、图 4、表 3
---

# 带读 LLM-Blender，五份回答怎样选出第一名

翻到 PDF 第 6 页的图 4，先看候选 4 和候选 5 谁赢了它们之间的直接对决。第 4 行、第 5 列是 0.57，表示把 4 放左边时模型偏左。对调位置，在第 5 行、第 4 列读到 −1.07，模型偏右。两个方向都支持 4。如果拿全表选第一名，怎么还可能选到 5？[原图 4](https://aclanthology.org/2023.acl-long.792.pdf#page=6)

## 图 3 放进编码器的是什么

作者处理的场景是几个语言模型已经对同一道题给出了候选。图 3 最右侧把提示与两个候选顺次送入一个编码器。读三段文本时，各位置都能参考其他段落。编码结束，从三个特殊标记取表示，把提示表示分别与两个候选表示配对。训练时可用多个质量指标提供目标，每个指标对这一对候选给出偏好。论文还在训练配对时随机调整候选次序。[图 3 与第 3.3 节](https://aclanthology.org/2023.acl-long.792.pdf#page=5)

若把两个候选回答换成两份相似通知，怎样确认排在前面的那份真的适用？用[同一问题的两次对照](/zh-cn/labs/notice-reranking#给同一个问题做两次对照)核对领取地点有没有出现在截断后的输入里。回答之间的偏好和文档对问题的相关性可以用相似的比较形式，判定依据却要另外写。

## 图 4 的两条路，沿同一行和同一列走

把格子记为 $M_{ij}$，表示候选 $i$ 放左、$j$ 放右时的左侧优势。看候选 4 的行，去掉自己，剩下 2.58、3.83、3.82、0.57，都是正数。再看第 4 列，其他四个行给 −3.93、−4.14、−4.18、−1.07。每个负数表示右侧的 4 胜出。因此 **MaxWins** 给 4 记八胜。候选 5 遇到 4 的两次都输，只得六胜。[图 4 的矩阵与公式](https://aclanthology.org/2023.acl-long.792.pdf#page=6)

**MaxLogits** 把分差大小也算进去。第 4 行非对角元素的和是 10.80，第 4 列对应元素的和是 −13.32。行和减列和得到 24.12。同样算候选 5，其行和是 11.15，列和是 −13.70，净分 24.85。候选 5 在其他对决里赢得更大，足以弥补与 4 直接比较的两次失分。

| 候选 | 1 | 2 | 3 | 4 | 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 胜场 | 4 | 0 | 2 | 8 | 6 |
| 净分 | −9.56 | −21.47 | −17.94 | 24.12 | 24.85 |

这些数可以用原图显示到小数点后两位的格子复算。按胜场要找赢的次数最多者，按净分则会让大分差更有影响。两种规则都需要让每份回答与其余候选互相比完。五个候选、每对两个方向，一共 $5\times4=20$ 条有向记录。[换用四个回答自己汇总](/zh-cn/labs/answer-order)

原图红线还画了第三种做法。按一个起始次序，让当前胜者与下一个候选比较，每次留下较强的那个。一次遍历五个候选，只需四场两两对决；每场可取两个方向来抵消部分位置影响。图中这条路径最后留下 4。若存在 A 胜 B、B 胜 C、C 又胜 A 的循环，换起始顺序就可能留下不同候选。[第 6 页的单轮比较算法](https://aclanthology.org/2023.acl-long.792.pdf#page=6)

## 表 3 的参照是谁

表 3 比较各方法对整组候选的排序与 **GPT-Rank** 的关系。后者根据 ChatGPT 的成对评判汇总。PairRanker 行的 Pearson、Spearman、Footrule 三个显示值依次是 46.98、44.98 和 27.52。前两列看相关程度，作者用向上箭头；最后一列加总名次偏移的绝对值，名次越接近，距离越小。这里没有 46.98% 的“答案正确率”。如果想知道模型能否判一道算术题，仍需独立参考答案。[表 3 的表头和排名说明](https://aclanthology.org/2023.acl-long.792.pdf#page=8)

排序结束后，作者还取排在前面的三个候选交给 GenFuser，让它重新生成。因而读实验表时要先辨认被评的是挑出的旧回答，还是融合后写出的新回答。配套实验使用后来发布的 PairRM 比较固定回答，可以单独检验成对评分和排名。[生成融合的设置](https://aclanthology.org/2023.acl-long.792.pdf#page=6) · [PairRM 发布模型](/zh-cn/models/pairrm)

<details class="check-question"><summary>第 4 行第 5 列为正，第 5 行第 4 列为负，为什么是同一候选赢？</summary>

每个格子的正负以当前行代表的左侧候选为准。第二个格子为负时，胜者在右侧，仍是候选 4。

</details>

<details class="check-question"><summary>从两种汇总里挑出一个只关心正负号的规则。</summary>

MaxWins 只数正向记录的正分与反向记录的负分。把一场胜利的差距从 0.1 提到 3，胜场不增加。

</details>

<details class="check-question"><summary>用表 3 的相关性来报告 GenFuser 的事实正确率，会混淆什么？</summary>

表 3 对照的是排序与 GPT-Rank 的一致程度。融合后生成的文本和它的事实正确性都需要另外评估。

</details>
