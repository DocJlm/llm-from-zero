---
id: lab-controlled-comparisons
title: 用四种条件检查一个比较设计
description: 从同一批题的四格记录开始，手算条件作用和组合差异，切换父材料权重，再运行随机状态演示，给真实研究留下清楚的比较约定。
kind: lab
part: 独立研究实验
hardware: "CPU，四格统计与随机状态练习"
order: 132
prerequisites:
  - id: course-designing-controlled-comparisons
    title: 怎样把对照、消融和随机性放进同一项研究
    link: /zh-cn/course/17-independent-research/designing-controlled-comparisons
related:
  - course-comparing-uncertain-scores
  - course-observing-and-intervening
  - lab-research-question
goals:
  - 从共同题表读出四个条件，而不是混用不同题目的平均分
  - 核对两种权重下的条件差和差中之差
  - 通过真实取数记录区分共享状态与分开状态
  - 为真实研究补齐来源、预算、对照与失败处理
code: labs/118-controlled-comparisons/README.md
sources:
  - title: NIST — Two-level full factorial designs
    url: https://www.itl.nist.gov/div898/handbook/pri/section3/pri3331.htm
    version: 2026-10-20采用范围；本实验表格和数值为本书原创
  - title: NIST — Randomized block designs
    url: https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm
    version: 2026-10-20采用范围；执行块不自动成为独立样本
  - title: Python random
    url: https://docs.python.org/3.13/library/random.html
    version: 采用Random实例与状态消耗；实际结果另存环境身份
---

<script setup>
import RoomStudy from '../../.vitepress/theme/components/RoomStudy.vue'
</script>

# 用四种条件检查一个比较设计

这一回，你要检查的不是“哪个模型最好”，而是一个差值究竟由什么比较产生。同一份八题表有四种条件：A改变资料数量，B改变依据要求。先把每一道题对应起来，再计算两项改动在不同背景下的作用。

表中32个0/1值由本书为教学构造，没有模型实测。程序实际执行的是精确算术和标准库随机取数；第 8 节另用一份新题表演示真实生成与判分。

## 1 打开练习包，先分清两份输入

下载[Lab118完整练习包](/labs/118-controlled-comparisons/controlled-comparisons-v1.zip)，解压后保留`labs`目录结构，从解压根目录打开终端。已有项目仓库的读者可直接使用相同路径。Python3.12或更新版本即可，无需额外安装包。

先打开`labs/118-controlled-comparisons/author-table-v1.json`。questions列出题目和父材料，cells列出A/B组合以及按题ID保存的分数。第一位是A，第二位是B；00、10、01、11不是四份互不相干的题单。

再打开`study-design-v1.json`。它保留真正模型比较的目标、共同条件、主要对比、执行记录、失败与确认规则。模型、来源划分、题数等等待填写，状态明确为未执行。不能把作者表中的分数当成这份设计的结果。

也可单独取得[作者题表](/labs/118-controlled-comparisons/author-table-v1.json)、[研究设计模板](/labs/118-controlled-comparisons/study-design-v1.json)和[文件校验值](/labs/118-controlled-comparisons/SHA256SUMS.txt)。校验值用于确认文件身份，不证明研究结论。

## 2 在运行前，先写下你预期得到的数

八题等权时，四种条件的成功数是4、5、5、7，均值分别为1/2、5/8、5/8、7/8。

| 要问的变化 | 使用哪两个或哪四个格子 | 手算结果 |
| --- | --- | --- |
| B为0时，改变A | 10减00 | 1/8 |
| B为1时，改变A | 11减01 | 1/4 |
| 两种B背景等权时，A平均作用 | 上面两项取平均 | 3/16 |
| A的作用随B改变了多少 | 第二项减第一项 | 1/8 |
| 两项都启用，比都不启用提高多少 | 11减00 | 3/8 |
| 从11分别删A、删B的下降相加 | 11减01，再加11减10 | 1/2 |

最后两项不同，差额为1/8。把两个“从完整系统拿掉一项”的下降相加，不天然得到整体增益。

逐题差中之差只有Q6为1，其余为0。P1/P2/P3分别有2/2/4题；改为父材料等权，Q6的权重由1/8变成1/12，组合差异也成为1/12。先说明你要平均的是题还是父材料，再选择口径。

