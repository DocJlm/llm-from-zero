---
id: paper-minimax-music3
title: 带读 MiniMax Music3，模型卡上的 8B 到底数了什么
description: 从模型卡、组件清单、分片索引和文件头四处取证，手算一个语言模型的矩阵数量，再区分元素数、落盘字节与显存。
kind: paper
part: 模型架构与系统测量
order: 361
originalTitle: "MiniMax Music 3.0: Next-Generation Open-Weights, Production-Ready & Versatile Music Model"
originalUrl: https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model
sourceChecked: 2026-12-09
prerequisites:
  - id: lab-count-model-parameters
    title: 不下载模型，也能把参数数清楚
    link: /zh-cn/labs/count-model-parameters
related: [model-minimax-music3, lab-music-hierarchy, lab-count-model-parameters, resource-memory-ledger]
sources:
  - title: MiniMax Music 3.0 发布稿
    url: https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model
    version: 限架构和初始化描述。本文只分析公开技术资料和文件元数据。
  - title: 模型卡
    url: https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/README.md
    version: fbdf52fb，核对全局、局部模型量级和初始化描述。
  - title: 模块化实现的组件清单
    url: https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/modular_model_index.json
    version: fbdf52fb，按 subfolder 选择目录。
  - title: 全局模型配置
    url: https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/language_model/config.json
    version: fbdf52fb，36 层、词表、投影、归一化和输出头。
  - title: 全局语言模型索引
    url: https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/language_model/model.safetensors.index.json
    version: fbdf52fb，399 个名称与 4 份文件头逐项比较。
  - title: 连续表示主干索引
    url: https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/transformer/diffusion_pytorch_model.safetensors.index.json
    version: fbdf52fb，441 个名称与 2 份文件头逐项比较。
  - title: 另一目录的分片索引
    url: https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/qwen_7B/qwen_7B/model.safetensors.index.json
    version: fbdf52fb，只核名称和文件集合。
  - title: 固定版本的仓库元数据
    url: https://huggingface.co/api/models/MiniMaxAI/MiniMax-Music3/revision/fbdf52fbaaca799592917417eb05f1899f1255ec?blobs=true
    version: 版本、文件长度及 safetensors 摘要。聚合口径可能随平台变化。
  - title: Safetensors 文件格式
    url: https://github.com/safetensors/safetensors#format
    version: 只用长度字段、形状、数据类型和偏移定义。
---

<script setup>
import StorageLedger from '../../.vitepress/theme/components/StorageLedger.vue'
</script>

# 带读 MiniMax Music3，模型卡上的 8B 到底数了什么

