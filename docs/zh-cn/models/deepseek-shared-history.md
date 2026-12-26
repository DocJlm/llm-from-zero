---
id: model-deepseek-shared-history
title: DeepSeek V4 到 V4.1，哪一层留下了这段历史
description: 从七个位置的选块实验读懂局部窗口、全局缓存和候选索引，逐项核算 V4.1 Flash 每词元 890 字节的适用范围。
kind: model
part: 长上下文与推理资源
family: DeepSeek
versions: ["DeepSeek-V4-Flash 与 Flash-Base", "DeepSeek-V4-Pro 与 Pro-Base", "DeepSeek-V4.1-Flash、1017 与 1214"]
order: 391
sourceChecked: 2026-12-26
code: labs/14-deepseek-mechanisms/shared_history.py
prerequisites:
  - id: course-inference-kv-cache
    title: 留下 K/V 以后，哪些计算可以省下来
    link: /zh-cn/course/13-inference-deployment/kv-cache
related: [lab-tool-queues, paper-flash-task-time, model-deepseek-v3, paper-deepseek-v3, course-hybrid-attention, lab-deepseek-mechanisms, resource-memory-ledger]
sources:
  - title: DeepSeek-V4.1-Flash-1214
    url: https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/1589ebaad349c28fa53ee02584ff0b48c1728522/README.md
    version: 1589ebaa，12 月 26 日增核模型卡、配置、索引与提示编码。旧版缓存复算沿用 12 月 11 日记录。
  - title: DeepSeek-V4.1-Flash-1017
    url: https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/model.safetensors.index.json
    version: 08c8657f，分片归属与文件摘要
  - title: DeepSeek-V4 技术报告
    version: arXiv v1，图 3、4 与第 24–25 页
    url: https://arxiv.org/pdf/2606.19348v1
  - title: DeepSeek-V4.1-Flash 技术报告
    version: 314113f8，图 4、5 与第 21–23 页
    url: https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/314113f8a7dadb388215396ba5fbee2c610a04d6/DeepSeek_V41_Tech_Report.pdf
  - title: DeepSeek-V4.1-Flash 推理实现
    version: 314113f8，候选块、窗口与跨层索引
    url: https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/314113f8a7dadb388215396ba5fbee2c610a04d6/inference/model.py
---

<script setup>
import CandidateBlockTrace from '../../.vitepress/theme/components/CandidateBlockTrace.vue'
</script>

# DeepSeek V4 到 V4.1，哪一层留下了这段历史

读到一本长书的最后一句，模型想回头查第一章的一句话。要查得到，至少得有两样东西：某处还留着那段话的表示，这一层也知道该去读哪个位置。DeepSeek 在 V4 到 V4.1 的演进中，分别改变了**保存历史**和**寻找历史**的做法。先把长书缩到七个位置，看看两种操作怎样分开。

## 一个块入选，里面哪几个位置能读？ {#which-positions}

