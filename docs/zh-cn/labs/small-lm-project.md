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

## 5 公开语料：先确认处理差异存在

`source-lock-v1.json`固定TinyStories原版来源。上游全文没有随ZIP再分发；若要复做，需要约1.94GB下载量以及额外的转换/准备存储。完整命令在`PUBLIC-DATA-README-v1.md`，依次执行acquire、convert、prepare和独立verify，不能把一小段范围响应称作整文件。

固定规则取原train前20,000篇、原valid前2,000篇，按规范正文hash与固定salt分桶。独立重建得到训练15,902、验证4,098、确认2,000篇，未检测到精确副本，两训练流逐字节相同。

因此本次效果比较未启动。包内`research/small-lm-project-public-intake-v1/study-material.json`是这次已完成材料检查的记录，不是你任意新运行的身份。新数据或新准备版本应保存自己的manifest和决定；不能只改一个布尔字段放行，程序还会核实际两训练流是否相同。

这不说明去重普遍无效。若另做人工重复或改语料，先创建新问题和协议，保留本次停止结果。来源前缀偏差、近重复和未知生成关联也不能被一个精确去重成功标记消除。

## 6 单卡与多卡先做工程窗口

单GPU研究结构微批16、累积2、长度256，每更新8192个目标；四GPU每rank微批4、累积2，仍为8192。模型参数和Adam状态在每张卡保留完整副本，不是简单除以4。

`DISTRIBUTED-README-v1.md`给出单设备和torchrun入口。四卡路径要求支持NCCL的Linux/CUDA环境；Windows有CUDA不等于具备该通信后端。工程用途只使用原创fixture，GPU要求显式停在1—4次更新；研究用途另需冻结、非退化的公开材料。前几个微批的前向和反向都置于no_sync，最后一次同步；不同有效标签数时必须重新推导分母。

参考双CPU Gloo运行在设备初始化失败，零更新、没有完成分布式恢复。六个单进程算术/计分/摘要/条件检查通过，不能补写成通信通过。CUDA/NCCL、容量、性能与恢复要在相应后端上执行短程验证；这些是完整实验设计的一部分，不默认租卡或购买算力。

## 7 看清交付内容与下一项研究

ZIP包含当前原创源码、原创原件、数据准备参考、CPU检查点与报告、八份完整生成、原Gloo失败记录、公开来源锁与选定回执、许可和来源说明。它不包含上游全文、派生公开文本/训练流、依赖、虚拟环境；22,000条选择身份、完整制作台账和更多历史版本仍保留在完整仓库。

`PROJECT-REPORT-v1.md`把主张和证据逐项对应。复查时从一个具体问题出发：标签有没有重复计数、恢复有没有重复计算工作量、生成是否隐藏了错误字节、效果比较是否真的形成差别。不要为了一张全绿表而重新解释失败。

本项目可证明规定范围内的工程行为与材料停止条件，不能证明去重的普遍作用、可用语言能力或所有设备上的一致性。把这些边界写清，再选择下一项值得投入的新研究。
