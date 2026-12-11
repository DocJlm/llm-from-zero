---
id: lab-small-language-model-project
title: 从原始短文走到可复查的小语言模型项目
description: 准备两种训练流，运行受限CPU训练和磁盘恢复，保存全部生成与计分，再核公开子集的停止条件和单卡多卡设计。
kind: lab
part: 独立研究实验
hardware: "CPU 小模型训练与恢复；单 GPU、多 GPU 为扩展设计"
order: 135
prerequisites:
  - id: course-small-language-model-project
    title: 从原始语料训练一个能复查的小语言模型
    link: /zh-cn/course/17-independent-research/small-language-model-project
  - id: course-debugging-training-loop
    title: 模型为什么不学习：从一小批数据开始排查
    link: /zh-cn/course/04-neural-networks/debugging-a-training-loop
related:
  - lab-tinystories-audit
  - course-language-model-evaluation
  - course-training-plan-and-recovery
  - model-pythia
  - paper-pythia
goals:
  - 从原始文件重建规范正文、精确组、编号流和偏移
  - 核对连续12次与5加7恢复的完整状态和实际新增工作量
  - 保存全部固定提示的字节输出并解释严格解码失败
  - 在公开训练条件相同时停止效果比较
  - 说明单卡与多卡的目标预算、恢复边界和未执行部分
code: labs/121-small-lm-project/README.md
sources:
  - title: PyTorch 2.7 分布式通信
    url: https://docs.pytorch.org/docs/2.7/distributed.html
    version: 文件初始化节选，要求新路径并清理临时文件
  - title: PyTorch 2.7 DistributedDataParallel
    url: https://docs.pytorch.org/docs/2.7/generated/torch.nn.parallel.DistributedDataParallel.html
    version: no_sync 的前向与反向范围，另用工程材料实测两进程
  - title: PyTorch 2.7 存档格式
    url: https://docs.pytorch.org/docs/2.7/notes/serialization.html
    version: 采用对象描述和独立存储分开的段落，文件差异取自本实验
  - title: TinyStories固定原版来源
    url: https://huggingface.co/datasets/roneneldan/TinyStories/tree/f54c09fd23315a6f9c86f9dc80f725de7d8f9c64
    version: 数据卡和原版文件身份；上游全文不在练习包中
  - title: PyTorch随机性与恢复
    url: https://github.com/pytorch/pytorch/blob/v2.9.1/docs/source/notes/randomness.rst
    version: 指定选段与实际CPU检查；不承诺跨版本或设备逐位相同
  - title: RFC3629 UTF-8
    url: https://www.rfc-editor.org/rfc/rfc3629
    version: 第3和4节；字节序列与合法解码的区别
---

<script setup>
import ProjectWalk from '../../.vitepress/theme/components/ProjectWalk.vue'
</script>

# 从原始短文走到可复查的小语言模型项目

这个实验从原始短文开始，保留来源、规范化和精确分组，再把编号流接到原创decoder、训练、恢复、计分与生成。CPU部分是已经实际运行的工程检查；公开材料没有形成去重差异，效果比较按原协议停止。两种结果都要交付，不能只留看起来顺利的那条路径。

## 1 下载后先选择自己的检查范围

取得[Lab121可运行练习包](/labs/121-small-lm-project/small-lm-project-v3.zip)，解压后保留`labs`和`research`目录结构，从解压根目录运行。先读`START.txt`和`labs/121-small-lm-project/README.md`。

数据准备与独立重建只需Python标准库。训练和生成使用你已有的独立PyTorch环境，先在同一终端运行下面的检查，确认解释器与Torch来自预期环境：

~~~powershell
python -c "import sys, torch; print(sys.version); print(torch.__version__)"
~~~

参考CPU产物使用Python3.13.7、PyTorch2.9.1+cpu。完整状态身份会检查版本；如果环境不同，可以从原始材料在新目录生成自己的数据与检查点，不要把它直接称为参考轨迹的逐位复现。包内保存的结果仍可直接阅读，无需为了看报告重复训练。

还可以分别下载[配置](/labs/121-small-lm-project/profiles-v1.json)、[生成方案](/labs/121-small-lm-project/generation-plan-v1.json)、[公开材料停止记录](/labs/121-small-lm-project/study-material.json)、[综合报告文本](/labs/121-small-lm-project/project-report-v1.txt)和[文件校验值](/labs/121-small-lm-project/SHA256SUMS.txt)。单独JSON不是完整训练包，停止记录也不是任意新材料的运行许可。

## 2 从原件准备两条训练流

原创集合有24篇基础短文、12来源组和6个故意副本，共30条原件。每条都有ID、来源组、角色、原路径和SHA。相同来源组跨角色、原件字节改变或非法UTF-8都会被拒绝。