想先试试逐个位置选择，可以回到 [V3.2 的四字实验](../papers/deepseek-v32#first-slot)。那里索引器直接选词元。下面把选择单位换成块，块内的词元还得逐个核对时间边界。

位置从 0 编号，每两个位置组成一块。第一层按块内已出现位置的最高分挑块，并给最新可见位置所在的块留一个名额。下一层在候选池内重新打分，按分数从高到低取前两项。它给位置 0 到 6 的分数依次是 **2、6、12、11、9、4、5**。试着先只看到位置 4，再把“保留最新位置所在块”取消，观察结果。

<CandidateBlockTrace />

默认已看到五个位置。第一层的前三块最高分是 10、8、1。最新位置 4 在块 2，要留一个名额，另一席给块 0。名单上这两块覆盖 0、1、4、5；位置 5 此刻尚未出现，所以能读的只有 0、1、4。第二层在这三项里选到 4、1。取消保留条件后，块 1 能进候选池，第二层才有机会选到分数最高的 2、3。块的掩码和因果可见范围，少用一个就可能读错。

V4.1 的真实配置把这个过程放大为最多 2,048 块，每块 8 个位置。后续负责重新选位置的层，最多从这 16,384 个候选位置中取 512 个。示例实现先得到分数，再套候选掩码；这个小实验可以检查选择结果，测实际加速还要看部署时用的算子。[图 5 与候选池说明](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/314113f8a7dadb388215396ba5fbee2c610a04d6/DeepSeek_V41_Tech_Report.pdf#page=11) · [保留最新块的实现](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/314113f8a7dadb388215396ba5fbee2c610a04d6/inference/model.py#L563-L612)

## 从 V3 的一个向量到 V4 的一组位置 {#compressed-groups}

[V3 的潜在注意力](./deepseek-v3)压缩的是每个历史位置要存的表示。V4 又改变了全局记录的条数。**压缩稀疏注意力（CSA）**先按组生成压缩条目，再根据当前查询挑一部分；**高度压缩注意力（HCA）**用更大的组，直接读已经完成的压缩条目。这两种层还会读最近一段未经分组压缩的局部窗口，保留近处的细节。

“四个词元一条记录”描述条目生成的频率。长度为 3 时第一组尚未完成；长度为 4 时可以读第一条；长度为 7 时仍只有一条完整记录。CSA 构造相邻记录时还可以使用重叠的输入。HCA 的大组为 128 个词元。在输出序列中，组的编号、局部窗口的槽号和词元原来的绝对位置各有自己的含义。[V4 图 3](https://arxiv.org/pdf/2606.19348v1#page=9) · [V4 图 4](https://arxiv.org/pdf/2606.19348v1#page=11)

| V4 语言主干 | 仅局部窗口 | CSA，压缩比 4 | HCA，压缩比 128 | 合计 |
| --- | ---: | ---: | ---: | ---: |
| Flash | 2 | 21 | 20 | 43 |
| Pro | 0 | 30 | 31 | 61 |

这两行来自发布配置与主干权重索引；同名 Base 配置也给出对应的压缩表。配置末尾还有供附加预测层使用的条目，数主干时须按声明的主干层数截取。V4 Flash、Pro 的报告训练量分别为 32 万亿、33 万亿词元。层数、训练量和一次生成时要访问的历史条数，回答的是三个不同的问题。[Flash 配置](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash/blob/60d8d70770c6776ff598c94bb586a859a38244f1/inference/config.json) · [Pro 配置](https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/b5968e9190ef611bbf34a7229255be88a0e937c1/inference/config.json) · [训练设置](https://arxiv.org/pdf/2606.19348v1#page=25)

## 第 25 层向谁借键值，向谁借位置？ {#two-owners}

V4.1 Flash 把全局键值和入选位置分开复用。以零为起点，在 40 个主干层中，最初两层只读局部窗口。第 2、8、14、20 层能写一份新的全局主键值和用于打分的索引键，也能选位置。第 24、28、32、36 层能用新的索引查询重选位置。其余 30 层沿用最近一次的选择。即使沿用了名单，各层仍要计算自己的主查询与局部窗口，再算自己的注意力输出。

| 走到哪一层 | 当前全局键值由哪层写入 | 当前入选位置由哪层计算 |
| --- | ---: | ---: |
| 20 | 20 | 20 |
| 23 | 20 | 20 |
| 24 | 20 | 24 |
| 25 | 20 | 24 |

沿表往下走，到了第 24 层，历史内容还在原处，重新打分已经可以让模型选择另一段话。这就是报告图 4 中 Full、Reuse、Reindex 三种角色所做的事。在这个家族里，“复用索引”具体指复用选中的位置编号；“复用索引键”指复用拿来打分的向量。[固定配置](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/314113f8a7dadb388215396ba5fbee2c610a04d6/inference/config.json) · [报告图 4](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/314113f8a7dadb388215396ba5fbee2c610a04d6/DeepSeek_V41_Tech_Report.pdf#page=10)

## 890 字节从哪几项加出来？ {#bytes-per-token}

主键值的一条记录含 512 个四位数，每 16 个数另存 1 字节尺度，共 $512/2+512/16=288$ 字节。配套索引键含 128 个四位数，每 32 个数存 1 字节尺度，共 $128/2+128/32=68$ 字节。一套完整条目合计 356 字节。四个写入层中，三个每两个词元新增一套，一个每词元新增一套。因此，长度为 $N$ 时，紧凑存放的全局数据量是：

$$
356\left(3\left\lfloor N/2\right\rfloor+N\right)\text{ 字节。}
$$

对偶数长度，每词元恰好 890 字节；取三个词元，实际有六套完整条目，共 2,136 字节。取 $2^{20}$ 个词元，则共 890 MiB。这份账只算全局缓存中的紧凑数据。另算设备预算时，还要计局部窗口、权重、对齐和运行缓冲。作者参考程序的原地量化分支会把量化结果还原为原张量类型再写回，直接查看这个示例进程的显存会得到另一份数字。[量化实现](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/314113f8a7dadb388215396ba5fbee2c610a04d6/inference/kernel.py) · [资源账本](../resources/memory-ledger)

V4.1 报告把语言主干规模记作 552B，并分别给出预填时每词元 8B、解码时 16B 的激活参数。训练用了 45 万亿词元，最终语料中纯文本对多模态的词元比为 7∶1；到累计 34 万亿词元时，训练长度从 64K 扩到 1M。训练用过的序列长度、推理时的缓存成本、某一长度下的答题质量，需要分别测量。[报告第 21–23 页](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/314113f8a7dadb388215396ba5fbee2c610a04d6/DeepSeek_V41_Tech_Report.pdf#page=22)

<details class="check-question"><summary>第六个词元到了，为什么全局缓存增加了 1,424 字节？</summary>

从五变六时，三个两词元一组的层都完成了新的一组，逐词写入的层也多一条。新增四套，每套 356 字节。再从六变七时只新增一套。

</details>

## 同名的 48 份文件可以沿用吗 {#flash-files}

准备换到 1214 版，硬盘上已经存了 1017 版。两边都有 48 个权重文件，名字从第一份排到第四十八份。只检查文件名就跳过下载，会在哪里出错？

先对照[最初的 V4.1 Flash](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/314113f8a7dadb388215396ba5fbee2c610a04d6/model.safetensors.index.json)和 [1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/model.safetensors.index.json)。两份索引的字节相同。索引说的是“这个名字的张量在哪个文件里”。发布平台为同名权重文件给出的内容摘要却有 48 处不同。目录没有改，目录指向的内容可以变。

再打开 [1214 的索引](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/1589ebaad349c28fa53ee02584ff0b48c1728522/model.safetensors.index.json)。键名仍是原来的 96085 个。试找 `vision.blocks.0.norm1.weight`，它从第 1 份移到第 3 份。同一个视觉块里的另外七项也一起移动了。32 个视觉块各有 8 项，合计 256 项换了位置。按块号从零开始数，第 31 块在第 34 份。第一个文件减小了，索引声明的张量总字节数却一直是 510286023000。

<details class="check-question"><summary>只更新这 256 项涉及的文件，其余文件可以照旧用吗？</summary>

从 1017 到 1214，对照平台列出的 48 个同名文件，内容摘要仍然全部不同。即使只看大小，有 15 个长度没变的文件也换了摘要。要续传或复用，先固定目标版本，再按相应内容摘要逐个核对。这里比较的是发布清单和索引，没有读取全部张量数值。

</details>

最后对照[配置](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/1589ebaad349c28fa53ee02584ff0b48c1728522/config.json)和[推理主文件](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/1589ebaad349c28fa53ee02584ff0b48c1728522/inference/model.py)。这两份文件在所查三版中各自相同。1214 的[提示编码说明](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/1589ebaad349c28fa53ee02584ff0b48c1728522/encoding/README.md#L57-L66)却多了一条重要条件。编码后的提示对象随身带着模板符号的边界信息，转成普通字符串就丢掉了。两份日志显示同一句话，还得核对最后送入模型的编号。

[1214 发布文](https://api-docs.deepseek.com/news/news261214/)还提到并行调用工具节省等待。模型缓存、任务排队和文件分片是三本不同的账。接着读[耗时图的横轴](../papers/flash-task-time#read-frontier)，用[排队实验](../labs/tool-queues#queue-demo)试着只改变开工顺序。

[下载选块与字节复算包](/labs/shared-history/shared-history.zip)。解压后在包根目录运行 `python labs/14-deepseek-mechanisms/shared_history.py --visible 5 --blocks 2 --tokens 3`。再加 `--unpin`，可以比较候选规则的影响。
