---
id: lab-evidence-reading
title: 把一句话连回它实际采用的证据
description: 完成七条原文阅读记录，手算速度分母、验证点差和定义反例，再与有限算术报告核对。
kind: lab
part: 独立研究实验
order: 130
prerequisites:
  - id: course-reading-research-evidence
    title: 从一句结论找到它真正的依据
    link: /zh-cn/course/17-independent-research/reading-research-evidence
  - id: course-python-install-environments
    title: 安装 Python、运行文件与隔离依赖
    link: /zh-cn/course/02-computer-python/python-install-environments
related:
  - lab-research-question
  - course-lora-low-rank-updates
hardware: 人工原文阅读与Python标准库算术；无需GPU，不运行模型
code: labs/116-evidence-reading/README.md
sources:
  - title: LoRA 原始论文
    url: https://arxiv.org/abs/2106.09685v2
    version: v2；采用p4—5、表5/15与附录G的指定位置
  - title: Microsoft loralib Linear
    url: https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py
    version: 固定版本的相关语句。第 8 节另附有限 CPU 记录，与论文当年的实现分开
  - title: Improving Reproducibility in Machine Learning Research
    url: https://jmlr.org/papers/v22/20-303.html
    version: JMLR2021；采用p12—13图5、讨论与限制
---

<script setup>
import AdapterReload from '../../.vitepress/theme/components/AdapterReload.vue'
</script>

# 把一句话连回它实际采用的证据

“任务增量只有约35MB，所以不需要基座”“吞吐从32.5变成43.1，就是增加25%”“三个网页都这样说，就是三次独立验证”。这些句子各自跳过了一步。练习的重点，是找出跳过了什么，并把条件写回结论。

这里的待核句由本书为教学改写，并非原作者逐字引文。你的主要产物是人工阅读记录；Python只负责几项可复算的算术，不给论文或你的理解自动打分。

## 1 准备原件入口和记录模板

下载[Lab116完整练习包](/labs/116-evidence-reading/evidence-reading-v1.zip)，解压后保持`labs`目录结构。已经有仓库的读者可直接使用相同路径。

在`labs/116-evidence-reading/`中打开`reading-task-v1.json`。它列出七句待核目标、固定原件入口、页码或行号、阅读时需要追问的问题。原论文和第三方源码没有打包；请沿官方入口打开指定版本，不能随手用另一个版本替换。

把`my-reading-template.md`复制为自己的文件，例如`my-reading.md`。模板上的位置只是提示，初始状态都是未读、尚未判断。也可以单独下载[任务与来源](/labs/116-evidence-reading/reading-task-v1.json)、[空白记录模板（文本版）](/labs/116-evidence-reading/my-reading-template.txt)与[文件校验值](/labs/116-evidence-reading/SHA256SUMS.txt)。

做算术时需要Python 3.12或更新版本，仅使用标准库。阅读本身不需要安装模型框架或下载模型权重。

## 2 先独立完成七条阅读记录

每条记录分开写来源版本、实际读过的位置、原文观察、自己的计算或推断、判断与理由、未知项、改写结论。不要先打开参考答案再把内容记成自己已经读过。

| 目标 | 找到位置以后，还要核什么 |
| --- | --- |
| C1：小增量能否独立运行 | 脚注4中的基座需求；训练参数、任务文件、运行对象是否混在一起 |
| C2：速度变了多少 | 脚注5的两数、共同条件；吞吐与固定工作量用时的分母 |
| C3：是否逐项占优 | 表5的两行点值，表15的参数预算；rank是否同时变化 |
| C4：代码怎样初始化 | 论文、该commit的注释与实际语句分别写了什么 |
| C5：是否一定没有额外延迟 | 预先合并、未合并分支和实际计时之间还缺什么 |
| C6：附录等式是否符合定义 | 原第23—24页图，而非只看PDF抽取文字；定义与印刷末式 |
| C7：清单是否已证明有效 | 图5的分组、正文对协变量和因果结论的限制 |

“我还没有取得相应分析程序”是一条有用记录。它明确下一步缺什么，比猜测作者实际运行过程更可靠。只读本练习指定位置时，就写这个范围，不记成整篇通读。

## 3 先在纸上算三个问题