输出目录必须不存在：

~~~powershell
python -X utf8 labs/121-small-lm-project/prepare_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --output labs/121-small-lm-project/results/my-data
python -I -X utf8 labs/121-small-lm-project/verify_prepared_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --prepared labs/121-small-lm-project/results/my-data --output labs/121-small-lm-project/results/my-data-audit.json
~~~

准备器只统一NFC、换行和首尾LF，原SHA与规范正文SHA分开。train-retain保留22篇，train-dedup保留16篇，验证和工程test各4篇。两套评估材料共用，不因为训练去重而另换题。

独立程序不导入生产准备器，从原件重建规范组、流与偏移。结果包含四组JSONL、uint16流和偏移，以及tokenizer、report、manifest，共15文件。它能核这次准备行为，不能证明作者已经看过的工程test是未见科学评测。

## 3 运行连续与恢复对照

CPU档2层32维、context32，实际34,784参数。每次取4个完整窗口，128个目标，计划12次更新。AdamW状态、学习率位置和独立采样器一起保存，不能只拷权重。

先把本次准备manifest的身份保留下来，再运行连续12次和前5次：

~~~powershell
$lab121DataSha = (Get-FileHash 'labs/121-small-lm-project/results/my-data/manifest.json' -Algorithm SHA256).Hash.ToLowerInvariant()
python -X utf8 labs/121-small-lm-project/train_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --output labs/121-small-lm-project/results/my-continuous
python -X utf8 labs/121-small-lm-project/train_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --output labs/121-small-lm-project/results/my-prefix --stop-after 5
~~~

读取写入时保存的检查点身份，在新目录继续到12。原计划仍是12步，不能把前一段学习率计划改成5步。去重条件另外运行：

~~~powershell
$lab121CheckpointSha = (Get-Content 'labs/121-small-lm-project/results/my-prefix/checkpoint-000005.json' -Raw | ConvertFrom-Json).sha256
python -X utf8 labs/121-small-lm-project/train_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --output labs/121-small-lm-project/results/my-resumed --resume labs/121-small-lm-project/results/my-prefix/checkpoint-000005.pt --resume-sha256 $lab121CheckpointSha
python -X utf8 labs/121-small-lm-project/train_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --output labs/121-small-lm-project/results/my-dedup --condition dedup
~~~

专用审计会比较状态和下一批窗口，并核字节/EOS分母。它含本原创fixture的计数断言，不能不改协议就当作任意语料的验收器：

~~~powershell
python -X utf8 labs/121-small-lm-project/audit_cpu_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --continuous labs/121-small-lm-project/results/my-continuous --prefix labs/121-small-lm-project/results/my-prefix --resumed labs/121-small-lm-project/results/my-resumed --dedup labs/121-small-lm-project/results/my-dedup --output labs/121-small-lm-project/results/my-cpu-audit
~~~

既有参考中，连续与恢复的完整状态及下一批窗口相同。四段新增更新为12、5、7、12，共36次；恢复段保留的前5步历史不再次算成新工作。数据、代码、配置、环境或预期身份不匹配时，保留错误，另建版本，不覆盖参考目录。

## 4 先看分母，再保存完整生成

参考验证765字节、工程test747字节，各有4个EOS。字节总NLL除以字节数和ln2得到bpb，EOS另报。两模型test约7.9123/7.9127 bpb，仍高于共同unigram的5.8211；基线读过完整规范训练材料，模型每份只呈现1536个目标，这不是同等投入的算法比较。

生成用最终12步检查点和预先固定的四提示。下面从你刚创建的两条件结果生成，所有输出都保存：

~~~powershell
$lab121RetainSha = (Get-Content 'labs/121-small-lm-project/results/my-continuous/checkpoint-000012.json' -Raw | ConvertFrom-Json).sha256
$lab121DedupSha = (Get-Content 'labs/121-small-lm-project/results/my-dedup/checkpoint-000012.json' -Raw | ConvertFrom-Json).sha256
python -X utf8 labs/121-small-lm-project/generate_v1.py --checkpoint labs/121-small-lm-project/results/my-continuous/checkpoint-000012.pt --expected-sha256 $lab121RetainSha --plan labs/121-small-lm-project/generation-plan-v1.json --output labs/121-small-lm-project/results/my-generation/retain
python -X utf8 labs/121-small-lm-project/generate_v1.py --checkpoint labs/121-small-lm-project/results/my-dedup/checkpoint-000012.pt --expected-sha256 $lab121DedupSha --plan labs/121-small-lm-project/generation-plan-v1.json --output labs/121-small-lm-project/results/my-generation/dedup
python -X utf8 labs/121-small-lm-project/audit_generation_v1.py --results labs/121-small-lm-project/results/my-generation --retain-checkpoint labs/121-small-lm-project/results/my-continuous/checkpoint-000012.pt --dedup-checkpoint labs/121-small-lm-project/results/my-dedup/checkpoint-000012.pt --output labs/121-small-lm-project/results/my-generation-audit.json
~~~

