---
id: paper-shieldstral
title: 带读 Shieldstral，遇到新问法怎样计分
description: 沿图三、图四的两组对照，读到九十个问法、细分类消融和分语言结果，辨认三种容易混写的 F1。
kind: paper
part: 分类评测与政策适应
originalTitle: Shieldstral
originalUrl: https://arxiv.org/html/2607.25857v2
order: 317
sourceChecked: 2026-11-14
code: labs/174-gallery-labels
prerequisites:
  - id: course-calibrating-confidence
    title: 说“有九成把握”真的有九成吗
    link: /zh-cn/course/14-evaluation-reliability/calibrating-confidence
related: [model-shieldstral, lab-gallery-labels, course-evaluating-refusal-and-instruction-boundaries]
sources:
  - title: Shieldstral 报告
    url: https://arxiv.org/html/2607.25857v2
    version: arXiv v2，2026-08-04
  - title: Shieldstral 模型卡与打分示例
    url: https://huggingface.co/mistralai/Shieldstral-1.0-3B/blob/003ec7e2b0bab5f0e6307edbaf186fa5822b76f5/README.md
    version: 固定 003ec7e
  - title: Mistral Moderation 发布文
    url: https://mistral.ai/news/mistral-moderation/
    version: 2024-11-07
---

# 带读 Shieldstral，遇到新问法怎样计分

拿两张都带有年份的卡去考试，一张写制作年份，一张只写入藏年份。题目若始终问“给了制作年份吗”，只找四位数字的办法就会露馅。反过来，固定第一张卡，改问制作年份和当前展厅，能检查模型有没有读题。这两个实验各固定一项，论文的图 3 和图 4 正好可以对照着读。[图 3 与训练配对](https://arxiv.org/html/2607.25857v2#S3.F3) · [图 4 与评测配对](https://arxiv.org/html/2607.25857v2#S4.F4)

## 同材料换问题，同问题换材料

图 3 用同一段内容配两种问题，询问匹配的类别和相邻但不匹配的类别。图 4 的评测例子反过来，固定目标问题，对两份成对材料分别给出标签。若只认文风，把两份都判为阳性，第一份可以命中，第二份却会误报。这里的一对材料用来检查能否区分相邻类别。评测的 12 个大类下有 26 个子类，再下分为 52 个叶子；每层的每个类别各有一道固定问法，共 $12+26+52=90$ 道。这是问法的数量。一个问法下仍然可以放许多正、负样本。[任务输入结构](/zh-cn/models/shieldstral) · [附录的层级清单](https://arxiv.org/html/2607.25857v2#A2.T9)

用附录 B 的名册核对附录 D，还有一处容易漏读。v2 的 HTML 表 12 列了 89 行类别，其中 Physical Property 只有一条评测样本，作者用横杠省略分数。对照表 9 的 90 个名字，Drug Operations 这个中间层名称没有单列，下面两个叶子类别仍在。该表可读出 88 个 Shieldstral 数值。计算全表均值前，应先报告哪些行确有成绩，横杠也不能填作零。[表 9 名册](https://arxiv.org/html/2607.25857v2#A2.T9) · [表 12 及样本数脚注](https://arxiv.org/html/2607.25857v2#A4.T12)

## 精确率降了，F1 为什么还能升

表 5 对照的是细分类**验证集**上的训练阶段。只用公开数据时，精确率为 90.8%，召回率为 46.0%，说明它判阳性时常常正确，却漏掉不少正例。加入生成的分类数据后，两项变为 75.9% 和 95.0%。作者报告 F1 从 61.1 升到 84.4，相差 23.3 个百分点。拿小票据一样的展签试一下：一个漏报被找回时，其他卡也可能被误报。要同时看两种变动。[表 5](https://arxiv.org/html/2607.25857v2#S7.T5) · [查六张卡的误报与漏报](/zh-cn/labs/gallery-labels)

表 7(b) 仍是细分类验证集，按配方合并三个检查点得到 88.7%。图 7 换到适应性测试，Shieldstral 的精确率、召回率、F1 分别为 93.2%、89.6%、91.3%。两处数据集和处理阶段不同，用 91.3 减 84.4 不能单独衡量合并的贡献。图 7 中 GPT-OSS-Safeguard-20B 的 F1 为 94.1%，图注另外写明了推理设置。[验证集的对照](https://arxiv.org/html/2607.25857v2#S7.T7) · [测试集结果](https://arxiv.org/html/2607.25857v2#S7.F7)

## 一个总分会盖住什么

先看图 5 的请求与回答分类，再看图 6 的拒答识别。两张图都写 F1，Shieldstral 的总分分别是 84.9% 和 91.5%，预测的却是两个事件。附录 A 又把语言拆开：印尼语请求分类为 55.5%，回答分类为 94.1%。作采购或研究对照时，需要先问自己的输入更像哪一列。[图 5](https://arxiv.org/html/2607.25857v2#S7.F5) · [图 6](https://arxiv.org/html/2607.25857v2#S7.F6) · [附录表 8](https://arxiv.org/html/2607.25857v2#A1.T8)

### 每个基准一票，能算出合并的 F1 吗 {#dataset-f1}

图 8 的三个多模态基准分别为 97.7%、81.8%、72.0%，等权平均约为 83.8%。LlavaGuard 的部分测试图当时无法取得，作者只用可取得的子集。若想求所有图像合在一起的 F1，需要逐样本结果或各组的命中、误报、漏报数；仅把三个 F1 加权也不能代替这一步。[多模态评测与脚注](https://arxiv.org/html/2607.25857v2#S7.F8)

[两柜展签](/zh-cn/labs/gallery-labels#pool-counts)给了一个可以逐张检查的例子。两个柜子的卡片数相同，F1 分别是 1 和 0。两柜等权得到 0.5。合并六张卡的计数后，结果却可以是 0.75，也可以是约 0.857。要分辨是哪一次，得回去看第二柜误报了几张。

<details class="check-question"><summary>图 3 与图 4 各固定了什么？</summary>

图 3 的示例固定内容，换所问类别。图 4 的评测示例固定同一目标问题，换成对的正负材料。

</details>

<details class="check-question"><summary>可以用 91.3 减 84.4，得出权重合并贡献了 6.9 个百分点吗？</summary>

表 5 与图 7 使用不同评测集合。检查合并贡献应在同一验证集上比较表 7 的对应行。

</details>

<details class="check-question"><summary>只有三个数据集的 F1 和样本数，能还原将所有样本合并后的 F1 吗？</summary>

一般不行。需要各组的 TP、FP、FN，先相加，再代入同一个 F1 公式。

</details>
