---
id: paper-o1-learning-to-reason
title: 带读 o1 研究文章，十五道题怎么会答对 11.1 道
description: 沿训练计算与测试计算双图读到 AIME 的单样本、64 票共识和千选一，再亲手比较四次全对、至少一次正确和实际投票。
kind: paper
part: 推理模型训练与评测
order: 368
originalTitle: Learning to reason with LLMs
originalUrl: https://openai.com/index/learning-to-reason-with-llms/
sourceChecked: 2026-12-10
prerequisites:
  - id: model-openai-reasoning
    title: o1、o3 与作答预算
    link: /zh-cn/models/openai-reasoning
related:
  - course-test-time-compute
  - lab-card-ballots
  - course-comparing-uncertain-scores
sources:
  - title: Learning to reason with LLMs
    url: https://openai.com/index/learning-to-reason-with-llms/
    version: 2024-09-12，计算量散点图、评测设置、AIME 2024 得分与图注
  - title: Introducing ChatGPT Pro
    url: https://openai.com/index/introducing-chatgpt-pro/
    version: 2024-12-05，单次提交与四次全对两种判分
---

<script setup>
import FourAttemptScores from '../../.vitepress/theme/components/FourAttemptScores.vue'
</script>

# 带读 o1 研究文章，十五道题怎么会答对 11.1 道