生成屏蔽BOS/PAD后重新归一化，温度1、最多32次采样。每步窗口、丢弃的历史数量、完整模型概率与采样概率分别记录。严格UTF-8失败时保留原字节与错误位置；替换字符预览不是原文本。

包内8份参考输出全部为32字节、严格解码均失败，且全部轨迹已重放。可以在[课程的生成查看器](/zh-cn/course/17-independent-research/small-language-model-project)逐步回看；这不是可用中文生成的质量证据。

把后半段曲线暂时盖住，用前半段写下一个预测值和允许的误差，再揭开结果。对照[第 64 步的外推练习](/zh-cn/papers/gpt4-scaling#predict-before-reveal)，列出预测时已经知道哪些数。若看到终点后又改过公式，这次就应该记为拟合，并另留一段检验新公式。

## 5 公开语料：先确认处理差异存在

`source-lock-v1.json`固定TinyStories原版来源。上游全文没有随ZIP再分发；若要复做，需要约1.94GB下载量以及额外的转换/准备存储。完整命令在`PUBLIC-DATA-README-v1.md`，依次执行acquire、convert、prepare和独立verify，不能把一小段范围响应称作整文件。

固定规则取原train前20,000篇、原valid前2,000篇，按规范正文hash与固定salt分桶。独立重建得到训练15,902、验证4,098、确认2,000篇，未检测到精确副本，两训练流逐字节相同。

因此本次效果比较未启动。包内`research/small-lm-project-public-intake-v1/study-material.json`是这次已完成材料检查的记录，不是你任意新运行的身份。新数据或新准备版本应保存自己的manifest和决定；不能只改一个布尔字段放行，程序还会核实际两训练流是否相同。

这不说明去重普遍无效。若另做人工重复或改语料，先创建新问题和协议，保留本次停止结果。来源前缀偏差、近重复和未知生成关联也不能被一个精确去重成功标记消除。

## 6 单卡与多卡先做工程窗口

单GPU研究结构微批16、累积2、长度256，每更新8192个目标；四GPU每rank微批4、累积2，仍为8192。模型参数和Adam状态在每张卡保留完整副本，不是简单除以4。

`DISTRIBUTED-README-v1.md`给出单设备和torchrun入口。四卡路径要求支持NCCL的Linux/CUDA环境；Windows有CUDA不等于具备该通信后端。工程用途只使用原创fixture，GPU要求显式停在1—4次更新；研究用途另需冻结、非退化的公开材料。前几个微批的前向和反向都置于no_sync，最后一次同步；不同有效标签数时必须重新推导分母。

V3 里保留了首次双进程 CPU 尝试的失败记录。它停在 Gloo 初始化，更新数为零。后来在独立环境里用 V3 训练代码完成了下面的复跑。GPU 的容量、通信、性能与恢复仍需在相应设备上短程验证。

### 6.1 先对记录，再决定是否复跑 {#cpu-pair-reader}

下载[双进程 CPU 补充包](/labs/cpu-pair/cpu-pair.zip)和[校验值](/labs/cpu-pair/SHA256SUMS.txt)。把它解压到新目录，进入能看见 `labs` 的那一层。这个包自带本题用到的作者数据和代码，不用先解压主包。旧实验报告和本次补充报告分开保存。

先打开 `labs/121-small-lm-project/trace.json`，在 `history` 中找第 3 步。进程 1 第二微批从哪两个位置开始？用[课上的抽样对照](/zh-cn/course/17-independent-research/small-language-model-project#cpu-pair)选择第 2 步后、rank 1、读回状态，应该能找到 321 和 2195。切换到重设种子，再查第 1 步。两次试抽没有增加训练步数。

再看同目录下 `results/ddp-cpu-v2` 中三个子目录的 `run.json`。

| 目录 | 已完成到第几步 | 这段新增步数 | 新增目标呈现次数 |
| --- | ---: | ---: | ---: |
| continuous | 4 | 4 | 256 |
| prefix | 2 | 2 | 128 |
| resumed | 4 | 2 | 128 |

把第二列相加得到 10，哪里多算了？恢复段带回了前两步的历史。按 `new_updates` 相加才得到实际执行的 8 步。每步 64 个目标，合计 512 次呈现。任一完整轨迹仍是 4 步，且同一位置可能反复抽到。

### 6.2 让两个进程从新目录开始

使用已有的独立 CPU 环境，需 Python、NumPy 和能够创建 Gloo 进程组的 PyTorch。补充记录使用 Python 3.13.7 和 PyTorch 2.7.1+cpu。先前单进程实验用的是另一版本。可只读报告，无需替换日常环境。

~~~powershell
python -E -B -X utf8 labs/121-small-lm-project/run_cpu_pair.py --output my-pair
~~~

这行只执行一次，程序会逐段启动两个进程。输出目录必须尚不存在。若提示 Gloo 建组失败，先看 `continuous-0.stderr` 和 `continuous-1.stderr`。这次环境对照中两个版本的 `is_gloo_available()` 都返回真，其中一个却在建组时报错。不要把导入成功写成通信成功。

跑通后打开自己的 `my-pair/audit.json` 和 `my-pair/boundaries.json`，分别检查首步梯度、两个进程的下一批起点和两处状态比较。核文件先看本次同目录下的摘要。其他环境重新训练的文件无需与课堂文件有相同的摘要。参考轨迹只覆盖固定的两个 CPU 进程和同一套配置。

## 7 看清交付内容与下一项研究

V3 主包包含原创源码、原创原件、数据准备参考、单进程 CPU 检查点与报告、八份完整生成、原 Gloo 失败记录、公开来源锁与选定回执、许可和来源说明。双进程补充包另带启动器、记录和复跑所需材料，不含旧权重。两包都排除上游全文、派生公开文本和训练流、软件依赖与虚拟环境。22,000 条选择身份、完整制作台账和更多历史版本仍保留在完整仓库。

`PROJECT-REPORT-v1.md`把主张和证据逐项对应。复查时从一个具体问题出发：标签有没有重复计数、恢复有没有重复计算工作量、生成是否隐藏了错误字节、效果比较是否真的形成差别。不要为了一张全绿表而重新解释失败。

本项目可证明规定范围内的工程行为与材料停止条件，不能证明去重的普遍作用、可用语言能力或所有设备上的一致性。把这些边界写清，再选择下一项值得投入的新研究。

## 8 第四步的两个文件为什么不同 {#two-saves}

假设小周把训练分成两段，中途关机后从第 2 步接着跑。你拿到两份第 4 步的文件，一份来自连续训练，一份来自中途接续。如果它们的文件摘要不同，下一步该查什么？

先查文件各自的来历。保存时，程序给每个文件单独登记了字节数和 SHA-256 摘要，一长串字符就像这份原件的核对码。拿到文件后重新计算，和它自己的登记值比。四个原件都通过了这一步。再把两条训练路径放到一起，比较同一步的内容。

<ProjectWalk mode="steps" />

点第 2 步，再点第 4 步。第 4 步两份文件中都有 74 个成员。逐一拆开，差异只落在对象描述和序列化标识两处。例如 `lr` 这个学习率字段名，在一份描述里可以引用前面已经记过的字符串，另一份会再写一次。读回后字段值仍然相同。张量存储的 68 份内容逐一相同，模型、优化器与各进程状态也分别比较过。

反过来，只看到张量存储相同，能不能跳过其他检查？假设训练时的下一批起点变了，就算此刻权重相同，下一步也可能向别处走。这里能下结论的范围是这两条 CPU 路径、这两个时点和检查过的九项状态。

下载[综合项目复算包](/labs/project-walk/project-walk.zip)，解压后在能看到 `labs` 的目录运行。只需 Python 3.12 或更新版本，读的是保存下来的比较结果，不会重新加载权重或训练。

~~~powershell
python -B -X utf8 labs/124-research-reporting/project-walk/walk.py --part steps
~~~

<details class="check-question"><summary>第 4 步两个文件的摘要不同，要立刻判恢复失败吗？</summary>

先各自核对保存时登记的摘要。某个文件与自己的记录对不上，先停下来查文件。两份文件都能对上，再比读回的模型、优化器、下一批起点等。这次第 4 步发生的是两份不同原件读回的状态相同。

</details>

<details class="check-question"><summary>只有这份小包，可以声称刚刚载入了四份权重吗？</summary>

小包带的是原审计结果和文件信息。它能重算每段工作量，核对原来的比较记录。要亲自加载，需要对应的检查点、运行环境和文件身份。

</details>

<details class="check-question"><summary>每步 64 个目标，为什么有人算出 640 次？</summary>

他把三份末步记录的 4、2、4 加起来，重复算了接续前的两步。按实际新增的 4、2、2 步算，共 512 次。单独交付的一条完整轨迹是 4 步、256 次。

</details>
