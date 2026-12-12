---
id: lab-document-splits
title: Lab10 只认文档编号，70 种分法能拿几次满分
navTitle: Lab10 八段文字的 70 种分法
description: 每次用四段训练、四段验证。逐段查出哪些靠文档编号答对，哪些靠默认标签猜中，再把全部分法分组复算。
kind: lab
part: CPU 编程综合实验
order: 119
prerequisites:
  - id: course-data-splits-generalization
    title: 数据划分与泛化
    link: /zh-cn/course/03-math-ml/data-splits-and-generalization
related:
  - course-classification-metrics-thresholds
  - course-evidence-evaluation
  - lab-practice-audit
hardware: Python 3.10 或更新版本，CPU 与标准库，无需下载模型
code: labs/10-evaluation/split_grid.py
sources:
  - title: LeeDL 第二次作业及公开语音划分
    url: https://github.com/datawhalechina/leedl-tutorial/blob/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW2_Classification/HW2_Classification.ipynb
    version: 2026-12-13，核对第 8、18、20 格的划分种子、比例及记录数量。
  - title: libriphone v1.0 处理包
    url: https://github.com/xraychen/shiny-robot/releases/tag/v1.0
    version: 2026-12-13，核对划分表、标签表、特征条目及部分封装长度。
  - title: torchaudio 的 LibriSpeech 文件编号解析
    url: https://github.com/pytorch/audio/blob/v2.8.0/src/torchaudio/datasets/librispeech.py#L45-L51
    version: v2.8.0，核对说话人、章节和语句三个字段。
  - title: Python itertools.combinations
    url: https://docs.python.org/3/library/itertools.html#itertools.combinations
    version: 2026-12-10，核对按输入位置取组合的顺序及组合数量。
  - title: scikit-learn GroupKFold
    url: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html
    version: 2026-12-10，核对分组互斥的含义。实验自行列出组合，无需安装此库。
---

<script setup>
import DocumentSplits from '../../.vitepress/theme/components/DocumentSplits.vue'
import SpeakerSplits from '../../.vitepress/theme/components/SpeakerSplits.vue'
</script>

# Lab10 只认文档编号，70 种分法能拿几次满分

一份教材有两段。老师把第一段归到“代码操作”，请你判断第二段。如果已知这份教材的两段一定属于同一类，只看封面就能交出答案。换成一本没见过的教材，这个办法还管用吗？

[第 312 节](../course/03-math-ml/data-splits-and-generalization)里有四份文档。每份两段，标签相同。这里把正文盖住，只留下编号和答案。A、D 属于概念解释，标签为 0。B、C 属于代码操作，标签为 1。程序只能看见训练段落的标签。

| 文档 | 两段的编号 | 答案 |
| --- | --- | --- |
| A | A1、A2 | 0 |
| B | B1、B2 | 1 |
| C | C1、C2 | 1 |
| D | D1、D2 | 0 |

每次拿走四段给程序建表，剩下四段用来验证。给一个验证编号，先看首字母。训练里见过这份文档就查表。没有见过就猜四条训练记录中票数多的标签，平票猜 0。这个备用办法叫作**回退**。程序先给出预测，核对时才揭开验证标签。

## 先猜第 2 种，再换一段 {#try-splits}

先保留默认的“平票猜 0”。第 2 种拿到 A1、A2、B1、C1。训练标签是 0、0、1、1。B2、C2 都有同伴，D1、D2 却没有。两次回退都猜 0，正好全对。

接下来点“第 4 种”。训练集只把 C1 换成 D1。先猜哪份文档现在要靠回退，再看四张结果。拖动滑块可以看其余分法，键盘聚焦滑块后用方向键逐个切换。

<DocumentSplits />

共有文档指两侧都有段落的文档。第 2 种与第 4 种各有两份。分数从 4/4 降到 2/4，因为现在要给 C1、C2 猜标签，训练里有三个 0，两个回退都猜错了。

回到第 2 种，盯住 D2。再点第 21 种，训练里的 A2 换成了 D1。两次都是 4/4，D2 的预测也都是 0。D2 旁边的“回退”怎么变成了“查表”？因为训练里已有 D1，程序直接沿用了它的标签。两次验证只有 B2、C2、D2 相同，比较同一段的预测依据时要从这三段里挑。

