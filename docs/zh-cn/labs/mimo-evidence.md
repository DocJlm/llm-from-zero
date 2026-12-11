---
id: lab-mimo-evidence
title: 算一次 MiMo 的评测、奖励与内存
description: 用四道构造题区分pass@k与平均正确率，计算分组奖励、MTP位置，并从公开形状核算参数和KV缓存。
kind: lab
part: 小模型与推理训练的缩小实验
order: 106
hardware: CPU；Python 3.12标准库；不下载模型权重
code: labs/18-mimo-evidence/mimo_evidence.py
sourceChecked: 2026-09-19
prerequisites:
  - id: model-mimo-7b
    title: MiMo-7B的训练阶段、奖励和评测
    link: /zh-cn/models/mimo-7b
  - id: course-python-functions-dictionaries
    title: 函数与字典：把练习记录整理清楚
    link: /zh-cn/course/02-computer-python/functions-and-dictionaries
related:
  - paper-mimo-7b
  - resource-memory-ledger
  - lab-deepseek-mechanisms
sources:
  - title: MiMo-7B报告
    url: https://arxiv.org/abs/2505.07608v2
    version: v2，图2、图3、§3.3与评测条件
  - title: MiMo-7B-Base固定配置和索引
    url: https://huggingface.co/XiaomiMiMo/MiMo-7B-Base/tree/c72df4586cb8bdeebd65f36929cd3385a6566fbe
    version: c72df4586cb8bdeebd65f36929cd3385a6566fbe
---

# 算一次 MiMo 的评测、奖励与内存

同一个模型回答四次，只对了一次。有人记25分，有人记100分，谁算错了？可能谁都没算错：前者在统计单次正确率，后者在问“四次中有没有正确答案”。如果报告里不写清楚这个区别，后面的比较就失去了依据。

这个实验先用四道虚构题计算评测分数，再计算代码测试的奖励、MTP的目标位置和公开模型的内存分项。前两组数据由我们构造，位置表来自明确索引规则，内存来自公开形状的条件估算。它们都不是MiMo真实答题成绩或训练日志。

下载[模型家族实验包](/labs/model-family-experiments/model-family-experiments.zip)并解压。在能看到 `START.txt` 和 `labs` 的文件夹打开终端，这就是下文运行命令的根目录。本节的程序在 `labs/18-mimo-evidence`。

## 准备与运行

只需要Python 3.12标准库，不装PyTorch，不下载模型。若还不熟悉终端，先从[系统课程](../course/)中的“电脑与 Python”开始。在仓库根目录执行：

```text
python -X utf8 labs/18-mimo-evidence/mimo_evidence.py --out labs/runs/mimo-first
python -X utf8 labs/18-mimo-evidence/check_examples.py
```

Windows也可以把`python`换为`py -3.12`；macOS/Linux可用已安装的`python3.12`。先用`python --version`确认解释器。`-X utf8`明确指定文本编码，避免中文路径在重定向输出时出现编码差异。

第一条命令产生`report.json`，里面保留构造输入、分数的精确分数形式、模型配置出处和程序摘要。第二条运行16组检查，包括逐一枚举小候选集合、遍历六项测试的全部通过模式、检查参数和缓存关系，以及防止覆盖旧结果。

再次使用同一输出目录会报错。这是为了保留第一次结果，换一个尚不存在的名字即可。程序不需要网络；出现模型下载或API登录提示，说明你运行的不是这一组算术实验。

下面四段Python代码可分别保存为仓库根目录的临时`.py`文件运行。每段自行导入所需模块；终端命令和Python语句不要放在同一文件里。

## 1. 把所有两两组合列出来

先只看一道题，四个候选的判定为：

```text
A：正确，B：错误，C：错误，D：错误
```

任选两个不同候选，共有AB、AC、AD、BC、BD、CD六种组合，前三种包含正确答案。直接用代码检查：

```python
from itertools import combinations
from fractions import Fraction

answers = [True, False, False, False]
for k in (1, 2, 4):
    groups = list(combinations(answers, k))
    score = Fraction(sum(any(group) for group in groups), len(groups))
    print(k, score)
```

输出依次为`1 1/4`、`2 1/2`、`4 1`。`any`判断一组里是否至少有一个True，`Fraction`保留精确分数。这段程序已有正确性标签，实际应用里的难点是怎样获得可信的标签。

