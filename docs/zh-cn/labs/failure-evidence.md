---
id: lab-failure-evidence
title: 给没有达到预期的实验写证据笔记
description: 复查三份历史记录，用五个基础算例和六个临界算例区分零差异检验与等效检验，检查区间水平和端点精度。
kind: lab
part: 独立研究实验
hardware: "CPU，检验、等效区间与历史证据练习"
order: 133
prerequisites:
  - id: course-learning-from-failed-experiments
    title: 实验没有达到预期，下一步查什么
    link: /zh-cn/course/17-independent-research/learning-from-failed-experiments
related:
  - course-designing-controlled-comparisons
  - course-comparing-uncertain-scores
  - lab-controlled-comparisons
goals:
  - 将存档观察、作者解释和没有证明的结论分开记录
  - 手算两种区间，解释四种检验组合和相反方向
  - 保存输入与程序身份，不覆盖原失败或结果
  - 为下一项检查写出不同结果分支
code: labs/119-failure-evidence/README.md
sources:
  - title: Qwen3-0.6B 的固定 GGUF 文件
    url: https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a
    version: 本实验采用该提交的 Q8_0 文件与内置分词器，核过本地权重字节与发布许可
  - title: llama.cpp 服务器的生成参数与停止原因
    url: https://github.com/ggml-org/llama.cpp/blob/b12383/tools/server/README.md
    version: b12383 的 completion 接口，实查 n_predict、stop_type、预测词元与提示计数
  - title: Lakens — Equivalence Tests
    url: https://pure.tue.nl/ws/portalfiles/portal/80918653/lakeequi2017.pdf
    version: 2017；采用双单侧等效检验的逻辑，当前程序使用已知标准误的正态教学模型
  - title: Python statistics — NormalDist
    url: https://docs.python.org/3.13/library/statistics.html#statistics.NormalDist
    version: 3.13分支文档；只采用分布与分位函数定义，不自动判断真实数据假设
  - title: 本书历史案例定位
    url: https://github.com/DocJlm/llm-from-zero/blob/main/labs/119-failure-evidence/archived-cases-v1.json
    version: 三份旧观察、六项原件身份；没有重跑历史模型实验
---

<script setup>
import RoomStudy from '../../.vitepress/theme/components/RoomStudy.vue'
import RoomBudgetReader from '../../.vitepress/theme/components/RoomBudgetReader.vue'
</script>

# 给没有达到预期的实验写证据笔记

这次练习从一句“没提升”开始，把它展开成别人可以核对的记录。先看程序究竟做到了哪一步，再看测量是否有辨别力；如果比较已经成立，才讨论证据精度与效应幅度。

练习包把两种材料分开：以前真实保存的案例，以及作者给定假设下的算术情形。后者不是对前者做统计分析，也不是五次模型训练。

## 1 下载后，先辨认三类文件

下载[Lab119 区间练习包第二版](/labs/failure-intervals/failure-intervals.zip)。解压到新目录，进入能看到 `labs` 的那一层再打开终端。仓库读者可用相同路径。Python 3.12 或更高版本即可，只用标准库。

需要追溯初版报告时，可另看[初版存档](/labs/119-failure-evidence/failure-evidence-v1.zip)。初版终端把两个字段固定写为 `interval_95` 和 `interval_90`，只适用于 α = 0.05。报告中的区间水平随输入正确变化。第二版沿用已核对的计算函数，改用检验名称区分两个区间。下文命令均用新入口。

打开`labs/119-failure-evidence/archived-cases-v1.json`，它列出PPO保存入口、DPO输入身份、LoRA零增量弱检查三个案例。每项有原件路径、字节数、SHA、观察、作者解释、建议检查与未证明的事。旧原件保存在完整仓库，练习包不包含旧checkpoint或上游源码。

`normal-scenarios-v1.json` 给定五组差值估计与已知标准误。`boundary-scenarios-v2.json` 另给六组靠近临界位置的输入。`failure-notebook-template.md` 是供你填写的研究笔记，不能把算例的标签直接复制成自己研究的结论。

还可单独下载[历史案例索引](/labs/119-failure-evidence/archived-cases-v1.json)、[五组假设输入](/labs/119-failure-evidence/normal-scenarios-v1.json)、[笔记模板文本](/labs/119-failure-evidence/failure-notebook-template.txt)、[初版校验值](/labs/119-failure-evidence/SHA256SUMS.txt)和[第二版校验值](/labs/failure-intervals/SHA256SUMS.txt)。摘要只确认文件身份。

## 2 给历史案例补一句“还不能证明什么”