你在做一张模型对照表。“规模”这一栏只能填一个数。翻开[发布稿](https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model)，看到 8B。再查[固定版本的元数据](https://huggingface.co/api/models/MiniMaxAI/MiniMax-Music3/revision/fbdf52fbaaca799592917417eb05f1899f1255ec?blobs=true)，在 `safetensors` 下找到的 `total` 却是 2,431,905,920，约 2.43B。

先别选。把列名改成“数的是哪一部分”“数什么单位”“在哪里看到的”。这三栏填完，两个数的来历就能分开了。

## 1. 先圈出 8B 后面的名词

在[模型卡](https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/README.md)里找 `Global LLM` 和 `Local LLM`。前者标为 8B，后者标为 0.6B。B 表示十亿。作者给的是两个部件各自的规模量级。还有部件在这两个名称之外。可以回到[家族专题](../models/minimax-music3#time-and-depth)看这两层分别承担什么工作。

这里还有一处值得保留的差异。发布稿把全局模型的初始化来源写作 Qwen3.5-8B，固定模型卡写作 Qwen3-8B。[公开配置](https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/language_model/config.json)中能查到 `Qwen3ForCausalLM`。这个字段告诉我们该版本声明使用哪个模型类。要确认训练第一天从哪份文件初始化，还需要训练记录。只靠类名无法裁决两个文字版本。

## 2. 把一个大目录拆成五笔账 {#component-ledger}

打开[组件清单](https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/modular_model_index.json)，找每一项里的 `subfolder`。它告诉读取程序去哪个子目录找这个组件。沿着这些路径，在固定版本里找到五个含有 Safetensors 权重文件的目录。清单还列出分词器和调度器，它们在这个版本的对应目录里没有这种文件。

先选“仅看主干”，找一找开头的 2,431,905,920。再选“仅看语言模型”，比较元素数和字节数各扩大了多少。最后把五项全选，看看是否还能用一个数据类型解释所有文件。

<StorageLedger />

只看 `transformer` 子目录的两份文件，存储元素数和类型恰好与查询时的平台摘要相同。这个目录对应连续表示主干。它和 `language_model` 是清单里的两个独立条目。即便名称里都有 Transformer，也得看完整路径。仅凭相同的数字，还无法证明平台用什么算法挑选文件。

五项合计有 **11,741,745,387 个存储元素**。这里给每份文件里实际占位置的数计一次。若两份文件保存了相同的数值，它们仍各占空间。文件头也没有告诉我们微调时哪些参数被冻结。拿这个数字填写“可训练参数量”还缺证据。

## 3. 从一张矩阵开始，把全局模型算回来 {#matrix-count}

[配置文件](https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/language_model/config.json)给出词表大小 200,000 和隐藏宽度 4,096。把输入嵌入想成一张查找表，每个编号占一行，每行放 4,096 个数。整张表就有 819,200,000 个元素。

接着找 `tie_word_embeddings`。固定配置将它设为假。再去[索引](https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/language_model/model.safetensors.index.json)查 `model.embed_tokens.weight` 和 `lm_head.weight`。两者都有记录，文件头给出的形状都为 200,000 × 4,096。这个版本要算两份。漏掉一份，就会少算 8.192 亿个数。

再看第 0 层，把同一层中的矩阵按用途分组。每个注意力头宽 128，查询有 32 个头，键和值各有 8 个头，所以查询总宽度为 4,096，键和值各为 1,024。前馈层中间宽度为 12,288。

| 一层里的对象 | 怎样计算 | 元素数 |
| --- | --- | ---: |
| 查询投影和输出投影 | 两张 4,096 × 4,096 | 33,554,432 |
| 键投影和值投影 | 两张 1,024 × 4,096 | 8,388,608 |
| 前馈层三张矩阵 | 三份 12,288 × 4,096，转置不改总数 | 150,994,944 |
| 归一化向量 | 两条长 4,096，两条长 128 | 8,448 |

一层合计 192,946,432 个。把 36 层、两张大表和最末的一条归一化向量放在一起，

$$
36\times192{,}946{,}432
+2\times819{,}200{,}000
+4{,}096
=8{,}584{,}475{,}648.
$$

还可以先不乘矩阵尺寸，只数名字。每层有 7 张矩阵和 4 条向量，36 层有 396 项。加两张表和最后一条向量，正好 399 项。若你也数出了 399 项，却把键投影当成方阵，元素总数仍会出错。名称、形状和总数需要分别比对。

## 4. 不打开几十 GB 的数值，怎样检查这笔账

[Safetensors 格式说明](https://github.com/safetensors/safetensors#format)先定义了一个 8 字节的长度字段，接着是相应长度的 JSON 文件头，后面才是数值区。文件头里有三样关键记录。

- `shape` 是各维的长度。把它们乘起来，得到这份张量有几个元素。
- `dtype` 是存储类型。这里遇到 BF16 和 F32，每个元素分别占 2 字节和 4 字节。
- `data_offsets` 给出相对数值区开头的起点和终点。起点算在内，终点不算，用终点减起点就得到占用字节数。

举个可以在纸上查错的例子。第一张表有 2 行 3 列，用 BF16，需要 12 字节，偏移写成 [0, 12)。第二条向量有 4 个数，用 F32，需要 16 字节，应接在 [12, 28)。若第二条写成 [11, 27)，单看长度仍是 16，却和前一张表重叠了 1 字节。

本篇核对的 9 份文件共有 1,012 个张量。逐项检查形状乘字宽，按偏移排序查相邻区间，再把数据区长度与文件头相加，对照仓库给出的文件总长。两份分片索引还提供了逐个名称该落在哪份文件的信息。上述核对只读取元数据和文件头，不能检验后面每个数值是否正确。

## 5. 文件名写着 48，为什么只找到 47 个

回到仓库根目录，另有一条 `qwen_7B/qwen_7B` 路径。看看它的[另一份索引](https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/fbdf52fbaaca799592917417eb05f1899f1255ec/qwen_7B/qwen_7B/model.safetensors.index.json)。文件名结尾带有 `of-00048`，索引里实际引用了从 00000 到 00046 的 47 个不同文件。这 47 个名字与固定版本这个目录中的文件集合相符。

这时可以提出两种猜想。第一种是缺了一个文件。要支持它，至少要指出索引里有哪个名字在目录中找不到。第二种是把这个目录也计入刚才五个组件。你得先指出模块清单里哪一个组件会去这里读。固定清单指向的是另一组路径。

这份索引有 446 个张量名，其中 399 个也出现在上面四份全局语言模型分片的索引里。名称相同能帮助定位对应项。要判断数值是否一样，需要再核具体形状、数据类型和内容。这里保留两套索引的边界。

## 6. 从文件大小到显存，缺了哪几项

回到[组件选择器](#component-ledger)全选。BF16 部分有 9,230,500,864 个元素，F32 部分有 2,511,244,523 个元素。把前一项乘 2、后一项乘 4，得到 28,505,979,820 字节。再加 112,128 字节的长度字段和文件头，9 份文件合计 28,506,091,948 字节，约 28.51 GB 或 26.55 GiB。两个单位的除数分别是十亿和 1,073,741,824。

这笔账只覆盖所选权重文件。它不含仓库的其他资料。换到运行时，还要问哪些组件同时在设备上、采用什么精度、缓存有多长、临时张量何时释放。即使统一按每元素两字节估计，得到的 21.87 GiB 也只是一种假设下的数据区大小。

可把[Lab142 的资源设计](../labs/music-hierarchy#full-design)和[显存账本](../resources/memory-ledger)并排看。先给每个数写上“文件记录”“按条件推算”或“运行测量”。同一个数字从表里挪到另一栏时，先检查有没有新的证据。

<details class="check-question"><summary>1. 为什么 2.43B 和 8B 可以同时出现？</summary>

固定快照里，前一个数与连续表示主干的存储元素数相符，后一个是全局语言模型的量级标记。它们指向的组件不同。

</details>

<details class="check-question"><summary>2. 形状相同的输入表和输出头为什么要数两份？</summary>

这版配置明确不绑权，两份张量各有独立的数据区记录。若换成共享存储的模型，就要重新检查。

</details>

<details class="check-question"><summary>3. 只检查张量个数，能发现把 8 个键头误读成 32 个吗？</summary>

不能。名字和张量个数可以完全不变，矩阵的行数却会变成四倍。需要核对每一项的形状。

</details>

<details class="check-question"><summary>4. 文件头和总长度都对，能证明整个文件没被改动吗？</summary>

不能。只改动数值区内的一个字节就能保留长度和头部。验证完整内容还需要可信的完整文件校验值和实际文件。

</details>

<details class="check-question"><summary>5. 取消条件编码器，为什么少了约 0.094 GiB？</summary>

它有 25,167,881 个 F32 元素。乘 4 后是 100,671,524 字节，除以 1,073,741,824 后约为 0.094。显示的是数据区。

</details>

<details class="check-question"><summary>6. 把按两字节估计的数字写进显存实测表，漏掉了什么？</summary>

首先没有证明实际加载时所有张量都用两字节。其次缺少设备分配、运行时峰值和测量条件。应留在估算栏，单列所用假设。

</details>

拿已经核出的矩阵大小去填[权重和历史缓存的两笔账](/zh-cn/course/09-modern-architectures/architecture-budgets#内存-权重与历史缓存是两份东西)。让同一组权重同时服务两份互不相关的请求。两份历史都得留下来，把文件字节简单乘二却会把共享的权重也重复计入。
