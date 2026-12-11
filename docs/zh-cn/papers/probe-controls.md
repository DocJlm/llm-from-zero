---
id: paper-probe-controls
title: 带读词性探针：97% 的正确率能说明什么
description: 对照 Hewitt 与 Liang 的词类型控制任务、表 1 的两种探针和表 2 的两层 ELMo，再用真实语料上的查词表实验拆开见过词与未见词。
kind: paper
part: 评测、可靠性与可解释性
order: 389
originalTitle: Designing and Interpreting Probes with Control Tasks
originalUrl: https://aclanthology.org/D19-1275/
sourceChecked: 2026-12-11
prerequisites:
  - id: course-observing-and-intervening
    title: 观察、读出与干预
    link: /zh-cn/course/14-evaluation-reliability/observing-and-intervening
related:
  - course-features-and-circuits
  - course-designing-controlled-comparisons
sources:
  - title: Hewitt 与 Liang 的正式论文
    url: https://aclanthology.org/D19-1275/
    version: EMNLP-IJCNLP 2019，第 2733–2743 页，图 1、3、4 与表 1、2。
  - title: 作者的控制任务实现
    url: https://github.com/john-hewitt/control-tasks/blob/be70d7f42324797dcf2bb5360a94d8e64100fea8/control-tasks/task.py
    version: 固定提交 be70d7f4，词类型随机标签的生成、保存和复用。
  - title: English Web Treebank
    url: https://github.com/UniversalDependencies/UD_English-EWT/tree/4c89b5833a70aa5ed3a00bad2f23f57992cc7df8
    version: UD r2.16，训练、开发、测试三份 CoNLL-U；本书查词表实验的独立语料。
---

<script setup>
import ProbeTallies from '../../.vitepress/theme/components/ProbeTallies.vue'
</script>

# 带读词性探针：97% 的正确率能说明什么