一次做完十五道题，对十道或十一道都容易理解。2024 年 9 月的 o1 文章里却写着 11.1、12.5 和 13.9。先看这三个数前后的词：每道题可以生成多少份解答？哪份解答被选中？最后报的是一份卷子的整数成绩，还是换算成十五题的平均表现？[AIME 2024 段落](https://openai.com/index/learning-to-reason-with-llms/)

## 左图消耗训练预算，右图消耗作答预算

找到并排的两张黑点图。左边横轴是训练阶段计算量，右边是测试阶段计算量。两个纵轴都是 AIME 的 pass@1 准确率。右图先给运行设定作答预算，最后仍按一份答案判分。作者说明，后续评测在没有另外标注时，使用最高的测试计算设置。

把横轴盖住只看纵轴，两张图都表现出随展示的预算增加而提高的趋势。要回答“把作答上限从多少 token 加到多少，能多对几道题”，还须知道具体档位。原图横轴注明对数尺度，未标每个点对应的绝对计算量。也不能从两张分开的图上，读出训练一小时可以替代多少次线上回答。[训练与测试计算图](https://openai.com/index/learning-to-reason-with-llms/)

## 11.1、12.5、13.9 各交了哪一份答案？ {#which-answer-counts}

回到原文的 AIME 段落，保留作者给的近似百分数和十五题口径。每一行都只向判题器提交最终答案。

| 每题怎样得到最终答案 | 平均答对题数 / 15 | 原文百分数 |
| --- | ---: | ---: |
| 采样一份，直接提交 | 11.1 | 74% |
| 采样 64 份，按答案共识提交 | 12.5 | 83% |
| 采样 1,000 份，由学到的评分函数重排后提交 | 13.9 | 93% |

把 12.5 除以 15 得 0.8333…，和行文中的取整相符。11.1/15 描述单样本协议的平均结果，单张实卷当然没有十分之一个答对的题。文章中三组数字同时改变了候选数量与选答方法；拿 13.9 减 12.5，得到的是这两个整套条件的平均差。要单独研究评分函数，得让投票和评分器看到同一批候选。

再看同页的三栏图。AIME 比的是准确率，Codeforces 栏是百分位。89 百分位描述相对参赛者的位置；写成“89% 的题答对了”就换掉了分母。图注还另行标识单次成绩和 64 次共识成绩。抄数前要同时读栏名、单位、模型名和图注。[评测图与正文](https://openai.com/index/learning-to-reason-with-llms/)

## 十六张答卷里对了八张，四次全对的有几题？ {#four-ballots}

十二月的发布文新增了一种读法：每题四次作答都正确才得一分。下面是本书自编的四道题。每行四格代表同一题的四次结果。任选一格切换对错，再看“答卷”和“题”这两个计数单位。[四次全对的定义](https://openai.com/index/introducing-chatgpt-pro/)

<FourAttemptScores />

试着先选“正确集中在两题”，再选“每题各对两次”。两次都是 8/16，却分别有 2/4 和 0/4 的题四次全对。只看“至少一次正确”，又分别为 2/4 和 4/4。把一半的答卷判对，并没有确定正确答案是集中在哪几道题上。

若对**同一道题**的四次尝试独立，且每次答对概率均为 $p$，四次全对的概率才是 $p^4$。若每道题有自己的 $p_i$，即使题内独立，跨题平均也应先算每题的 $p_i^4$ 再取平均。直接把整张表的答对比例代进去，多加了一条“各题成功概率相同”的假设。上面的十六格是手工构造的已知记录，直接逐行数就有答案。

## 八个对勾能摆出多少种成绩单？ {#eight-ticks}

在上面的表里保持八个对勾不变。能让四题都至少答对一次，同时有两题四次全对吗？

<details class="check-question"><summary>两项各自都能达到最大值，能一起达到吗？</summary>

两行全对已经用完八个对勾，剩下两行只能是空的。因此只见过八次正确时，至少一次正确的题数可以达到四，四次全对的题数可以达到二，但不能在同一张表上同时达到这两个上限。

把甲乙丙丁和每次尝试都看成有编号的位置，从 16 格里挑 8 格打勾，共有 $\binom{16}{8}=12{,}870$ 种填法。其中恰好两题四次全对的只有 $\binom{4}{2}=6$ 种，选中两行便没有其他自由度了。这里数的是可能的表，没有假定真实模型生成每种表的机会都一样。

</details>

<details class="check-question"><summary>若只记得共答对了 k 次，怎样算四次全对的上下限？</summary>

要想有尽量多的满分题，就每四个对勾填满一行。最多能填满 $\lfloor k/4\rfloor$ 行。要避开满分题，每行最多先填三个，一共能放十二个。从第十三个起，每多一个就必须填满新的一行，所以下限是 $\max(0,k-12)$。例如十三个对勾最少有一题全对，最多有三题全对。

同样，至少对过一次的题最少有 $\lceil k/4\rceil$ 道，最多有 $\min(k,4)$ 道。点一个格子再看计数，试着找一份能达到其中一个端点的填法。

</details>

若只给一半题目第二次机会，先按[固定名额的实验](/zh-cn/labs/answer-routing#matched-budget)列出候选名单，再对照[交换两题的例子](/zh-cn/models/gpt5-routing#swap-two)。同样多的额外尝试，落在已经答对的题上和落在能纠正的错题上，新增的成功题数会不同。

## 从保存的原答再算一次

打开[展牌答签实验](../labs/card-ballots)，或下载[原始答签包](/labs/card-ballots/card-ballots.zip)。山岬的五个位置依次是“方、方、圆、方、空”，标准答案为“圆”。从五张里取四张共有五种取法；四种会带上那张圆，但没有一种会把圆投成最多票。这解释了为什么仅凭“候选里出现过正确答案”，无法知道多数票实际交对多少题。

解压后打开 `card-ballots` 目录，里面能看到 `cards.json` 和 `run.py`。把下面的代码存成同目录的 `four_answers.py`，用 `python four_answers.py` 运行。空签照占一个作答位置，投票平票时沿用包内的“先出现者优先”。总共有六张牌，每张五种等权取法。这是对已保存记录做无放回枚举，执行时不调用语言模型。

~~~python
import json
from itertools import combinations
from pathlib import Path

from run import aggregate

cards = json.loads(Path("cards.json").read_text(encoding="utf8"))
covered = selected = perfect = groups = 0
for card in cards:
    gold = card["printed_label"]
    for answers in combinations(card["ordered_labels"], 4):
        groups += 1
        covered += gold in answers
        selected += aggregate(answers, "vote") == gold
        perfect += all(answer == gold for answer in answers)
print(groups, covered, selected, perfect)
~~~

打印的四个数是 `30 22 14 0`。30 组中有 22 组出现过正确签，投票只交对 14 组，四张全对的有 0 组。回到 o1 文章时，可以再问一句：报告给我的是“手里有好答案”的机会，还是某个实际选择器交出的成绩？[测试时选答一课](../course/11-reinforcement/test-time-compute)

## 只换平票规则，哪两组会改判？ {#tie-order}

找“雨棚”这张牌。五个位置依次是空、三角、三角、圆、方，标准答案是三角。抽四个位置，不放回，先后仍按登记顺序。现在规定最高票并列时，交出这些并列答案中**最后出现**的那个。试着不运行程序，先算原先交对的 14 组还剩几组。

<details class="check-question"><summary>去掉第二张或第三张时，谁会赢？</summary>

去掉其中任何一张三角，手上都剩空、三角、圆、方。空签占了一次机会，却不给任何答案投票。三个有效答案各一票。选最先出现的就交三角，选最后出现的就交方。这是两种不同的取法，因为去掉的位置不同。

另三种取法都保留两张三角，三角独占最高票。其余五张牌的交对组数也没变，所以最后交对的组数从 14 变为 12。原先至少出现过一个正确答案的 22 组照旧，四张全对的仍是 0 组。

</details>

再换一种抽法。每次抽完把签放回去，下次仍从五个位置里抽，按抽到的顺序读。现在一张签可能出现四次。即便只剩一个正确位置，也有机会四次都抽到它。六张牌的正确位置数依次为 1、2、3、0、1、1。每张牌都有 $5^4=625$ 种有序取法，四签全对的取法一共是 $1^4+2^4+3^4+0^4+1^4+1^4=100$，分母是 $6\times625=3{,}750$。这个数字来自对固定答签的重复抽取，没有新增模型作答。

下载[计分与编号复算包](/labs/answer-units/answer-units.zip)，打开能看到 `labs` 的 `answer-units` 目录，用 Python 标准库运行下面的命令。

~~~bash
python -B -S -X utf8 labs/180-card-ballots/answer_units.py votes --correct 8
~~~

程序会枚举所有 $2^{16}$ 张对错表。输出里 `joint` 的每行依次是至少对过一次的题数、四次全对的题数、对应的表数。去掉 `--correct 8` 后，`totals` 的前三行分别按原顺序不放回、连抽取顺序也区分的不放回、按次放回计算。每行有五列，含义写在 `columns` 里。想知道错票是否集中也会改变结果，可以去[分配四十张错票](./deepseek-r1#forty-wrong)。

在[从百分点回到题数的练习](/zh-cn/labs/research-reporting#_3-从11-11个百分点走回18道题)里，试着给自己的结论补一句“平票改判后，哪几题从对变错，哪几题从错变对”。两边各有一道时，平均分没动，这两道题的读者拿到的答案却都变了。