完整实验放入四道题，正确候选数分别为1、2、0、4，每题均有四个候选：

| 题目 | pass@1 | pass@2 | pass@4 |
|---|---|---|---|
| 1个正确 | 1/4 | 1/2 | 1 |
| 2个正确 | 1/2 | 5/6 | 1 |
| 0个正确 | 0 | 0 | 0 |
| 4个正确 | 1 | 1 | 1 |
| 按题平均 | 7/16 | 7/12 | 3/4 |

增加候选预算能提高“至少找到一个正确答案”的覆盖，但第三题仍然没解决。只有四个候选，也不能估计pass@32；重复复制已有回答不会变成32次独立生成。

如果不同题生成的候选数不同，先算每题指标，再按事先规定的题目权重汇总。把所有回答混在一起，会让尝试次数多的题占更大份额。

## 2. 同样的测试结果，两种奖励

沿用[模型专题](../models/mimo-7b)的三组测试，从易到难，每组两项，总分分别为0.2、0.3、0.5。试一个漏掉简单测试、却通过较难测试的回答：

```python
import sys
from fractions import Fraction
from pathlib import Path
sys.path.insert(0, str(Path("labs/18-mimo-evidence").resolve()))
from mimo_evidence import grouped_reward, relative_advantages

passed = [[True, False], [True, True], [True, True]]
weights = [Fraction(1, 5), Fraction(3, 10), Fraction(1, 2)]
print("strict:", grouped_reward(passed, weights, strict=True))
print("soft:", grouped_reward(passed, weights, strict=False))
print("equal rewards:", relative_advantages([0.35] * 4))
```

严格奖励是0，柔性奖励是9/10。严格规则要求低难度组全部通过，后续组才可得分；柔性规则则给每个通过测试分配它所在组的相应份额。

最后一行会显示`filtered=True`和四个零优势。这里明确采用“零方差组过滤”的教学约定，没有对0做除法。这不是声称作者的所有RL实现细节已经公开，也没有执行策略更新。

改一下输入：给简单组重复一项已经通过的测试，保留简单组总分0.2。原来它只贡献0.1，现在贡献$0.2\times2/3$。测试数量和分布会改变柔性奖励，即使原来六项判定都没变。

因此验证器的设计本身也是训练设计的一部分。多加测试可能更准确，也可能无意中提高某类输入的权重；需要检查覆盖与重复。

## 3. MTP的偏移，先不接神经网络

报告图2中的后续分支接主模型表示，而不是把前一个MTP分支的输出继续往后传。本实验只列索引，不实现MTP网络：

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path("labs/18-mimo-evidence").resolve()))
from mimo_evidence import parallel_mtp_positions

tokens = list(range(101, 108))
for row in parallel_mtp_positions(tokens, depth=2):
    print(row["main_input_token"], row["teacher_token"], row["target_token"])
```

`depth=2`表示分支偏移为2，不表示已经连续执行了两个Transformer块。四行分别是`101 103 104`、`102 104 105`、`103 105 106`、`104 106 107`。

每行第一项标识主模型表示所在的输入位置，第二项是该分支训练时可用的真实后续token，第三项才是要预测的目标。再往右就没有目标了，应当停止构造，不能循环回文本开头补一个假标签。

报告讨论过三个推理分支，本实验也可列三个分支的位置；这不等于所检查的公开权重包含三层。此处固定的五组7B配置都是一个MTP层。推测解码时真实后续token未知，需要草稿与验证机制，不能直接使用这里的教师输入来测推理准确率。

## 4. 数清参数，再加上KV

`architecture.json`是从固定版本提取的数字和来源。参数计数包含Attention投影、Q/K/V偏置、前馈层、归一化、输入嵌入、输出头和MTP附加模块。我们没有加载全部权重。

```python
import sys
import json
from pathlib import Path
folder = Path("labs/18-mimo-evidence").resolve()
sys.path.insert(0, str(folder))
from mimo_evidence import parameter_counts, kv_cache_bytes

