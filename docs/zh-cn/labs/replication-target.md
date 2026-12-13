---
id: lab-replication-target
title: 用固定实现检查一条有限结论
description: 取得指定源码与许可，用手算参照检查小层的输出和合并状态，保存版本差异、原始结果与结论边界。
kind: lab
part: 独立研究实验
order: 131
prerequisites:
  - id: course-reproducing-a-specific-claim
    title: 复现之前，先固定要检查的那条结论
    link: /zh-cn/course/17-independent-research/reproducing-a-specific-claim
  - id: course-python-install-environments
    title: 安装 Python、运行文件与隔离依赖
    link: /zh-cn/course/02-computer-python/python-install-environments
related:
  - lab-evidence-reading
  - course-lora-low-rank-updates
  - course-validation-modes-regularization
hardware: 固定小层的CPU检查；需要PyTorch，不下载语言模型权重，不做GPU或性能测量
code: labs/117-replication-target/README.md
sources:
  - title: Microsoft loralib Linear
    url: https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py
    version: 固定commit；只执行本页列出的Linear条件，上游MIT许可随单独取源保存
  - title: PyTorch历史版本安装说明
    url: https://pytorch.org/get-started/previous-versions/
    version: 页内查找 v2.9.1，在该版本下选 CPU。本实验只需要 torch，换环境时记录差异
  - title: PyTorch数值准确性
    url: https://docs.pytorch.org/docs/2.9/notes/numerical_accuracy.html
    version: 采用有限精度和运算次序的边界，不承诺跨平台逐位一致
---

<script setup>
import AdapterReload from '../../.vitepress/theme/components/AdapterReload.vue'
</script>

# 用固定实现检查一条有限结论

这一回，你会实际加载指定版本的上游`Linear`，给它一组能手算的小输入，观察合并前后和重复模式切换的结果。要回答的是“这些条件下，这份实现是否符合所声明的数值与状态规则”。

它不是训练一个语言模型，也不复现论文的任务分数。小输入、两种故意错误的参考和判定阈值都是本书明确给出的教学设计；原始运行与后续阅读记录分别保存。

## 1 先打开协议和输入

下载[Lab117完整练习包](/labs/117-replication-target/replication-target-v1.zip)，解压后保留`labs`目录结构，在解压根目录打开终端。已有仓库的读者可以直接使用相同路径。

在`labs/117-replication-target/`中打开`protocol-v1.json`与`fixture-v1.json`。前者保存目标、源码身份、精度、操作顺序、容差与允许结论；后者给出X、W、偏置、A/B、rank和alpha。不要看到结果以后再偷偷改这里的标准。

八个非零条件来自两种dtype、两种权重存储方向与合并开关；另有一个零B条件。每个条件都观察初始前向、两次eval和两次train，共45个状态。这里的train只是切换模式，没有优化器更新。

也可单独下载[执行前协议](/labs/117-replication-target/protocol-v1.json)、[差异记录模板（文本版）](/labs/117-replication-target/difference-record-template.txt)及[文件校验值](/labs/117-replication-target/SHA256SUMS.txt)。模板初始为未运行，不会自动替你判定复现成功。

## 2 准备一个明确的CPU环境

本实验需要PyTorch。已有合适环境可直接使用其解释器；另建环境时，Windows示例为：

~~~powershell
python -m venv .venv-replication
.venv-replication/Scripts/python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
~~~

后续命令统一写出这个解释器的路径，避免没有激活环境却调用了另一个Python。Linux可将路径换为`.venv-replication/bin/python`；若使用自己的现有环境，也相应替换解释器路径。

选择具有对应wheel的Python版本。本书首次保存结果使用Python3.13.7与torch2.9.1+cpu，执行设备明确为CPU。这里只安装torch，不需要torchvision、torchaudio或语言模型权重。安装步骤不会为你申请云计算资源。

macOS官方2.9.1包的标签与这里的CPU wheel不同。采用它或其他版本时，先记录差异，再按第6节显式运行变化条件；不要把另一个环境写成与原记录完全相同。

## 3 取得指定源码，同时保留许可

练习包没有包含上游源码。运行下面的取源命令：

~~~powershell
.venv-replication/Scripts/python.exe -X utf8 labs/117-replication-target/fetch_source_v1.py --output-dir .references/lab117-reader-v1
~~~

取源程序只下载固定Microsoft提交的`layers.py`与MIT许可，核SHA后保存，不执行它们。输出目录必须尚不存在；发生网络或身份错误时，保留失败记录，重试用新的目录名。

原件放在`.references/`，与本书自己的运行器分开。程序不会自动退回最新版，也不会在校验失败时修改源码使它通过。手动取得原件时，同样保留固定版本、许可和原字节。

已经有经核对的相同原件，可以使用现有路径，不必重复下载。真正运行时，仍会在执行前核`layers.py`的SHA。

## 4 从六项手算检查进入实际执行

在相同的解压或仓库根目录运行：