先遮住作者解释，只读 `observed` 字段。PPO 案例里，Python 在保存路径身份检查中报错，外层终端却显示 0。你需要分别记录这两个层级的状态，不能让后者抹去前者，也不能因此否定已经完成的数值检查。

翻到第一例的 `evidence`，你会看到存档笔记的摘要以 `bac69d4ec693` 开头。读者副本把目录里的用户名换成等长的下划线，摘要变成了 `4ca1c395241d` 开头。两份笔记的字节数相同，单凭大小会认错版本。拿到仓库后，可以按[文件核对说明](https://github.com/DocJlm/llm-from-zero/blob/main/README.md)查这份笔记，再读异常行和终端退出状态。

DPO案例只改变内存fixture中的标签，旧身份却没变。这是身份函数的静态回归证据，不是坏标签训练的成绩。LoRA案例中，零B让增量消失，两个故意错误参考仍通过；非零B则将它们区分出来。上游实现没有因此被改坏。

对每个案例各写一句未支持的结论，再与not_proved对照。[课程中的存档查看器](/zh-cn/course/17-independent-research/learning-from-failed-experiments)将观察、解释和检查路径分开显示。这里无需重新执行已经完成的历史检查。

## 3 在运行前，手算一个窄区间

本例假定一个事先指定的差值估计服从正态位置模型，标准误s已知。它由作者给定，不是从这五个情形估计。取α=0.05，预定等效边界为(−0.2,0.2)。

当估计为0、s为0.05时，双侧零差异检验的95%区间约为[−0.0980,0.0980]。它包含零，因而未拒绝零差异。TOST对应的90%区间约为[−0.0822,0.0822]，完全在边界内，所以在这些假设下支持范围内等效。

两种检验使用不同区间，但各自的α都是0.05。前者问是否偏离零，后者要求两个单侧约束都成立；不能将区间水平的差别理解为随意放松同一道检验。

再把s改成0.2，保持估计为0。你会得到更宽的两个区间；这时既没有拒绝零差异，也没有支持等效。点估计相同，不代表证据精度相同。

## 4 执行条件算术，检查保存身份

从解压根目录运行，输出目录必须尚不存在：

~~~powershell
python -X utf8 labs/119-failure-evidence/interpret_v2.py --input labs/119-failure-evidence/normal-scenarios-v1.json --output labs/119-failure-evidence/results/my-interpretation-v2
~~~

输出里的 `input.json` 是原始输入，`interpret_v1.py` 和 `interpret_v2.py` 分别是计算程序和显示入口的副本。`report.json` 保存两个单侧 p 值、区间、判断、环境和来源摘要。`summary.json` 另存终端摘要和完整报告的 SHA256。里面的 `zero_difference` 与 `equivalence` 各自列出区间水平 `interval_level`、端点 `interval` 和是否拒绝相应原假设的 `reject`。

本次程序只执行给定假设下的计算。`observations_collected`、`model_executed`与`archived_experiments_rerun`均为false，不能把命令耗时写成模型吞吐，或把输出文件当成新收集的数据。

代码用分位函数求临界值，用erfc直接计算尾概率。接近临界位置的64个局部浮点间距内，对应判断留null并提示精度复核。这是数值保护；它没有改变科学门槛，也不能通过四位小数的显示值作决定。

## 5 比较五种情形，保留方向

| 给定估计与已知s | 零差异检验 | 所设范围内等效 | 读结果时还要看 |
| --- | --- | --- | --- |
| 0，0.2 | 未拒绝 | 尚不支持 | 区间很宽，证据不足以区分小差异与较大差异 |
| 0，0.05 | 未拒绝 | 支持 | 小范围内等效不等于差异恰好为零 |
| 0.1，0.03 | 拒绝 | 支持 | 非零正差仍可小到落在预定范围 |
| 0.4，0.05 | 拒绝 | 尚不支持 | 当前假设下为正方向 |
| −0.4，0.05 | 拒绝 | 尚不支持 | 当前假设下为负方向 |

最后两行的布尔标签相同，方向相反。看见“拒绝零差异”不能直接写成“新方法更好”。单位、方向、适用条件和资源约束都还需要解释。

想观察变化时，另存一份输入，只改变某个作者给定的数，先预言结果再运行到新的目录。新的值仍然是你的假设算例。真实数据中未知方差、配对/分组、非正态、重复选择或可选停止，需要相应的方法；当前程序不会判断这些条件是否满足。

### 不要只抄显示出来的四位小数 {#rounding-reader}

先下载[第二版练习包](/labs/failure-intervals/failure-intervals.zip)，按第 1 节解压。打开[课堂里的区间图](/zh-cn/course/17-independent-research/learning-from-failed-experiments#rounded-endpoints)，记下正向甲、乙两行在 α = 0.05 时的判断。再执行下面的命令。

~~~powershell
python -B -X utf8 labs/119-failure-evidence/interpret_v2.py --input labs/119-failure-evidence/boundary-scenarios-v2.json --output edge
~~~

在 `edge/summary.json` 中找 `inside` 和 `outside`，对照 `equivalence.interval` 的第二个数。前者略低于 0.2，后者略高于 0.2。再去 `edge/report.json` 查看两行的 `equivalence_test.p_max`，约为 0.04999728 和 0.05000141。只有第一行的较大 p 值也小于 0.05，和读区间得到的判断一致。

最后两行考的是数值精度。先找 `equivalence_guard`，只有等效判断是 `null`。再找 `zero_guard`，这次只有零差异判断是 `null`。留空表示该项需复核，不能把它当作 `false`。

想核对区间标题时，另存 `normal-scenarios-v1.json` 为当前目录下的 `my-input.json`，只把 `"alpha": 0.05` 改成 `"alpha": 0.1`。

~~~powershell
python -B -X utf8 labs/119-failure-evidence/interpret_v2.py --input my-input.json --output changed-level
~~~

零差异区间的水平应是 0.9，等效区间的水平应是 0.8。两项检验的 α 都是 0.1。回到网页选相同的假设和 α，逐一核对端点。这里更改的是教学输入，真实研究沿用事前选定的检验和门槛。

## 6 填写一项能区分解释的检查

在笔记模板里，先写下现在最窄的观察，例如“保存入口失败，但之前的数值比较完成”，而不是“整项方法无效”。给观察绑定文件身份，再列候选解释。

接着为下一项检查写两个结果分支。若怀疑测量没有辨别力，就安排一个应能触发被检差异的输入：若仍然区分不开，需要先查评分或实现；若可以区分，再讨论原任务条件是否缺少该差异。不能仅写“多跑几次”而不说明怎样改变判断。

最后记录修改会影响哪些旧证据。修路径入口、修实际算法、改测量口径、改研究问题，对旧结果的影响不同。保留原失败和原输出，在新目录保存修复后的记录，才看得见到底改了什么。

只看失败总数，区分不了程序确实写错和测试另有要求。用[修复后仍未得分的例子](/zh-cn/models/claude-repairs#remote-image)列出两个解释，再读[测试额外查了什么](/zh-cn/papers/swe-test-scope#zero)。设计一条最小检查，让两种解释对同一次运行给出不同预测。若两边都预测失败，这次检查就很难帮你做选择。

## 7 交付你的有限结论

提交填写的笔记、输入副本、结果与程序身份，说明哪些是存档观察、哪些是条件算术、哪些是作者解释。结论应写明尚未排除的解释和下一项检查的结果分支。

初版的八项标准库检查与保存报告仍可追溯。第二版展示 11 个教学情形在三个 α 水平下的 33 组计算。没有从历史案例估计标准误，也没有重新训练 PPO、DPO 或 LoRA。

CPU足够完成这份练习。将来的真实研究是否需要单GPU或多GPU，要由具体问题、数据与模型决定。本Lab不下载权重、不安装训练环境、不发起收费任务；完整研究与资源安排继续进入后续综合项目。

## 8 把十一处触顶当作未知 {#room-limits}

同一题，模型给了两行文字，里面出现了正确的 539。你敢把“首行答对”涂成 1 吗？回到[教室查号原回答](/zh-cn/labs/controlled-comparisons#room-switch)，选 Q11 的 11 格。它正常结束，却把整行表抄了一遍。再看 Q05 的 11 格，连表也没抄完。这两条的首行都得零分，失败的原因却有区别。

[教室查号离线包](/labs/room-study/room-study.zip)里，72 条确认请求中 18 条达到 48 个输出词元的上限。原先约定的端到端得分已经确定。另问一个假设问题，若未交付位置的最终对错都未知，允许各自取 0 或 1，差中之差能到哪里？

先把七条 X1 放在一边。主对比只用四格，00 和 10 没有触顶。01 有三处，11 有八处。设两边各有 $u$ 和 $v$ 处被假定为正确。因为 01 前面是减号，11 前面是加号，新值就是 $(6-u+v)/12$。试着先把它压到最低，再拉到最高。

<RoomStudy mode="bounds" />

最低是 3/12，最高是 14/12。上下端点都有具体填法，枚举 $2^{11}=2048$ 种也会得到同样的极值。这个范围描述你给空位多少自由，不能读成“有 95% 的把握”。它也没有预测把生成上限增加一倍会发生什么。要检查每个位置，按[原件核查步骤](/zh-cn/labs/research-records#room-time)重算并查看星号。

**写下一项能改变判断的检查。** 另选一批活动表，预先约定两个生成上限，固定题目、提示和评分。若短预算触顶的题在长预算下能结束且编号与依据都合格，就找到了预算影响交付的实例。若能结束却仍抄表，单靠放宽上限还不够。保留两边正常答错的题，才能看到改善有没有代价。下节用 24 道新题做这项检查。

<details class="check-question"><summary>为什么 7/6 没有违反正确率最多为 1 的限制？</summary>

每个正确率都在 0 到 1 之间。这里计算两个差，每个差都可以从 −1 到 1。假设 11 格多对八题，01 格没有多对，两个差分别为 8/12 和 −6/12，相减就是 14/12。

</details>

<details class="check-question"><summary>Q05-11 的半截回答写过 481，可以补给它一分吗？</summary>

不能。它抄出了第一行表格，又在第二行达到上限。原规则要求正常结束，而且首行只能写正确的三位数字。这两项它都不满足。

</details>

<details class="check-question"><summary>把 X1 的七次触顶都改作答对，主对比会移动多少？</summary>

主对比的四个系数只乘 00、10、01、11，移动量为零。另报的 11 减 X1 则会下降 7/12。要先找出正在回答哪一个问题。

</details>

## 9 多给 80 个词元，哪几题从截断变成答对？ {#paired-output-budgets}

N02 问的是周二版画课的材料柜号。正确回答应是两行，第一行 `346`，第二行 `2`。先看短档的最后一行，末尾只有 `34`。多给 80 个词元，你预期它会补上哪个数字？补上以后，这份回答能得几分？

<RoomBudgetReader />

长档补上了 `6`，随后正常结束。服务计入的输出长度从 48 增到 50，两个新增词元包括结束标记。现在从头读一遍。第一行是它抄的周一活动，`346` 在第二行的表格末尾。按事先定好的规则，首行和整份都得零分。

再选 N09。两份第一行都是 `329`，与教室号相符。第二行都是 `258`，这是另一间教室的号码。题目需要的是第 `1` 段。两份回答都在第 8 个词元正常结束。即使上限设成 128，这题也只用了 8 个。

**把两次回答配回同一道题。** 这批有 12 张新的活动表，每张问两题，一题查教室、一题查材料柜，每题都要给出依据段号。采集前固定全部输入和评分。每张表的一题先跑 48 档，另一题先跑 128 档。同题两次发给同一个模型的输入词元完全相同。这个比较里改变的是**最多可以生成多少个词元**，实际长度还取决于何时结束。

| 24 道新题 | 上限 48 | 上限 128 |
| --- | ---: | ---: |
| 正常交付 | 7 | 24 |
| 首行编号正确 | 1 | 1 |
| 整份合格 | 0 | 0 |

17 道短档触顶题在长档都正常交付，**其中整份合格的有 0/17**。若问全部题的交付比例提高多少，分母换成 24，结果是 $17/24$，约 70.8 个百分点。再查整份得分，从错变对有 0 题，从对变错也有 0 题。这两个逐题计数才能说明两档的零净差里有没有方向相反的变化。

<details class="check-question"><summary>N02 的输出从 48 变成 50，为什么只多用两个词元？</summary>

上限增加的是可用空间。短回答的 48 个输出词元与长回答的前 48 个逐项相同，长回答接着补完柜号并生成结束标记。模型一结束，余下的预算就用不到了。全批短档实际用了 862 个输出词元，长档用了 1239 个，合计多用 377 个。

</details>

[下载两档预算实验包](/labs/room-budgets/room-budgets.zip)。解压，在能看到 `labs` 和 `research` 的目录运行下面的命令。程序用 Python 标准库核查已保存的响应，取回 N02 的两段完整文本。把 `N02` 换成其他题号即可复算；要看总数，去掉 `--question N02`。

~~~shell
python -B -X utf8 labs/119-failure-evidence/output-budget/inspect_pairs.py --question N02
~~~

提交一条自己的失败笔记。选一个题号，写下所问字段、出处、两次停止原因和得分，再指出回答中支持判断的那一行。原始响应在 `research/reading/room-budget-20261212/attempts`。文件名前两位是执行次序，后缀里的 48 和 128 是当次上限。