config = json.loads((folder / "architecture.json").read_text(encoding="utf-8"))
counts = parameter_counts(config)
print("main:", counts["main"])
print("MTP:", counts["mtp_each"])
print("all weights, GiB:", counts["with_mtp"] * 2 / 2**30)
cache = kv_cache_bytes(layers=36, kv_heads=8, head_dim=128, tokens=32768)
print("main KV, GiB:", cache / 2**30)
```

前两行是7,622,619,136和210,790,400，全部权重按2字节估算约14.59 GiB，主模型KV为4.5 GiB。这里的`tokens`是**已缓存的总位置数，包含提示输入与已经生成的部分**，不是只填`max_new_tokens`。

例如输入8192位置，再生成8192位置，预算应按最多16384位置算，不能只算后一半。多个异长请求则分别计算后求和；上面的batch乘法只适用于相同长度或按相同上限预留。

将`kv_heads=8`改为32，缓存变成18 GiB。它显示GQA在固定其他条件时减少了哪些存储，不证明整个推理吞吐提高4倍。

权重加KV仍然只是下界。推理还需要临时空间、激活和实现开销；训练又要加梯度、优化器、更多保存的激活。即使显示“只差一点点就能放下”，也应预留空间并按真实引擎测峰值。[资源分项指南](../resources/memory-ledger)

## 进一步比较真实阶段权重时，先固定实验

有足够设备后，可以沿Base→RL-Zero和Base→SFT→RL两条路径，逐个加载模型。先设计一组自己能核验的学习任务，例如整数算术、短程序输出和中文解释；按题目划分，保存原始题目、参考答案和判题规则。不要用这十几道自选题声称复现整套竞赛分数。

配置至少保存这些项：模型仓库和commit、实际渲染prompt、chat template、EOS、temperature、top-p、随机种子、输入长度、生成上限和实际输出长度。Base/RL-Zero与SFT/RL的EOS配置不同；0530模板还加入了`enable_thinking`分支，不能悄悄混用。

做两张结果表。第一张统一生成预算，用于回答“相同条件下谁更合适”；第二张按报告各版本原生预算，用于观察各自完整配置。后者必须明确0530的48K与其他版本32K差异。两张表都逐题保留回答与错误类型，包括格式提取失败和长度截断。

先跑很少的题，确认解析、终止和计时正确，再扩大题数与重复次数。不同模型顺序运行可以降低同时占用的内存，但不能省掉每个模型的生成成本。完整复现论文还需要原题版本、原prompt与原评测实现，不能由本实验的CPU数字代替。

## 六个练习

### 1. 全错的题

四个候选全错，增加$k$到4会使pass@k变成多少？

::: details 展开解答
仍为0。增加查看候选的数量不能把已有错误回答变正确。重新生成更多候选是另一项实验，需要新的输出与成本。
:::

### 2. 不同题的份额

题A采样2次、全对；题B采样8次、全错。按题等权的单次正确率是多少？把十个回答混合算又是多少？

::: details 展开解答
按题等权是$(1+0)/2=1/2$；混合全部回答是$2/10=1/5$。两者权重不同。固定题目权重时，应先计算每题表现再汇总。
:::

### 3. 改测试数量

权重0.3的组有三项测试，过两项；另两组都没过。柔性奖励是多少？

::: details 展开解答
为$0.3\times2/3=0.2$。组权重先固定，再均分给组内测试；不是每通过一项都加0.3。
:::

### 4. 偏移3的最后一行

tokens为101到107，`depth=3`最后一行的主输入、教师输入和目标各是多少？

::: details 展开解答
分别为103、106、107，共三行。主位置从0开始，最后是2；教师位置2+3=5，目标位置6。继续增加主位置会越过最后目标。
:::

### 5. 提示也要占缓存

输入16384位置，最多继续生成8192位置。沿用本实验主模型KV条件，按总长度预留多少GiB？

::: details 展开解答
总长度上限24576，是32768的3/4，因此KV为$4.5\times3/4=3.375$ GiB。这里只算主模型KV；是否一次预分配和实际峰值还取决于引擎。
:::

### 6. 这个实验没有证明什么

16组检查全部通过，能否说明MiMo在你的任务上比另一个模型更强？

::: details 展开解答
不能。它验证的是构造数据的统计、奖励规则、位置和条件资源计算，没有运行MiMo能力评测。模型选择仍需对应任务的真实回答、可靠判题和可比预算。
:::