还有一种不改模型的对照。按[词形与随机标签的对应办法](/zh-cn/papers/probe-controls#fixed-type-label)换掉预测目标，固定词表、训练轮数和划分。若预测器在随机标签上也能拿高分，先检查有多少测试词形在训练中出现过，再解释它学到了什么。

## 3 运行一次，保留输入和程序原件

在根目录执行下面的命令，输出目录必须尚不存在：

~~~powershell
python -X utf8 labs/118-controlled-comparisons/compare_v1.py --input labs/118-controlled-comparisons/author-table-v1.json --output labs/118-controlled-comparisons/results/my-comparison
~~~

打开新目录中的`report.json`。question与parent保存两种权重下的结果；rng保存随机状态演示；runtime和source记录执行环境、输入摘要和脚本摘要。相邻的`input.json`与`compare_v1.py`是本次采用的原件副本。

程序不会替你填写真实研究的模型身份，也不会向模型发送请求。不要将命令运行时间写成模型吞吐或成本。

## 4 顺着后段三数，检查状态如何被推进

在rng中找到shared_two_draws和shared_three_draws。它们都从种子0开始，但前段分别取2次、3次，再取后段三数。后段的第一项分别为0.420571580830845与0.25891675029296335。

种子相同，进入后段时的状态却不同，因为第二条路径提前多取了一次。这足以说明“两个程序使用同一个seed”不保证后续用途对应。

再比较separate_two_draws和separate_three_draws：前段使用自己的种子0实例，后段使用另一个种子1实例；前段取数次数改变，后段三数保持相同。这证明本例的两个用途没有共用可变状态，并不证明生成数据在统计意义上独立。

完整小数保存在报告里。[课程中的结果互动](/zh-cn/course/17-independent-research/designing-controlled-comparisons)可以切换这些记录；页面不重新取随机数，不把这些值当成模型参数或训练成绩。

## 5 改一份副本，观察哪种问题会阻止比较

将作者题表另存为自己的文件，先只改变记录顺序。按ID对齐的程序应得到相同差值，而不是把第六行误认为Q6。

然后在另一个副本中删去11条件，或只在一个条件中删去Q6。程序会拒绝完整汇总，不会替缺失条件补上“预计无交互”的值。若把一个分数改为null，它也不会自动按失败记0。

最后恢复完整输入，只调整P3中某个题的作者分数，再重新手算与运行，使用新的结果目录。变化后的结果仍属于你的构造例子，不能改称模型能力。

真实研究若出现超时、未执行或解析失败，需要独立保存原因和预先声明的分析口径。这个练习程序的拒绝规则只是防止不完整教材输入伪装成完整四格，不是所有缺失数据的通用处理方法。

### 一整组没留下来，还能把交互量限制到什么范围？ {#missing-reader}

下载[缺格复算补充包](/labs/missing-condition/missing-condition.zip)，单独解压到新目录。进入能看到 `labs` 的那一层。已有仓库的读者也可直接在仓库根目录运行。使用 Python 3.12 或更新版本的标准库即可。原包用于检查真实缺格会不会被拒绝，补充包另建假想的完整副本，保留输入文件原样。

打开[课堂上的八个按钮](/zh-cn/course/17-independent-research/designing-controlled-comparisons#missing-condition)，选 11，对比“六题甲”和“六题乙”。再在终端用下面这条命令复算。

~~~powershell
python -B -X utf8 labs/118-controlled-comparisons/missing_cell.py --hide 11 --example 11001111 --example 11111100
~~~

按 Q1 到 Q8 的顺序把页面上的一串数字抄在 `--example` 后面，保留开头的零。可以重复这个选项比较多种填法。程序每次都把遮住的整列换掉，其余三列固定。

1. 在 `examples` 里找到对应数字串。读 `question` 和 `parent` 各自的 `mean` 与 `interaction`，前者是这组的均值，后者要用到四组。两份答卷按题等权都得到零交互，按材料等权分别为 −1/6 和 0。
2. 再看最外层的 `question` 与 `parent`。这里把八位答案的 256 种可能全部列入计数。每种算法的 `counts` 中各项之和都应为 256。键是交互量，值是得到该交互量的填法数。
3. 把遮住的组换成 01，试试两个极端。

~~~powershell
python -B -X utf8 labs/118-controlled-comparisons/missing_cell.py --hide 01 --example 00000000 --example 11111111
~~~

这次 01 的均值前面是减号。按题等权，从全失败改为全成功时，交互量从 3/4 降到 −1/4。按材料等权则从 2/3 降到 −1/3。两个值都恰好减少 1。可对照 `maximum` 和 `minimum`，再打开包内 `labs/118-controlled-comparisons/MISSING_CELL.md` 检查推导。

把这些假想结果写进独立的练习记录。真实研究仍须留下哪一组缺失、缺失原因和原来的分析约定。即便某种填法对应的柱子最高，也不能替它补一条实测记录。

## 6 把真实研究设计补到能够执行

打开 `study-design-v1.json`，在取得真实模型结果之前，补齐这些决定：

| 内容 | 需要留下的具体信息 |
| --- | --- |
| 对象与材料 | 模型/分词器身份、来源快照、父材料划分、固定题ID |
| 因素与实际输入 | 两段/四段来自哪里、依据要求的准确文本、共同上限与实际长度、截断规则 |
| 指标与主要对比 | 同一评分尺、题或父材料权重、条件差/平均差/组合差异中哪项是主要目标 |
| 重复与排程 | 生成次数、共同执行块、实际顺序、会话/缓存/重试约定 |
| 测量检查 | 固定存档答案的同一性对照、关键错误的评分辨别力、需要时的无关资料对照 |
| 确认与失败 | 开发/确认的来源隔离、停止条件、超时和未运行的不同处理、修改记录 |

固定检查点下，Q题、每条件生成G次，计划有4QG条回答记录。它们仍共享模型和题目来源。

模板中的训练扩展是另一个问题：只有A/B成为真正训练因素后，4条件各3次训练、每模型8题各2次生成，才对应12次训练与192条评测。当前提示比较无需四组重训；共同预训练起点也没有因适配重复就变成多个独立预训练来源。

把你写的“其余不变”拿到[程序能检查的回答](/zh-cn/models/tulu-post-training#a-checkable-reward)里试一遍。同一批输出可以不重新生成，只换评分规则。读[三份答卷和四个分数](/zh-cn/papers/tulu-3#four-scores)时，先圈出答案没变、仅计分变化的两列。这个差值可以解释评分规则的影响，不能拿来估计再训练一次的收益。

## 7 交付一份别人能核对的比较

提交你的研究约定、计划条件表、实际记录、评分依据、原始失败、结果文件及采用的代码身份。报告先给四格原始结果，再给所声明的差值；注明哪些只是构造检查、哪些是实际运行、哪些仍未知。

这个练习已保存八项标准库检查、一次作者表与随机状态CLI，以及一次已有结果拒绝记录。模板中的训练扩展仍未执行。下一节给出一次独立的固定模型实验，读者可以逐题复核。

CPU用于本练习的算术与状态理解。将来使用单GPU或多GPU时，应另行记录模型、精度、批量、数据、调度和恢复安排。设备数量不能修复不一致的评分或来源泄漏；完整训练与资源方案继续接入后续综合项目。

## 8 两格都答对一题，答对的是同一道吗 {#room-switch}

B 校区周三有摄影课。表里写着“摄影、314、807”，前一个数是教室号，后一个数是材料柜号。问教室在哪，回答 `314` 就够了。现在老师又让你在第二行写上依据段号。只交 `314`，哪一项应该得分？

下面换用一份新题表。固定 Qwen3-0.6B 的同一份量化权重，给每题六种输入。00 和 10 只要编号，分别给两段和四段。01 和 11 在各自的末尾改成还要依据。X0 和 X1 把新增两段的校区换成 Z，和相应的四段输入一样长。十二道确认题的答案都在头两段里，每种输入只生成一次。开发表另有两题，不计入这里。

选 Q01，依次点 01、11。再选 Q03，按相同顺序查看。绿色加粗的那行是答案所在的原资料。首行得分要求正常交付、首行恰好写对三位编号。整份得分还要满足整条指令。触顶的回答两项都记零。

<RoomStudy mode="answer" />

| 条件 | 正常交付 | 首行答对 | 整份合格 |
| --- | ---: | ---: | ---: |
| 00 | 12 | 9 | 9 |
| 10 | 12 | 3 | 3 |
| 01 | 9 | 1 | 0 |
| 11 | 4 | 1 | 0 |
| X0 | 12 | 4 | 4 |
| X1 | 5 | 0 | 0 |

每格都除以 12。先算多两段带来的变化。只要编号时，从 9 题降到 3 题。还要依据时，两边都只答对 1 题。用后一个变化减去前一个，得到 $(1-1-3+9)/12=1/2$。事前关注的是这个差下降至少 1/6，本次方向相反。仔细看最后一列，要求依据的三种输入里，没有一份完整合格。

六张表各自的题内平均差依次是 1、0、1/2、1、0、2/3。先让每张表内部的题平分权重，再把六个数相加除以六，得到 19/36。等长对照里，10 减 X0 为 −1/12，11 减 X1 为 1/12。只换两个校区标记也可能改变答案。不能从这次结果断定是哪种内部机制起作用。

下载[教室查号离线包](/labs/room-study/room-study.zip)，解压后在能看见 `labs` 与 `research` 的目录用 Python 3.13 运行。只读取证据，无需模型权重。

~~~powershell
python -B labs/118-controlled-comparisons/room-study/replay.py
~~~

找到标星的零分，再去[检查触顶的影响](/zh-cn/labs/failure-evidence#room-limits)。本次运行前保存了题表与条件，开发轮后修订过进入确认轮的检查，详见[原件与时间窗](/zh-cn/labs/research-records#room-time)。

<details class="check-question"><summary>两段和四段各答对一题，能把两题直接抵消吗？</summary>

计算净差时可以，两边同为 1/12。检查哪些题发生变化时要保留配对。Q03 从对变错，Q01 从错变对。只给两列平均数，读者看不到这两个方向。

</details>

<details class="check-question"><summary>为什么增加两段后，主对比为正，答对的题却没有变多？</summary>

不要求依据时，多两段带来 −6/12。要求依据时，这个差为 0。两者相减得到 +6/12。正号只说后一个差更大，四段加依据依然只答对一题。

</details>

<details class="check-question"><summary>把每张表的权重设成相同，Q01 和 Q12 谁更重？</summary>

Q01 独占 P1，权重 1/6。Q12 和另两题共享 P6，权重 1/18。同样一次变化，Q01 对表等权结果的贡献是 Q12 的三倍。

</details>
