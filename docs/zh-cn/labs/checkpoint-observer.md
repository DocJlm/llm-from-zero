---
id: lab-checkpoint-observer
title: 在 CPU 上观察三个训练检查点
description: 用固定版本的 Pythia-70M 比较训练前后的下一 token 损失与实际生成，亲手检查标签错位、平均方式和复现记录。
kind: lab
part: CPU 模型观察实验
order: 103
prerequisites:
  - id: course-python-install-environments
    title: 安装 Python、运行文件与隔离依赖
    link: /zh-cn/course/02-computer-python/python-install-environments
  - id: lab-count-model-parameters
    title: 不下载模型，也能把参数数清楚
    link: /zh-cn/labs/count-model-parameters
related:
  - lab-count-model-parameters
  - model-pythia
  - paper-pythia
  - resource-memory-ledger
hardware: CPU；示范环境 Python 3.12、PyTorch 2.8.0 CPU、Transformers 4.57.6
code: labs/03-checkpoint-observer/observe.py
sourceChecked: 2026-12-11
sources:
  - title: PolyPythias 发布的终点评测文件
    url: https://huggingface.co/datasets/EleutherAI/polypythias-evals/tree/0ed1e408923479f8bb89333a21f8638a3077a7ea
    version: 410M 十个种子目录的 44 个终点 JSON，按模型名和步数复核 LAMBADA 报告。
  - title: Pythia-70M · 模型卡所在提交
    url: https://huggingface.co/EleutherAI/pythia-70m/tree/a39f36b100fe8a5377810d56c3f4789b9c53ac42
    version: a39f36b1，核对 76 个共有张量和额外 18 个缓冲张量。
  - title: Pythia-70M 初始检查点
    url: https://huggingface.co/EleutherAI/pythia-70m/tree/87c8ac0ba129db9b084502d341c6ca8dec0fa01f
    version: step0 固定提交
  - title: Pythia-70M 中间检查点
    url: https://huggingface.co/EleutherAI/pythia-70m/tree/58dcbb5909a770307c4e857ba0d74e2343cbf406
    version: step3000 固定提交
  - title: Pythia-70M 最终检查点
    url: https://huggingface.co/EleutherAI/pythia-70m/tree/de3e4e2d6cbb3b1a51f90fe153ea51fcd8c7c852
    version: step143000 固定提交
  - title: PyTorch 历史版本安装说明
    url: https://pytorch.org/get-started/previous-versions/
    version: 2.8.0 安装命令
---

<script setup>
import { withBase } from 'vitepress'
</script>

# 在 CPU 上观察三个训练检查点

模型训练之前，给一句普通话打分会怎样？训练了几千步以后，它会不会已经说得像模像样？训练结束后，每一句话都会变好吗？

这次不用自己预训练模型。我们依次加载 Pythia-70M 的初始、中间和最终检查点，把同样的六句短文本交给它们。先看模型给真实后续文字的分数，再看它自由往下写会写成什么。

实验只用 CPU，不需要 API key。第一次需要下载运行库和三个检查点，随后可以离线运行。模型始终逐个加载，不会同时把三个模型放进内存。

## 实验文件与环境

[下载前四个入门实验](/labs/first-four-labs/first-four-labs.zip)。解压后，打开含有 `labs` 文件夹的那一层目录。可以先离线查看 `labs/03-checkpoint-observer/results/reference-cpu.json` 中已有的参考结果；亲自运行模型时再按下文准备依赖和三个检查点。

在本书仓库根目录，可以找到：

```text
labs/03-checkpoint-observer/
├── examples.json             六句原创短文本和六个生成开头
├── observe.py                主实验
├── test_observe.py           标签对齐、汇总和因果性检查
├── requirements.txt          固定的 Transformers 版本
├── plot_reference.py         从记录生成正文配图，可选
└── results/reference-cpu.json 本书的小规模参考运行记录
```

本实验固定使用 Python 3.12、PyTorch 2.8.0 和 Transformers 4.57.6。这是一组经过检查的教学版本，不代表最新版本。请为它创建独立环境，避免与其他项目的依赖混在一起。

Windows PowerShell：

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install -r labs/03-checkpoint-observer/requirements.txt
.venv\Scripts\python.exe labs/03-checkpoint-observer/observe.py
```

Linux：

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pip install -r labs/03-checkpoint-observer/requirements.txt
.venv/bin/python labs/03-checkpoint-observer/observe.py
```