第 49 种也能查到四个答案。它的训练段落与第 312 节种子 1 抽到的相同，页面把编号排好了序。第 15 种则把 A、D 的两段都拿去训练，所有验证段落都来自 B、C，回退四次都错。

下面先按默认规则数完 70 种分法。想先试另一条规则，可以直接看[谁的满分会消失](#tie-rule)。

## 到底有多少种分法

按顺序挑四段，有 $8\times7\times6\times5$ 种选法。同一组四段可以排出 $4\times3\times2\times1$ 种顺序。这些顺序都会建出同一张表，所以只保留一种。训练集确定以后，余下四段也确定了。

$$
\frac{8\times7\times6\times5}{4\times3\times2\times1}=70.
$$

先数每份文档给了几段训练材料。要凑成四段，只有下面三种情况。

| 每份贡献的段数，按大小排 | 共有文档数 | 分法数 | 答对 0 段 | 答对 2 段 | 答对 4 段 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2、2、0、0 | 0 | 6 | 2 | 4 | 0 |
| 2、1、1、0 | 2 | 48 | 0 | 40 | 8 |
| 1、1、1、1 | 4 | 16 | 0 | 0 | 16 |

第一行要从四份文档里挑两份整本放进训练，一共有 6 种。若训练两份同类，验证全是另一类，四次回退都错。若各一份，回退猜 0，刚好答对两段。最后一行每份都能任选第一段或第二段，合计 $2^4=16$ 种，验证时全都能查表。

中间一行先选哪份全部进训练，有 4 种。再选哪份完全没进训练，有 3 种。剩下两份各有 2 种选法，所以有 $4\times3\times2\times2=48$ 种。

### 中间那 8 次满分从哪里来

把全部进训练的文档叫作甲，完全没进训练的叫作乙。其余两份每份留一段验证，必定查对。能否满分只看乙的两段。

| 甲的标签 | 乙的标签 | 训练中的 1 有几票 | 回退 | 乙的两段 |
| ---: | ---: | ---: | ---: | --- |
| 0 | 0 | 2 | 0 | 都对 |
| 0 | 1 | 1 | 0 | 都错 |
| 1 | 0 | 3 | 1 | 都错 |
| 1 | 1 | 2 | 0 | 都错 |

甲、乙都是 0 时，A 和 D 可以交换角色。B、C 各能选一段去训练，于是有 $2\times2\times2=8$ 次满分。加上四份文档都能查到的 16 次，一共 **24 次满分**。

若 70 种分法等可能，四段验证的平均准确率为

$$
\frac{2\times0+44\times2+24\times4}{70\times4}
=\frac{184}{280}=\frac{23}{35}.
$$

如果任务明确要求遇到新教材，就只看第一行。六种划分里一共猜对八段，平均准确率为 $8/24=1/3$。在这八条记录中，把一类多放几条进训练，留给验证的这一类就相应变少。这个特意构造的小集合会让多数票吃亏。两个平均数各自对应一种取样方式。280 次判定反复使用了同样八段材料，不能当作收集到 280 条独立反馈。

### 只换平票规则，谁的满分会消失？ {#tie-rule}

回到[分法滑块](#try-splits)，选第 2 种，来回切换“平票猜 0”和“平票猜 1”。两边各两票，D1、D2 都得靠回退。改猜 1，这两段一起答错。再试第 18 种，完全没进训练的是 C，改猜 1 反而让 C1、C2 一起答对。每次只改平票规则，训练段落和验证段落都不动。

还有两种容易误判的情况。第 21 种也是平票，但四段都查得到，改规则不会改任何预测。把滑块移到最左端看第 1 种。训练拿了 A、B 两份整本，验证只剩 C、D。改规则时，四个预测全翻转，答对的却始终是两段。只记“答对 2 段”，就不知道错在了哪份教材上。

把两套规则放在同一张表里。每一种分法只占一格。

| 分法数 | 平票猜 1 时满分 | 平票猜 1 时未满分 |
| --- | ---: | ---: |
| 平票猜 0 时满分 | 16 | 8 |
| 平票猜 0 时未满分 | 8 | 38 |

每套规则都有 24 次满分，其中只有 16 次重合。平票改猜 1，原来甲、乙都是 0 的 8 种失去满分，换成甲、乙都是 1 的 8 种拿到满分。

改变了多少次**逐段预测**？上面这两组共 16 种分法，各改变两段。另有 4 种分法像第 1 种一样，训练拿一份 0 和一份 1，各有两种选法，未见的四段一起换答案。合计 $16\times2+4\times4=48$ 次。两套规则在 280 次判定中仍各答对 184 次。

## 在自己的目录里复算 {#run-grid}

[下载第三编六个 CPU 实验](/labs/math-ml/math-ml-v1.zip)，解压，打开 `math-ml-v1`。确认能看到 `labs` 文件夹。Lab10 只用 Python 3.10 或更新版本的标准库。若系统用 `python3` 启动，就把命令开头的 `python` 换成 `python3`。

```bash
python -X utf8 labs/10-evaluation/split_grid.py --case 2
python -X utf8 labs/10-evaluation/split_grid.py
python -X utf8 labs/10-evaluation/test_split_grid.py
```

第一条会逐段打印 B2、C2、D1、D2 的预测。第二条只列实际出现的五种“共有文档数、答对段数”组合，末行应为 `总分法 70 总答对 184`。最后一条运行三个检查。把编号改成 0 会报错，编号从 1 开始。想继续找某个例子，给第二条命令加上 `--json`，就能看到每段的真实标签、预测和是否查表。

打开同目录的 `split_grid.py`，沿着 `cases()` 往下读。第一个循环用 `combinations(rows, 4)` 依输入顺序选择四行。接着用编号集合排除已选行，剩下的正好是验证行。真正做预测的是 `evaluation.py` 里的 `lookup_evaluate`。可以搜索 `mapping.get`，看它在查不到文档时用了哪个值。

想复算平票规则的影响，在解压后的 `labs/10-evaluation` 文件夹里新建 `compare_ties.py`，与 `split_grid.py` 放在一起。把下面的代码保存进去。读到 `groups` 那一行时，把方括号里的两个判断看作表格的行和列。第一个判断问原规则是否满分，第二个判断问新规则是否满分。

```python
from collections import Counter
from split_grid import cases

groups = Counter()
flips = 0
totals = [0, 0]
for row in cases():
    ones = sum(name[0] in "BC" for name in row["train"])
    score = 0
    for check in row["checks"]:
        guess = check["guess"]
        if ones == 2 and not check["lookup"]:
            guess = 1
        flips += int(guess != check["guess"])
        score += int(guess == check["truth"])
    groups[row["correct"] == 4, score == 4] += 1
    totals[0] += row["correct"]
    totals[1] += score

for first in (True, False):
    print(groups[first, True], groups[first, False])
print("预测改变", flips, "两套规则各答对", *totals)
```

仍在有 `labs` 的目录执行 `python -X utf8 labs/10-evaluation/compare_ties.py`。前两行应是 `16 8` 和 `8 38`，对应上表的两行。末行会看到 `48` 和两个 `184`。这里能用 B、C 的首字母数出标签 1 的票数，是因为开头那张表固定了每本教材的类别。程序只在训练平票且查不到编号时替换预测。

想把这个检查用到更大的语料上，先看[OLMo 版本之间有哪些差别](/zh-cn/models/olmo-history#_1-从哪一个-olmo-开始看)，再对照[报告怎样检查评测材料是否出现过](/zh-cn/papers/olmo-2#_8-未见过的评测-要核到题目划分)。给一段重复文字换个文件名，按文件名算的交集会怎样变？内容完全相同的两段，换名后仍应作为一对重复报告。

## 换了一句话，还是换了一个人 {#new-speaker}

换成五位同学朗读的十句话。每个格子是一句话，每个短条是一帧。这里把长度缩成几个小数字，方便你手算。先把同一句话当成一条记录，不管它有几帧。

**找第 5 人的三句话。** 按句分的时候，其中两句进了训练集，另一句进了验证集。切到“按人分”，再看这三句话去了哪里。

<SpeakerSplits />

两种分法都先取八成。按句分，十句取八句，剩下两句验证。按人分，五个人取四个人，剩下的人读了三句，验证集就有三句。点“换个顺序”，让种子变成 0。这次两种分法都剩两句。先猜验证集的总帧数会不会相同，再点两个按钮核对。

::: details 同样两句话，为什么一边有 11 帧，另一边只有 4 帧？
第一种分到两位同学的两句，分别有 3 和 8 帧。第二种把第 4 人的两句全部留下，分别有 1 和 3 帧。如果按帧计算准确率，一条较长的语句会贡献更多次判断。如果想让每位同学同等重要，还得把每个人的分数先算出来，再取平均。
:::

### 用公开数据核对一次 {#speaker-counts}

[下载说话人划分练习](/labs/speaker-split/speaker-split.zip)，解压后进入 `speaker-split` 文件夹。先运行前两条命令，分别对照图中的两种顺序。第三条会做六项离线检查。只用 Python 标准库。

~~~sh
python speaker_split.py
python speaker_split.py --seed 0
python test_speaker_split.py
~~~

看编号 `2-21-0001`。它表示第 2 人、第 21 章、第 1 句。默认按句划分时，这位同学在训练集中读的是第 20 章。只检查整串编号是否重复，看不到这层联系。

现在把同样的问题放进[一份逐帧音位分类作业](https://github.com/datawhalechina/leedl-tutorial/blob/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW2_Classification/HW2_Classification.ipynb)。它要判断一小段声音对应什么音位。说话人的编号在这里用来检查数据划分。想看看把长短不同的语句凑成一批时，补出的帧会怎样影响结果，可以接着看[第 1608 节](../course/16-multimodal/audio-inputs#same-two-frames)。

下面这条可选命令会联网。程序只读[公开压缩包](https://github.com/xraychen/shiny-robot/releases/tag/v1.0)的两段数据，合计约 1.2 MB。先核对摘要，再从训练划分表、标签表和文件名中数语句与帧。若网络不支持分段下载，可读包中说明，改用已有的同版 ZIP。

~~~sh
python speaker_split.py --fetch
~~~

按原作业的种子 1337 打乱语句，再把相同记录按人重分一次，得到下表。两次都只用有标签的 4,286 条记录，保留原测试集。

| 一开始打乱什么 | 验证句数 | 验证人数 | 其中训练时见过的人数 | 验证帧数 |
| --- | ---: | ---: | ---: | ---: |
| 语句 | 858 | 227 | 227 | 527,790 |
| 说话人 | 797 | 50 | 0 | 504,607 |

第一行的 858 句都没有在训练集中出现过。它们的说话人却全都出现过，其中 846 句连说话人和章节的组合都见过。第二行可以用来考察新说话人。换分法同时改变了验证的人、句子和帧数。单看这张表，还无法判断模型在两种条件下各能答对多少。

::: details 讲义里写了 4,268 条，为什么这里按 4,286 条算？
[第 10 页](https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/hw2_slides%202022.pdf#page=10)确实写了 4,268。我们用实际文件核对了三份名单。训练划分里的编号、标签表里的编号、特征文件名去掉扩展名之后的编号完全吻合，都是 4,286 个。按语句划分得到的 3,428 条训练记录与 858 条验证记录也和作业保存的输出相符。
:::

## 三个追问

<details class="check-question">
<summary>同样是满分，第 2 种和第 49 种能说明同一件事吗？</summary>

第 49 种每段都有同一文档的同伴。第 2 种有两段来自未见文档，平票时猜 0 帮它答对了两次。只给分数会漏掉预测依据。

</details>

<details class="check-question">
<summary>只改训练行顺序，会多出一种分法吗？</summary>

不会。这里只数标签出现几次，票数相同时明确选小标签。若改成平票时选首先遇到的标签，结果就可能依赖顺序，70 个集合不再覆盖这种新规则的所有行为。

</details>

<details class="check-question">
<summary>为什么第 4 种改成“平票猜 1”，C1 和 C2 仍然猜 0？</summary>

训练里的 A1、A2、D1 投给 0，只有 B1 投给 1。三票对一票，回退按多数猜 0。只有两票对两票时才用到平票规则。

</details>

最后，用[分类指标](../course/03-math-ml/classification-metrics-and-thresholds)检查第 15 种。真实正类有四条，预测正类一条也没有。召回率为零，精确率的分母为零，按本书逐类报告的约定记作未定义。