第一项使用作者报告的32.5与43.1。吞吐相对增加为106/325，约32.62%；固定工作量、只计逆吞吐时间时，用时相对减少为106/431，约24.59%。说明第二种算法额外假设了什么，而不是只交两个百分比。

第二项取GPT-3 175B在表5中的两个条件：Q/V r4与四矩阵r2。WikiSQL验证准确率均为73.7%；MultiNLI分别为91.3%、91.7%，这一列在表15标为MNLI-m。后者减前者，点差是0和0.4个百分点。这里没有计算显著性，也没有得到其他模型或广泛任务上的排名。

第三项使用本书构造的二维例子。相同的两组单位方向给S=2、D²=0；定义S/p给1，印刷末式(1−D²)/p给1/2。彼此正交时S=0、D²=2，两者分别为0与−1/2。这个反例定位的是指定等式；分析代码是否使用了这个式子仍需另查。

## 4 保存一次真实算术报告

在解压根目录或仓库根目录执行，输出目录必须是尚不存在的新路径：

~~~powershell
python -X utf8 labs/116-evidence-reading/check_arithmetic_v1.py --input labs/116-evidence-reading/numeric-inputs-v1.json --output labs/116-evidence-reading/results/my-arithmetic
~~~

新目录保留输入原字节、运行程序副本和`report.json`。在报告中核对`rates`的两个精确分数、`table5_second_minus_first_percentage_points`的0与2/5，以及`formula_cases`的两个反例。2/5个百分点就是0.4个百分点，不是相对增加0.4%。

`input_sha256`帮助你确认是哪份输入；它不会核实原论文是否真的写过这些数字。程序也没有自动听读PDF、执行LoRA或测量吞吐。输入文件已经分别标出“作者报告数字的转录”和“本书构造例子”。

再次使用同一个输出目录会被拒绝，原报告保留。下一次运行请换目录名。包内保存的`results/reference-v1/arithmetic/report.json`是作者的有限算术参考，你自己的运行应生成另一份报告。

### 给原练习加一个不同的反例

在解压根目录打开终端，运行下面一条命令。它直接调用练习包里的计算函数，不会改动原表。

~~~powershell
python -B -X utf8 -c "import sys, json; sys.path.insert(0, 'labs/116-evidence-reading'); from check_arithmetic_v1 import formula_comparison; print(json.dumps(formula_comparison(2, '18/25')))"
~~~