macOS 使用相同的环境路径，PyTorch 从默认软件源安装：

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install torch==2.8.0
.venv/bin/python -m pip install -r labs/03-checkpoint-observer/requirements.txt
.venv/bin/python labs/03-checkpoint-observer/observe.py
```

这些命令假定 Python 3.12 已安装。若系统只有另一版 Python，请先按[安装与环境一章](../course/02-computer-python/python-install-environments)确认解释器；不要把“找不到 3.12”当成模型程序的问题。若当前目录已有别的项目创建的 `.venv`，使用新的学习目录或另取环境名，不要覆盖它。

下文统一用 `python` 表示这个实验环境里的解释器。未激活环境时，继续使用上面的完整路径即可。

## 六句短文本能说明什么

`examples.json` 包含三句英文、三句中文，例如：

```json
{
  "id": "zh-model",
  "language": "zh",
  "text": "模型使用数字进行预测。训练会改变这些数字。",
  "prompt": "语言模型"
}
```

`text` 用来给已有文字打分，`prompt` 用来让模型续写，两者承担不同任务。`id` 是稳定的样本编号，便于跨检查点比较同一条输入。

这些是本书原创的教学文本，没有拿来训练本实验中的模型。它们不是经过广泛采样的标准测试集，也无法证明常见短语完全没出现在模型训练数据中。我们用它们检查流程、观察现象，不据此给模型排能力榜。

## 分数是怎样算的

把一句话分成 token 后，得到编号序列：

```text
输入：  x0  x1  x2  x3
预测：  x1  x2  x3  （最后一位没有标签）
```

模型看到 $x_0$ 时，预测 $x_1$；看到 $x_0,x_1$ 时，预测 $x_2$。本实验不额外添加句首 token，所以第一个 token 没有计分。如果输入长度为 $T$，真正计分的位置有 $T-1$ 个。

对每个真实下一 token，取模型给它的概率 $p$，再计算 $-\ln p$。这叫**负对数概率**，也常称负对数似然损失，简称 NLL。概率越高，损失越低：

| 真实下一 token 的概率 | $-\ln p$，约值 |
|---:|---:|
| 0.5 | 0.693 |
| 0.1 | 2.303 |
| 0.01 | 4.605 |

全部计分位置的损失相加，再除以位置数，就得到平均 NLL：

$$
\overline{\mathcal L}
=\frac{-\sum_{t=1}^{T-1}\ln p(x_t\mid x_0,\ldots,x_{t-1})}{T-1}.
$$

模型前向计算会同时输出所有位置的 logits，但因果掩码保证某个位置不能读取未来 token。评分时，每个位置前面的上下文来自真实文本。这与自由生成不同：生成时，模型后面会接着读自己刚生成的 token，错误可能一步步积累。

### 最容易写错的两行

程序中的核心对齐是：

```python
predictions = logits[:, :-1, :]  # 最后一位没有真实后续标签
targets = ids[:, 1:]            # 预测目标比输入向后移一位
```

`ids` 形状为 `[batch, time]`，`logits` 为 `[batch, time, vocabulary]`。这里一次只处理一个句子，所以 batch 为 1。两个切片在时间维度都剩下 `T-1`。

如果忘记向后移，程序可能仍然能算出一个数，但那个数是在评判另一个任务。只看“程序没报错”发现不了这种问题。测试文件用手算概率验证了这一点，并把手工对齐的损失与模型库内部损失比较。

### 句子长短不一时怎么平均

假设一句只有 1 个计分位置，总损失 2；另一句有 4 个位置，总损失 4。按 token 平均应该是：

$$
\frac{2+4}{1+4}=1.2.
$$

先算每句平均再平均，则为 $(2+1)/2=1.5$。两种做法给句子的权重不同。这个实验采用前一种，并把英语和中文分别汇总；程序保留逐句总损失与位置数，方便重新计算。

记录中还保存困惑度 `perplexity`，它是 $\exp(\overline{\mathcal L})$。同一分词与评分设置下，困惑度越低，模型对真实后续越不“意外”。不要跨不同分词器直接比较这个数字。

## 第一次运行后看什么

默认会依次加载 `step0`、`step3000`、`step143000`，计算分数，并从每个 `prompt` 最多续写 16 个 token。

生成使用贪心选择：每一步选概率最高的 token，`do_sample=False`。因此这次没有温度采样的随机波动。它仍然不是“最优整句搜索”，容易落入重复。

结果默认保存在 `labs/runs/checkpoint-observer.json`。同名文件存在时，程序会要求使用新文件名，以免把前一次比较覆盖。检查点逐个完成后都会保存；全部完成后，记录的 `complete` 才变为 `true`。

下载缓存放在 `labs/data/downloads/huggingface`。三个模型使用固定提交，而不是运行当天的可变 `main` 分支。分词器也固定到一个版本，三次评分的 token ID 完全一致。

估算首次下载时，先看脚本固定的三个提交。三份 `model.safetensors` 各 281,715,176 字节，共 845,145,528 字节，约 806 MiB。还需给分词器、配置、运行库和下载过程留空间。若在模型主页看到约 166 MB，请先核对[分支与保存格式](../models/pythia#same-step)。

本书保存的一次参考运行，使用 CPU、FP32、eager attention、每次一条短文本，得到以下结果：

| 检查点 | 英文 39 个计分位置：平均 NLL | 中文 66 个计分位置：平均 NLL |
|---|---:|---:|
| step0 | 10.892124 | 10.962171 |
| step3000 | 5.431881 | 4.059719 |
| step143000 | 5.156221 | 3.632091 |

<picture>
  <source media="(max-width: 640px)" :srcset="withBase('/images/experiments/pythia-checkpoints-mobile.svg')" />
  <img :src="withBase('/images/experiments/pythia-checkpoints.svg')" alt="Pythia-70M 三个检查点在六句原创短文本上的平均负对数概率，英文与中文分面展示。" />
</picture>

图中的柱子来自这次实际运行，只展示三个离散检查点，没有补画未经测量的中间曲线。[完整参考记录](/data/pythia-checkpoint-observer.json)包含输入、token ID、生成文本、精度、版本和数据哈希。不同数值库或运行设置可能带来小差异，比较时先核对这些条件。

这六句上，两种语言各自的平均损失都下降了。**不能据“中文这一栏更低”判断模型中文能力比英文更强。**文本难度和分词粒度不同；中文某个字符还可能拆成多个片段，预测后续片段与预测一个完整英文词并不等价。

## 平均变好，某一句可以变差 {#per-item}

看 `zh-file` 这一条：从 step3000 到最终检查点，平均 NLL 由约 4.2023 升到 4.2429。与此同时，中文三句整体平均却下降了。

打开参考记录，在两个检查点中分别找到三句中文的 `nll_sum`。这是每句的损失总和。把最后一步减去第 3000 步，正数表示这句的损失变大。

<div class="measurements" tabindex="0" role="region" aria-label="三句中文的损失变化，宽表可横向滚动">

| 句子编号 | 计分位置 | 第 3000 步总和 | 最后一步总和 | 总和变化 |
|---|---:|---:|---:|---:|
| zh-file | 16 | 67.2369 | 67.8857 | +0.6487 |
| zh-model | 23 | 91.7196 | 79.0701 | −12.6496 |
| zh-check | 27 | 108.9849 | 92.7623 | −16.2226 |

</div>

变化列用未舍入的记录计算，再保留四位小数。第一句增加的损失被另外两句减少的损失盖过了。三句合计变化约 −28.2235，除以同一批 66 个计分位置，得到约 −0.4276。回到上表用 3.632091 减去 4.059719，能对上。

试试把最后一步三句的 `mean_nll` 直接加起来除以 3，会得到约 3.7054。这样每句各占三分之一。按位置算时，第一句只占 16/66，第三句占 27/66。要回答“每个计分位置平均损失多少”，就得用后者的权重。

也别把短短六句上的趋势当成训练全过程必然单调。要研究什么时候上升、是否稳定，需要更多检查点、更多固定文本与重复训练轨迹。

## 损失下降，为什么续写仍然很差

参考运行中，最终检查点看到“`语言模型`”，续写了：

```text
，以及
或者以及以及以及以及以及
```

看到“`Mina wrote a short program. She`”，则续写了一个与编程没有合理衔接的身份描述。两类输出都不适合作为学习助手的回答。

这说明几件事需要分别检查：

- 对真实短文本的下一 token 分配概率是否更合理。
- 从一个开头自由生成时，能否连贯地继续。
- 是否遵循用户要求、提供正确有用的回答。

基础语言模型训练主要直接优化第一类目标。规模、训练数据、后训练和解码策略都会影响后两类，但不能看到损失降了一点，就宣布聊天助手已经做好。

## 复现和排错

已经下载过所有检查点后，可以离线重跑：

```bash
python labs/03-checkpoint-observer/observe.py --offline --output labs/runs/observer-repeat.json
```

若想先缩小下载和运行范围，只观察初始化与最终模型：

```bash
python labs/03-checkpoint-observer/observe.py --steps 0 143000 --new-tokens 8 --output labs/runs/observer-two-steps.json
```

只计算损失、不生成文字，可以用 `--new-tokens 0`。它减少生成计算，不会减少模型参数本体。把 `--threads` 从 2 改成其他正整数，可以研究 CPU 并行开销；线程更多不保证短文本更快。

| 现象 | 先查什么 |
|---|---|
| `No module named torch` | 运行脚本与安装依赖是否用同一个环境解释器 |
| 找不到 Python 3.12 或没有合适的 wheel | 解释器版本、系统与架构是否匹配这组固定依赖 |
| 下载失败或超时 | 网络能否访问 Hugging Face，缓存目录是否可写；不需要填写私人 token 来下载这组公开模型 |
| 离线模式缺文件 | 此前是否完整下载了选定检查点及固定分词器；先联网完成一次 |
| Xet 提示回退到 HTTP | 这是下载方式提示；若文件继续下载并成功加载，不是模型计算错误 |
| 输入超过限制 | 先缩短自定义句子，或有意识地增大 `--max-tokens`；程序不会静默截断后继续装作完整评分 |
| 内存不足 | 先关闭其他大程序，保持逐模型、batch=1；缩短文本可减激活，但参数仍在 |
| 生成重复、跑题 | 先确认加载完整，再检查模型用途与解码；基础 70M 模型本来就不等于聊天助手 |

FP32 下，70,426,624 个参数本体约 282 MB。完整进程还需要运行库、临时张量、输出 logits 和生成缓存；三个检查点的下载及 Python 依赖也要占磁盘。不要把这 282 MB 误当成整个实验的峰值内存或所需磁盘空间。

## 把十条训练轨迹放回同一道题单 {#seed-median}

前三个检查点属于一条 70M 轨迹。现在固定终点和题单，换成十条 410M 轨迹。下面用标准库把作者报告的正确率折回题数后的结果排个序。先猜一猜，十个数排完，中间会是哪两个？

~~~python
from statistics import median

correct = [2648, 2610, 2638, 2245, 1344, 2579, 2663, 2621, 2590, 2444]
questions = 5153
ordered = sorted(correct)
print(ordered[4:6])
print(f"{median(correct) / questions:.2%}")
~~~

第五和第六个数是 2,590 和 2,610，中位数是 2,600，输出为 50.46%。数值恰好落在两份答卷之间。若改成只公布最高的 2,663 题，相当于在看过结果后挑出最好的一次。

<details><summary>两条轨迹都答对 2,610 题，它们一定答对了同样的题吗？</summary>

即使题单完全相同，也要看逐题答案。两组各有 2,610 道答对，交集最多为 2,610 道，最少为 $2610+2610-5153=67$ 道。总题数和两份正确率只能限定这个范围。本节的十个计数取自已发布的汇总报告。[报告归属与选择步骤](../papers/pythia#ten-seed-reports)

</details>

## 改实验时保留哪些记录

增加文本时，复制一份 `examples.json`，保留原文件，使用 `--examples` 指定新文件。每个样本保持唯一 `id`，并提供非空的 `language`、`text` 和 `prompt`。

```bash
python labs/03-checkpoint-observer/observe.py --examples my-examples.json --output labs/runs/observer-my-examples.json
```

程序记录数据文件和脚本的 SHA256 哈希。哈希是内容指纹：文件改了一个字节，通常就会得到完全不同的值。它帮助判断两次运行是否真的用了相同输入，不负责判断内容是否正确。

如果要扩展到不同规模或其他模型家族，不能只改 `MODEL` 名字。还要重新锁定权重与分词器版本、确认结构、上下文与加载方式，并取消本实验专为 70M 设置的参数量检查。先写清新问题，再修改代码中的这些约束。

### 练习

1. 将三句英文分别复制两遍，按 token 汇总的英文平均损失理论上会怎样？
2. 把短句改得更长，为什么必须重新检查 token 数，不能只数中文字符？
3. 去掉因果掩码再给同一句话评分，损失可能更低。为什么这不是更好的语言模型？
4. 如果想证明一种新训练方法有效，只有这三条检查点记录还缺什么？

<details><summary>参考解答</summary>

1. 每条样本都按同样次数复制，总损失与总 token 数同时翻倍，平均值保持不变，浮点运算可能有极小差异。它没有增加独立样本，不能让我们更有把握地推广结论。
2. 分词器决定片段边界；一个词可能拆成多个 token，一段中文也可能含多 token 字符或跨字符片段。上下文和评分长度必须按实际分词结果算。
3. 评分时模型可能看到了本应预测的未来内容，发生答案泄漏。真实逐步生成时拿不到这些未来文字，这个分数不再反映同一个任务。
4. 需要匹配的旧方法对照、固定评测数据与协议、训练预算和重复种子等。这里主要比较同一模型训练进度，没有单独改变一项新方法。

</details>
