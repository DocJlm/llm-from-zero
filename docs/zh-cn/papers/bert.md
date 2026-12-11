---
id: paper-bert
title: 带读 BERT，怎样从一段话里圈出答案
description: 从双向编码和遮词预训练读到问答的两组端点分数，再用消融表和源码辨认哪些候选可以评分。
kind: paper
part: 预训练与理解
originalTitle: "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding"
originalUrl: https://aclanthology.org/N19-1423/
order: 399
sourceChecked: 2026-12-12
code: labs/198-answer-windows/span_windows.py
prerequisites:
  - id: course-causal-attention
    title: 因果 Attention：Q、K、V 与不能偷看的位置
    link: /zh-cn/course/06-transformer/causal-attention
related: [model-bge, course-tokenizers-bpe, lab-answer-windows, course-traceable-index]
sources:
  - title: Devlin、Chang、Lee 与 Toutanova 的 BERT 论文
    url: https://aclanthology.org/N19-1423.pdf
    version: NAACL 2019，图 1–2、4.2–4.3 节、表 2、3、5、8
  - title: BERT 作者发布的问答实现
    url: https://github.com/google-research/bert/blob/eedf5716ce1268e56f0a50264a88cafad334ac61/run_squad.py
    version: 固定源码中的窗口、端点打分与候选过滤
  - title: 台大 2022 春季机器学习 HW7
    url: https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/hw7_slides.pdf
    version: 第 10–14、18–21、26 页；中文抽取作业与论文英文基准分别核对
---

# 带读 BERT，怎样从一段话里圈出答案