~~~powershell
.venv-replication/Scripts/python.exe -X utf8 -m unittest discover -s labs/117-replication-target -p test_contract_v1.py -v
.venv-replication/Scripts/python.exe -X utf8 labs/117-replication-target/replicate_v1.py --layers .references/lab117-reader-v1/layers.py --output labs/117-replication-target/results/my-first-run
~~~

第一条只核本书标准库参照与边界：手算输出、错误参考的辨别力、零B的盲点、容差、非有限值和源码身份拒绝。第二条才加载已经核过的上游Linear。

新结果目录保存当次输入、协议、本书运行器与标量参考副本，以及`report.json`。报告中的`cases`应有九组，每组`states`有五步。实际环境、源码和输入身份都要保留；路径与运行时间可以不同，不能为了让新报告字节相同而改写这些事实。

比较完成却有不符时，程序仍保存观察，退出码为2。进入运行后的意外异常会留下`failure.txt`；前置身份或已有目录检查则先拒绝，不会覆盖旧目录。阅读错误信息后再决定下一步，不要把旧结果清空后直接重试。

## 5 读一个具体条件，不只看总通过

先找`dtype=float64`、普通存储方向、允许合并、非零B的一组。沿五个状态查看`output`、`logical_weight`、`training`和`merged`；再看`output_comparison`与`weight_comparison`，核每个坐标的差值和允许量。

参考输出由十进制有理数计算后舍入到所用dtype。float64使用绝对与相对容差各1e−12；float32使用绝对1e−6、相对1e−5。原记录中的非零小误差保留，不因为满足容差就改成0。

在`sensitivity_controls`里，“漏掉缩放”和“重复增量”指本书故意算错的参考，原上游实现并未被修改。非零B条件能区分它们，零B条件却会放过这些错误。用[课程中的结果互动](/zh-cn/course/17-independent-research/reproducing-a-specific-claim)切换查看，再回到自己的报告核同一件事。

还要检查接口行为。该固定子类的eval/train返回None，运行器采用分两行调用并保留原对象；不写`layer = layer.eval()`。bias仍可训练也被记录，但本次没有优化器，所以不能借此声称完整训练的参数选择已经验证。

### 换一个输入，逐行找出哪儿能看见差异 {#direction-reader}