这里的 `18/25` 是 **两个奇异值的平方和**。在[斜交方向的手算](/zh-cn/course/17-independent-research/reading-research-evidence#tilted-bases)中，两个奇异值各是 0.6。请核对 `from_definition` 与 `derived_expression` 都为 `9/25`，而 `printed_expression` 为 `-7/50`。再把维数与平方和一起改为 `1` 和 `'9/25'`，这回三项都是 `9/25`。

把两次结果写进 C6 的“我的计算或推断”，同时保留 v2 第 23、24 页原式的位置。写“我用两组构造方向代入了公式”就很具体。要进一步判断作者图表用了哪条式子，还得查那次分析的程序和输入。

## 5 对照参考判断时检查理由

完成自己的七条记录后，再打开`reference-judgments-v1.json`。参考判断由作者阅读指定来源后撰写，不能当作程序重新查证了原件。对照时看你的理由有没有覆盖同样的条件、版本与未知项，不必照抄表述。

比如，C4可以准确写“这个commit的Linear对A调用kaiming_uniform_、对B调用zeros_”。再往前一步断言“论文当年的训练一定用了该实现”，就超出了这份后续代码快照提供的证据。

若你与参考判断不同，先把双方具体引用位置并列。可能是版本不同，也可能是一方扩大了主张，或漏读了脚注。发现本书错误时也保留同样可回查的记录，不以“参考答案如此”作为最后理由。

可以把模板换到[代码测试和文件交付](/zh-cn/models/seed-2x-agents#_5-代码测试、文件产物与整项任务)上。把“程序通过测试”和“交付的文件满足要求”各占一行。再读[程序、尝试与评分项的区别](/zh-cn/papers/seed-2x-evidence#_4-将程序、尝试与评分项分别登记)。若一份程序有五个检查项，就能填成五次独立尝试吗？把五条记录各自对应的程序编号也写出来。

## 6 让检查失败说明一个具体问题

| 现象 | 含义 | 接下来检查 |
| --- | --- | --- |
| 输出目录已经存在 | 程序拒绝覆盖先前结果 | 保留旧目录，给新运行换名 |
| 吞吐填成0 | 不能用除法得到有限的逆吞吐时间 | 核转录；没有有效值就保留未知 |
| 两行指标列不同 | 不能把不同任务按位置直接相减 | 对齐实际同名指标，别补假数字 |
| p=1时两式相同 | 特殊情形没暴露印刷末式的问题 | 再看p=2，而非宣布所有维数都成立 |

代码里的六项检查覆盖具体分母、定义反例、特殊维数和所选表格点差。它们通过，也不能保证你正确读完了来源。若手工把数字抄错但仍满足格式，程序可能照样给出一个算对的错误输入结果。

## 7 交出能够复查的阅读过程

交七条人工记录、一份自己实际运行的报告，以及“哪些证据仍缺”的短表。区分原作者测量、本书转录计算、本书构造例子与你自己的推断。没有词句、页码或实现依据的部分保持未知。

用[课程中的两个互动](/zh-cn/course/17-independent-research/reading-research-evidence)再检查分母与反例；互动与本实验一样不会产生模型成绩。之后再选择一个具体待复现主张，决定需要核实现、数据、训练还是测量条件。

本次算术用CPU即可。实际模型训练资源、速度或质量的复现需要另一份完整方案；这几项小计算的耗时不能被写成模型实验成本。

## 8 提前取出的字典为什么跟着变了 {#early-dictionary}

你在训练模式取出了一份字典，等程序进入评估模式才把它写到磁盘。文件里一定还是训练时的数字吗？先回到 [Lab115 的二元输入](/zh-cn/labs/research-question#find-repeat)。原权重是 (2, −1)，增量是 (1, 2)。如果把它们加在一起，权重就是 (3, 1)。

分别读下面三处。试着先在纸上画两列，一列记“谁会改动数值”，另一列记“哪些信息会被交给新对象”。

1. [固定实现的模式切换](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py#L127-L153)中，允许合并且还没合并时，进入评估会把增量直接写进权重，并把 `merged` 标为真。此时前向不会另加一份。
2. [PyTorch 的状态字典说明](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Module.html#torch.nn.Module.state_dict)讲到浅复制。字典是新取到的，里面的张量仍可与原参数共用同一块存储。对照组用 `clone()` 单独复制了数值。
3. [实际负责筛选的函数](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/utils.py#L30-L49)默认只保留适配参数。把这份清单和整层保存的字段逐项对照。

<AdapterReload mode="trace" />

读一遍时间顺序。先取整层字典并克隆权重，再进入选中的模式，最后把当前整层字典写入文件。允许合并且进入评估时，提前取出的字典与此时保存的文件都看到 (3, 1)，克隆仍是 (2, −1)。已经写完的文件并不会跟随后面的切换继续变化。

[微软的保存示例](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/README.md#L101-L114)建议单独存适配参数，加载时另备预训练权重。本例没有训练偏置。若训练过偏置，还要核对[保存偏置的选项](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/README.md#L134-L146)。

打开[权重读回复算包](/labs/adapter-reload/adapter-reload.zip)中 `results.json` 的第四组，`live_changed` 记录先取的字典是否变了，`keys` 才是整层文件里的字段。实验员可以在记录中写明 `merged`，这个标记却不在文件的字段清单里。去[新对象上查它的后果](/zh-cn/labs/replication-target#extra-five)。

<details class="check-question"><summary>先取字典再切评估，为什么两份记录一份变、一份没变？</summary>

提前取出的字典仍指向层正在用的权重。原地写入时，两处读到的新值相同。克隆副本拥有独立存储，原权重的改动不会写到它那里。

</details>

<details class="check-question"><summary>同一组键名能证明权重还没合并吗？</summary>

不能。对比允许合并时的训练与评估，两边都有同样四个字段。一个 weight 仍是基座，另一个已经加过增量。

</details>

<details class="check-question"><summary>保存 A 和 B 后，读者还要知道什么？</summary>

至少要知道基座和偏置的版本、放入哪一层、权重存放方向以及秩和缩放。改动这些条件，即使 A、B 两份文件不变，也可能算出不同结果。

</details>