看到英文 `book`，你可能先想到“书”，也可能想到“预订”。假设一个小分类器只看语言模型给出的向量，就能判断这里是名词还是动词。它的正确率超过 97%。这个分数里，多少来自向量保留的语言规律，多少来自分类器自己学会了“这个词通常是什么词性”？Hewitt 与 Liang 的办法是给同一个分类器再出一份考卷。[正式论文与版本](https://aclanthology.org/D19-1275/)

## 第二份考卷为什么要固定每个词的答案？ {#fixed-type-label}

第一份考卷保留每次出现时的真实词性。第二份先为每个**词类型**抽一个标签，写进一张表，以后凡遇到这个词，一律用这张表的答案。两句里的 `book` 在第一份卷子上可以不同，在第二份上必须相同。若每出现一次都重新抽签，连记性再好的分类器也无法重用上次学到的答案，考查的问题就变了。

图 1 把这张表画在句子上方。词性实验从 45 个可能标签中抽取，采用训练词性分布作抽样概率。实现先遍历各划分的词形，建立控制任务的固定映射；训练探针只能使用训练样本的监督。完整任务定义里允许有开发集的新词，与提前把新词答案交给预测器，是两回事。[图 1 的两个句子](https://aclanthology.org/D19-1275.pdf#page=1) · [§2.1 的标签抽样](https://aclanthology.org/D19-1275.pdf#page=3) · [作者的标签生成代码](https://github.com/john-hewitt/control-tasks/blob/be70d7f42324797dcf2bb5360a94d8e64100fea8/control-tasks/task.py#L627-L681)

依存边预测的答案是句中的位置，长短句的备选位置数不同。作者在这里为词类型抽取一种行为：指向自己、首词或末词，然后在当前句子里换算成位置。取长为 4 的句子，首词若抽到“自己”或“首词”，输出都为 1。图 3 的控制边也不要求构成合法句法树。读两种控制任务时要分清，前者固定的是标签，后者固定的是产生位置的规则。[图 3 与 §2.2](https://aclanthology.org/D19-1275.pdf#page=3)

## 表 1：为什么多答对 0.1 个百分点，选择性却少了 21.5 个点？ {#two-probes}

先固定 ELMo 第一上下文层，给每个词取该层表示。一份探针学习真实词性，另一份采用同样的探针结构学习控制标签。作者定义**选择性**为真实任务准确率减去控制任务准确率。表 1 顶部是默认配置，在开发集上读这两行：

| 词性探针 | 真实词性准确率 | 控制任务准确率 | 选择性 |
| --- | ---: | ---: | ---: |
| 线性 | 97.2% | 71.2% | 26.0 个百分点 |
| 一层隐藏层的 MLP | 97.3% | 92.8% | 4.5 个百分点 |

MLP 在真实词性上只增加了 0.1 个百分点，在随机词表上却增加了 21.6 个百分点。多出来的表达能力让它更擅长记住词与任意标签的对应关系。不能把 26.0 或 4.5 解释成原模型在预测下一词时“用了多少词性知识”；实验训练和评估的是额外的读出器。[表 1，印刷第 2737 页](https://aclanthology.org/D19-1275.pdf#page=5)

表内还有两组条件。以依存边的双线性探针为例，默认行的两项准确率为 89.0%、82.4%，差 6.6 个点；0.4 dropout 行才是 90.4%、73.7%，差 16.7 个点。结果段的一句话把 16.7 写进了默认配置的讨论。复算时先锁定同一组的同一行。作者制表脚本也先从同一任务的原始结果中取出真标签和控制标签两项，再相减并格式化输出。[表 1 及其相邻正文](https://aclanthology.org/D19-1275.pdf#page=5) · [作者制表代码](https://github.com/john-hewitt/control-tasks/blob/be70d7f42324797dcf2bb5360a94d8e64100fea8/scripts/codalab/make_table_1.py)

## 表 2：换一层以后，是哪份考卷变难了？ {#two-layers}

只看线性词性探针，第一层 ELMo 的真实准确率为 97.2%，选择性为 26.0 个点。第二层的两项分别为 96.6% 和 31.4 个点。用表中显示值倒推，控制准确率从约 71.2% 降至 65.2%。真实任务只下降约 0.6 个点，控制任务下降约 6.0 个点，差值因此扩大约 5.4 个点。两个“哪一层更好”的答案取决于问的是哪一个量。这里的读数按表格精度取整。[表 2，印刷第 2740 页](https://aclanthology.org/D19-1275.pdf#page=8)

图 4 还能复查“让探针更简单”具体改了什么。五列分别改变训练样本数、秩或隐藏层宽度、dropout、权重衰减、训练步数。一列内同时看真实任务和选择性；过度缩小样本量可能连真实依存边也学不好。图中横轴是实验条件，不能把相邻点间的图上距离当作等量的正则化强度。[图 4](https://aclanthology.org/D19-1275.pdf#page=6)

如果把“换一层”改成“换一个训练时刻”，可以从[同一条训练轨迹的检查点](/zh-cn/models/pythia#_154-个检查点怎么数出来)取两份表示。照[对照实验的填写方法](/zh-cn/labs/controlled-comparisons#_6-把真实研究设计补到能够执行)固定取哪一层、用哪些词、怎样划分训练和测试，再给两份表示各训同样预算的探针。若只给后一个时刻增加训练轮数，就无法把差距单独归给表示。

## 不看上下文，查词表能答对多少？ {#seen-word-denominator}

换到公开的 English Web Treebank r2.16，做一项可以把分母数清楚的实验。预测器把训练中每个区分大小写的词形映射到它最常见的标签；没见过的词一律猜训练中最常见的标签。例如训练集里的小写 `book` 有 22 次标成 NN、7 次标成 VB、2 次标成 VBP。因此真实任务上，它永远为 `book` 猜 NN。控制任务改用作者代码生成的词形标签表，预测器仍只从训练样本中学习。这个预测器没有语言模型向量。[所用语料版本](https://github.com/UniversalDependencies/UD_English-EWT/tree/4c89b5833a70aa5ed3a00bad2f23f57992cc7df8) · [作者的公开示例与论文实验说明](https://github.com/john-hewitt/control-tasks/blob/be70d7f42324797dcf2bb5360a94d8e64100fea8/README.md)

| 开发集所含位置 | 位置数 | 真实词性答对 | 控制标签答对，种子 17 |
| --- | ---: | ---: | ---: |
| 词形在训练中出现过 | 23,059 | 20,681 | 23,059 |
| 词形未在训练中出现 | 2,088 | 452 | 328 |

```python
rows = [(23059, 20681, 23059), (2088, 452, 328)]
total = sum(n for n, _, _ in rows)
real = sum(ok for _, ok, _ in rows) / total
control = sum(ok for _, _, ok in rows) / total
print(total, round(100 * real, 2), round(100 * control, 2),
      round(100 * (real - control), 2))
```

输出是 `25147 84.04 93.0 -8.96`。控制任务在见过的词上全对，是因为每个词形始终对应同一个控制标签。真实词性会随上下文变化，查表无法把这些位置都答对。把控制种子换为 29，见过词仍答对 23,059 个，未见词则从 328 个降到 261 个；数据划分和预测规则都没变。此处统计保留标点，按 CoNLL-U 整数编号的词计数。论文表 1、2 用的是 Penn Treebank 与 ELMo，此处的 84.04% 描述的是另一份语料上的查表规则。

如果一种表示上的探针在真实任务和控制任务上都很强，接下来可以固定层、划分和词表，改变探针容量，观察两项成绩如何移动。若想知道原网络作答时是否依赖某个方向，还需要对内部状态动手，并重新计算输出。[观察与干预](../course/14-evaluation-reliability/observing-and-intervening)

想从原始词性标注重算这张表，可以下载[查词表复算包](/labs/probe-controls/probe-controls.zip)。在解压后的包根目录按 `START.txt` 运行。首次取得约 18 MB 的固定代码和语料，核过散列以后即可离线重算。程序保留词形大小写；训练中同一词形出现次数并列时，按标签顺序打破平局。包内还有两种种子的完整整数结果，可先直接对照。

## 给每个词形一票，查表成绩会变多少？ {#word-or-position}

假设一份小测验里，`book` 出现九次，`reserve` 只出现一次。前九次都猜对，最后一次猜错。按位置数，正确率是 90%。先给每个词形各算一个比例再平均，两个词形各占一半，正确率变成 50%。预测没有变，常见词在总分里的分量变了。

下面保持刚才的训练集、查表规则和两份控制标签表不动。“真实”指预测原词性，“控制”指预测给每个词形抽到的固定标签。每条色带都从 0% 画到 100%，中线是 50%。先选开发集和全部词形，再把范围改为“没出现过”。

<ProbeTallies />

<details class="check-question"><summary>真实词性从 84.04% 降到 65.76%，能说模型忘记了词性吗？</summary>

没有更新参数，甚至没有用到语言模型。开发集中，训练时出现过的词形覆盖了 25,147 个位置中的 23,059 个，约占 91.7%。但按不同词形数，只有 5,494 种里的 3,832 种，约占 69.7%。改成每个词形一票，没见过的词形所占份额就大了很多。

此外，同一组内部也会重新分配份额。即使只看出现过的词形，真实词性按位置算约为 89.69%，按词形平均约为 84.94%。要完整还原第二个分数，需要每个词形自己的正确比例。

</details>

<details class="check-question"><summary>控制任务为什么可以用全对词形数直接除，真实任务却不行？</summary>

固定种子 17。查表对每个词形总给同一预测，控制标签也总相同。因此同一词形要么次次对，要么次次错。开发集 5,494 种词形中，3,832 种见过的都答对，另猜对 263 种未见词形，算出 $(3832+263)/5494\approx74.54\%$。

真实词性会随句子变。一个词出现四次、答对三次，应给它记 0.75。只数全对的词形会把这部分成绩扔掉。

</details>

<details class="check-question"><summary>把种子从 17 换成 29，哪一组控制成绩一定不变？</summary>

选择“出现过”。预测器每次都能在训练表里找到这个词形的固定控制标签，两套种子的标签编号可能不同，正确率都是 100%。只看未见词形，两次都用各自训练里最常见的控制标签猜。按位置数，答对数从 328 变为 261。两个种子的差不能用来估计全部随机种子的波动范围。

</details>

<details class="check-question"><summary>原论文表 2 的选择性上升了，哪张卷子的成绩下降得更多？</summary>

由“控制准确率等于真实准确率减选择性”，第一层约为 71.2%，第二层约为 65.2%。控制卷下降约 6.0 个百分点，真实卷下降约 0.6 个点。因此选择性上升约 5.4 个点。这个计算用的是[论文的两层结果](#two-layers)，和上面的 EWT 查表分开记。

</details>

下载[词形与位置复算包](/labs/probe-types/probe-types.zip)。只看数值时打开 `research/reading/probe-types-20261211.json` 即可。若要重建两套标签表，在有 PyTorch 和 NumPy 的环境里，进入含 `research` 的目录执行下面一行。它会按清单取得作者的一份代码和三份 EWT 标注，核过散列再计算。

~~~bash
python -B -X utf8 research/reading/probe-types-20261211.py --fetch --out fresh.json
~~~

复算文件中，各词形等权的成绩记作 `type_acc`。按位置的成绩记作 `position_acc`。首次取回原件后，可去掉 `--fetch` 并换一个新文件名离线复算。