先看[课程里的三行输入](/zh-cn/course/17-independent-research/reproducing-a-specific-claim#null-direction)。猜一猜，换成第二次 eval 后，漏乘缩放的错误会从第三行跑到第二行吗？

[下载非零输入练习包](/labs/linear-directions/linear-directions.zip)。这是独立的补充包，原练习包仍用最初的输入。把补充包解压到新位置，进入能同时看到 `labs` 和 `research` 的目录。用 Python 3.12 或更高版本执行下面一条，读已有的报告只需要标准库。

~~~powershell
python -B -X utf8 labs/117-replication-target/inspect_rows.py --report research/first-edition-review/part17-lab117/challenge.json
~~~

先看最前面三行手算值，再找同一条件下的五个观察状态。每串数字从左到右对应三个输入。某行两个输出只要有一个超出容差，对应位置就写 1。比如 `001` 指第三行出现差异。

- 固定非零 B 时，按声明计算得到 `declared=000`。另两份参考得到 `missing=001 double=001`。查看两种精度、两种存储方向和两种合并设置组成的八组，每组五个状态都保留这个位置。
- 最后一组把 B 置零。三串都是 `000`，连第三行也无法区别对错了。这里的零只表示差值未超限。

想重新执行前向时，先按第 2 节配好环境，激活后在补充包根目录执行下面两行。包里没有上游源码。第一行要联网取得固定版本并核对文件和许可，第二行才加载代码。请给结果选一个尚未使用的目录。

~~~powershell
python -B -X utf8 labs/117-replication-target/fetch_source_v1.py --output-dir .references/linear-reader
python -B -X utf8 labs/117-replication-target/replicate_v1.py --layers .references/linear-reader/layers.py --fixture labs/117-replication-target/probe-null-direction.json --output my-directions
~~~

把读报告命令中 `--report` 后面的路径换成 `my-directions/report.json` 即可复算自己的输出。记录两份报告首次不同的位置。若结果相同，也要注明只换了输入，检查范围仍是这个小线性层。

## 6 有差异时，保留原标准和原结果

| 遇到的问题 | 先查什么 | 保留什么 |
| --- | --- | --- |
| 源码SHA不符 | 是否下载固定提交、文件是否被改写 | 实际文件与错误信息，不绕过身份核对 |
| 找不到torch或版本不同 | 当前解释器与所用环境 | 实际版本、安装或导入错误 |
| 输出超出容差 | 输入、精度、缩放、方向和第一次差异 | 每坐标差值与原阈值 |
| 结果目录已存在 | 是否正在覆盖首次运行 | 原目录，另选新输出路径 |
| 零B对错误参考仍通过 | 这组输入是否能暴露该错误 | 无辨别力的结果，不将它算成充分验证 |

如果你有意采用另一个torch版本，先填差异记录，再运行一个新目录：

~~~powershell
.venv-replication/Scripts/python.exe -X utf8 labs/117-replication-target/replicate_v1.py --layers .references/lab117-reader-v1/layers.py --output labs/117-replication-target/results/my-runtime-variation --allow-runtime-difference
~~~

这个开关只允许已声明的版本变化继续执行；它不改变输入、容差，也不把变化环境伪装成原环境。报告会记录实际版本与变化标记。若需要改输入、程序或标准，给新的版本和理由，保留旧失败。

一次小层检查能排除哪一类错误？以[师生词表的差别](/zh-cn/models/deepseek-r1#tokenizer-identity)为例，先核同一段原文是否真的进入两个模型，再看[学生究竟收到了什么材料](/zh-cn/papers/deepseek-r1#先在训练段落找出谁交给学生什么)。即使参数读回完全一致，分词步骤若已改变，比较的输入就可能不同。把原文和编号各留一份，差异才容易定位。

## 7 交付一次别人能够复查的过程

复制`difference-record-template.md`填写目标、参考条件、本次条件、变更影响和仍缺的证据。连同自己的真实运行目录一起交付，说明哪条结论得到支持，哪条仍不能下。

包内`results/reference-v1/execution/report.json`是本书此前保存的有限参考，不是你新运行的结果。可以用它对照条件和数值，也应保留你自己的路径、时间、环境及任何不一致。

本次小层检查只需CPU。若转向论文任务分数、训练显存或服务延迟，就需要另外取得对应模型、数据和评测条件，设计完整的CPU诊断、单卡与多卡步骤。这里的45个状态不是45次训练，整个程序的耗时也不是模型性能基准。

## 8 字段全部匹配，输出怎么多了五 {#extra-five}

先预测结果。文件带了权重 (3, 1)，也带了 A 和 B。接收方是刚建好的 LoRA 层，它默认认为还没合并。给它 (3, 1) 这两个输入时，读回的权重先算出 $3\times 3+1\times 1=10$。单独的适配分支又算出 $3+2\times 1=5$。所以第一次就得到 15。回看[保存时点](/zh-cn/labs/evidence-reading#early-dictionary)，找一找接收方缺了哪条信息。

先保持“整层交给新 LoRA 层”，只把时点从评估换到训练。再换回评估，依次试其他三种交付方式。相差一列用读回值减去只加一份增量的目标。

<AdapterReload mode="load" />

这份小表取自 CPU 双精度、权重按输出行存放的实测。下面的汇总还包括单精度、转置存储、B 为零和三维方向题。每种交付方式有 48 组条件，每组依次查初次读入、连续两次评估、连续两次回到训练。任一坐标任一次超差，这一组都记为不符。

| 交付方式 | 全部相符的组数 | 查到的差别 |
| --- | ---: | --- |
| 整层交给新 LoRA 层 | 40/48 | 八个不符条件都在允许合并的评估模式保存，且增量非零 |
| 增量配原基座 | 48/48 | 接收方另备正确的权重、偏置和配置 |
| 增量配错误基座 | 0/48 | 特意把基座的第一个数加 1，至少有一行发现了它 |
| 交给普通线性层 | 24/48 | 已合并的权重可以直接用，没合并就会漏掉非零分支 |

[严格加载](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Module.html#torch.nn.Module.load_state_dict)能检查字段是否对上。这里整层字典能严格加载，接收方也拿到了形状正确的张量，但它不知道文件里的权重是否已经包含一份增量。这个例子检验的是指定实现和交付路径，不能把 8/48 当作实际服务发生故障的概率。

下载[权重读回复算包](/labs/adapter-reload/adapter-reload.zip)，解压到新目录，在有 `labs` 文件夹的那一层用 Python 3.12 或更新版本运行。默认只读存档，无需安装模型框架。

~~~powershell
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --path adapter
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --fixture challenge --transposed --float32
~~~

第一条的 `matches` 为 `false`，说明确实找到了不符合“一份增量”的条件。第三条检查三维输入，五次观察都只有第三个输入露出差异。另行下载固定源和重做保存的步骤写在包内 `README.md`。这项扩展只测试线性层的前向与读回，不能据此声称可以从该文件接续优化器或恢复训练。

<details class="check-question"><summary>第二次切到评估，15 会继续涨到 20 吗？</summary>

这组记录里不会。第一次读入时就多算了一份。进入评估后，额外那份改由权重承担。再次进入评估时，层内标记已经为真，不会再加一次。

</details>

<details class="check-question"><summary>增量配错误基座，为什么还有一行能对上？</summary>

改坏的权重只乘输入的第一个坐标。输入 (0, 1) 的第一个坐标是 0，所以这一行看不出错误。其余三行都受影响。

</details>

<details class="check-question"><summary>普通线性层为什么有一半条件符合？</summary>

B 为零就占了 16 组。余下 32 组里，有 8 组在保存前已经合并。两部分合计 24 组。换一种条件安排，这个比例也会变。

</details>