柜台贴着“取件时请出示蓝舟两字”。有人问“取件码是什么”，你用笔从“蓝”圈到“舟”就能回答。程序可以学两件事：在哪个位置下笔，在哪个位置收笔。若收笔分数最高的位置恰好落在下笔位置左边，该交出什么？带着这个问题看论文图 1 右上角的两支箭头。[图 1，物理第 3 页](https://aclanthology.org/N19-1423.pdf#page=3)

## 为什么同一个字要看它两边

读“他到银行取钱”和“他到河岸取水”，我们会根据相邻词语判断取的是什么。BERT 用多层 Transformer 编码一个给定序列，每层里，一个非填充位置可以从左右两个方向收集信息。把问题和原文一起编码时，原文中“蓝”的向量就能包含来自问题的信息。生成下一个词时使用的因果遮罩只准一个位置看自己和左侧；读一段已经给全的材料时，可以采用另一种可见范围。[第 3 节](https://aclanthology.org/N19-1423.pdf#page=3) · [复习可见性矩阵](/zh-cn/course/06-transformer/causal-attention)

但如果把正确词摆在原位，又要求深层网络预测它，复制就成了捷径。论文选出约 15% 的 WordPiece 位置做预测。对已选位置，80% 换成 `[MASK]`，10% 放入随机词元，余下 10% 保留原词元。三个分支都要预测原来的编号；其余可见词参与计算，却没有这一项预测损失。假设恰好选中了 20 个位置，按比例的期望是 16、2、2，单个样本里的实际个数可以不同。附录表 8 专门改动了这三种概率，还把微调与固定特征两种用法分列。[第 3.1 节](https://aclanthology.org/N19-1423.pdf#page=4) · [表 8](https://aclanthology.org/N19-1423.pdf#page=16)

原版还有一个判断两段文字是否前后相接的目标，称为下一句预测（NSP）。论文按约一半真实后继、一半随机片段构造训练对，用首位 `[CLS]` 的输出做二分类。这里的“一句”可以是一段连续文字。实际做问答时，装进模型的两段变成问题与正文。BERT 在 2018 年 10 月公开预印本，2019 年发表会议版；下文的表号按会议版。[版本日期](https://arxiv.org/abs/1810.04805) · [会议版](https://aclanthology.org/N19-1423/)

## 三种输入向量怎样加到一起

把开头的例子排成 `[CLS] 问题 [SEP] 原文 [SEP]`。对位置 $i$，先加上词元、段号和位置对应的三个向量。词元向量表示这一格写的符号；段号区分问题和原文；位置区分两个相同的字分别出现在哪一格。它们的宽度相同，加完仍然是一行向量。图 2 里，第二段开头的位置信息接着第一段往下数。[图 2](https://aclanthology.org/N19-1423.pdf#page=5)

论文常用的 Base 是 12 层、隐藏宽度 768、12 个注意力头；Large 是 24 层、宽度 1,024、16 个头。中文作业固定的词表有 21,128 项，其配置给位置表留了 512 格。注意力随长度变贵，某个检查点究竟能直接查到多少个位置向量，还得看它实际训练并发布的配置。[论文结构说明](https://aclanthology.org/N19-1423.pdf#page=3) · [中文模型固定配置](https://huggingface.co/google-bert/bert-base-chinese/blob/8f23c25b06e129b6c986331a13d8d025a92cf0ea/config.json)

## 两支箭头为什么不能各拿最高的一格

在第 4.2 节，$T_i$ 是该位置经过编码后的向量。用两个可学习的向量 $S,E$ 分别给每个位置打起点分数 $s_i=S^\top T_i$ 和终点分数 $e_i=E^\top T_i$。训练时分别对两组位置分数做 softmax，让已标注的起点和终点得到更大概率。微调会更新编码器和问答头。推断时，一段从 $i$ 到 $j$、包含两个端点的候选，得分为 $s_i+e_j$。对同一输入的两个 softmax，归一化项与候选位置无关，所以这样排序与按两个端点概率的乘积排序一致。跨窗口时，归一化项可能不同。[第 4.2 节](https://aclanthology.org/N19-1423.pdf#page=6)

给“蓝、舟、到、站”四个位置标上下面的数。这是便于手算的例子。

| 正文位置 | 蓝 | 舟 | 到 | 站 |
| --- | ---: | ---: | ---: | ---: |
| 起点分 | 5 | 0 | **6** | 0 |
| 终点分 | 0 | **8** | 0 | 1 |

先各取最大，得到“从到开始，在舟结束”，顺序颠倒。若答案最多长三个位置，可以逐个枚举正文内满足 $i\le j$、$j-i+1\le3$ 的配对。“蓝舟”得 $5+8=13$，“到站”得 $6+1=7$，前者胜出。实际发布的 SQuAD 程序先取高分起点和终点候选，再过滤正文映射、次序、长度以及起点所属的重叠窗口；有限候选搜索与枚举全部配对的范围不同。[作者的候选过滤](https://github.com/google-research/bert/blob/eedf5716ce1268e56f0a50264a88cafad334ac61/run_squad.py#L780-L815) · [运行这道例题](/zh-cn/labs/answer-windows#endpoint-pair)

如果材料没有答案，第 4.3 节另给出空答案分数，用 `[CLS]` 的起点和终点分数相加，再把最佳非空跨度与空答案比较；阈值根据开发集确定。中文 HW7 示例则直接取起止各自的最大值。筛掉问题字和分隔符适用于“只从正文交回一段”的分支，需要支持空答案时，还要为弃答单独留位置。[论文的空答案规则](https://aclanthology.org/N19-1423.pdf#page=7) · [课程示例第 18 格，按零计](https://colab.research.google.com/drive/1QloQ42zYwX_ETAs2GIkeh8qFj0UjHXfH)

## 表中换了哪些条件

表 2 的 SQuAD 1.1 开发集上，Base 单模型的 EM/F1 为 80.8/88.5，Large 单模型为 84.1/90.9。前者的测试列留空。测试 F1 达到 93.2 的那一行，还用了集成和 TriviaQA。EM 问整串是否匹配评测规则，F1 则给部分词语重合计分；同一行的两列已经是两个问题。中文作业里的验证代码直接比较处理后的字符串与参考答案，另一套数据和评分处理需要单列。[表 2 及表注](https://aclanthology.org/N19-1423.pdf#page=7)

表 5 换了比较方法。Base 的 SQuAD 开发集 F1 从 88.5 到去掉 NSP 后的 87.9，差 0.6 分。下一行还换成从左到右的模型，得到 77.8；将 88.5 与 77.8 的全部差距归到 NSP 会同时混入方向与训练目标的变化。读消融表时，先在相邻两行划出真正改了哪几项。[表 5 与实验说明](https://aclanthology.org/N19-1423.pdf#page=8)

## 把长段落切开以后再问一次

如果问题变成“这张告示与问题有多相关”，一个问题与一张告示只需得到一个分数。要圈出原文里的取件码，问答头还得给各个位置分别打起点分和终点分。[BGE 的告示重排](/zh-cn/models/bge)

现在把“蓝”和“舟”放到两扇窗的交界处。即使两次模型调用各自都选对眼前的一端，也交不出同一窗内的完整答案。在[滑窗与端点实验](/zh-cn/labs/answer-windows)里，可以移动窗口、查看 4,131 道验证题的覆盖表，也可按读者包说明取得原件复算，并对照六个原创小编码器读同一张取件卡时选了哪一行。先问“这扇窗能不能看到”，再问“能看到时有没有选对”。

**自测。** 同一窗内把全部起点分数都加 10，最佳合法跨度会改变吗？如果只给两个窗口中的一个加 10，再用原始分数比较两窗，会怎样？

<details>
<summary>展开核对</summary>

同一窗的所有候选都多 10 分，排序不变，起点的 softmax 概率也不变。如果只有第一窗整体加分，按原始分数进行的跨窗排序可能改变。检查候选是否合法，和检查不同窗口的分数能否直接比较，是两个独立步骤。

</details>
