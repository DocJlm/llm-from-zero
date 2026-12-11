---
id: model-minimax-m4
title: MiniMax M4 怎样从长历史里提前选出下一批要读的块
description: 从一次长会话的解码入手，拆开 MSA2 的共享 KV、两层前瞻、视觉位置与专家训练，并核对模型和存储引擎的发布状态。
kind: model
part: MiniMax 与长上下文
order: 386
family: MiniMax M4
versions:
  - MiniMax M4，2026 年 12 月 4 日发布文与技术报告
  - MSA2 与 MFlashKV，模型架构及 12 月 7 日公开的存储引擎
sourceChecked: 2026-12-11
prerequisites:
  - id: course-inference-cache-allocation
    title: 请求长短不同，缓存怎样分格子
    link: /zh-cn/course/13-inference-deployment/cache-allocation
  - id: model-minimax-m3
    title: MiniMax M3 到 M3.1
    link: /zh-cn/models/minimax-m3
related:
  - paper-mflashkv
  - lab-lookahead-kv
  - paper-minimax-msa
  - resource-memory-ledger
sources:
  - title: MiniMax M4 官方发布文
    url: https://www.minimax.io/blog/m4
    version: 2026-12-04，总参数、激活参数、上下文、强化学习与权重发布说明。
  - title: MiniMax M4 技术报告
    url: https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/docs/MiniMax_M4_Technical_Report.pdf
    version: d9eb072e，第 4–9 页的架构、视觉通路和训练说明。
  - title: MiniMax M4 发布仓库
    url: https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/README.md
    version: d9eb072e，Release Status 与实际文件树。
  - title: MFlashKV 系统报告
    url: https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf
    version: bb41d635，第 12、15、21–23 页，提前取数、页布局与服务测试。
---

# MiniMax M4 怎样从长历史里提前选出下一批要读的块

设想你把一份产品手册交给助手。第一轮请它找接线图，第二轮补充一张现场照片，第三轮问某个接口的工作温度。解码器生成下一个词时，可能需要手册前面的描述，也可能需要刚刚添进来的内容。删掉当前没用到的历史，下一轮就可能要重新计算；全部留在昂贵的高速显存里，又会挤掉其他会话。

M4 的做法分两步。模型先给出这一层要访问的历史块号；服务系统根据块号决定哪些数据已经在显存里、哪些要从别处取回。把这两步分开，才能回答两个不同的问题：模型选对历史了吗？选中的历史按时到达了吗？

## 多少参数要存，每次又用多少？ {#active-and-resident}

作者给出的 M4 规模是总参数 2.74 万亿，每个 token 激活约 660 亿，上下文窗口为一百万 token。混合专家模型为不同输入选择部分前馈专家。假设为粗算而把每个参数统一按两字节计，总权重约为 5.48 TB；用 660 亿乘两字节得到的只是所选参数量的换算。要服务后续会选择其他专家的 token，系统还得能够访问那些专家的权重。这两笔计算均未包含会话的 KV 缓存、量化元数据或运行缓冲区。[官方发布说明](https://www.minimax.io/blog/m4)

稀疏注意力另做一次选择，决定到哪些历史位置取信息。前馈路由选**参数**，注意力索引选**上下文块**。训练时图 3 还把文本的 token-choice 与视觉 token 的分块 expert-choice 分开画：前者从 token 看应去哪些专家，后者从专家看应接收块内哪些视觉 token。[报告图 3](https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/docs/MiniMax_M4_Technical_Report.pdf#page=5)

## 为什么提前两层就知道要读什么？ {#two-layer-selection}

在 M3 的 MSA 中已经有索引分支和主注意力分支。M4 的 68 个注意力层都用 MSA2。报告比较了两种相同的名义预算：选 16 个 128-token 大块，或选 128 个 16-token 小块，乘起来都是 2,048 个位置。小块能更细地选取分散的内容。选择仍要遵守因果边界，并保留首块与局部块；短前缀里也未必已经有足够多的候选块。[M3 的选块方法](../papers/minimax-msa) · [M4 报告第 6 页](https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/docs/MiniMax_M4_Technical_Report.pdf#page=6)

假设现在要算从零编号的第 6 层。等第 6 层输入准备好了再选块，取数时间就跟在选块之后。M4 把**第 4 层完成注意力、尚未进入专家子层**的残差送给第 6 层自己的索引器。索引器用第 6 层的归一化和参数给历史块打分。第 6 层随后直接在这个集合上算主注意力，主分支的查询仍来自第 6 层自己的输入。第 0、1 层没有上上层，使用各自的当前输入。

为什么这种提前能够成立？它改变了模型的计算和训练。训练时用于索引的早期残差会截断这条支路向主干的梯度；作者用主路的注意力分布教索引器保留相关块。推理时，系统拿到的是这个模型将实际使用的块号。取回数据可以和中间的计算重叠。若一批缺块读完所需的时间超过窗口，主路照样要等。[报告第 7 页式 6](https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/docs/MiniMax_M4_Technical_Report.pdf#page=7) · [用临时文件重演一次缺块](../labs/lookahead-kv#cache-walk)

## 一块历史为什么正好是 4 KiB？ {#one-kv-page}

主路里，128 个查询头共用一个 KV 头。对一个历史位置，模型保留一份 256 维向量。键使用全部坐标，其中 64 维参与旋转位置编码；作为值时，取其余 192 维。这样的布局使键和值可以共用同一份存储。按系统报告的 FP8 主路布局，16 个位置占 $16\times256\times1=4096$ 字节，恰好一页。某一查询选中 128 个已有历史块，也只有**缺失**的块需要从 SSD 读取。[模型报告式 1](https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/docs/MiniMax_M4_Technical_Report.pdf#page=5) · [存储报告图 9](https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf#page=15)

索引分支保留另一份较小的表示。按图 9，压缩前一块的 16 个索引键各有 128 个 FP16 坐标，合计 16×128×2 = 4,096 字节。四个连续索引键池化为一个，每块留下四个压缩键，各占 72 字节，共 288 字节。主路依然在选中的块中使用原位置。拿 4,096 除以 288 约为 14.2，对应图 9 所列索引的压缩前后大小；计算主路缺块的读流量仍要用每块 4,096 字节。作者的每 GB 成本和每秒输出速度如何度量，见[固定负载与延迟门槛的对读](../papers/mflashkv#latency-gate)。

## 一张图和五帧视频各占几个位置？ {#vision-frame-pairs}

给出一张已缩放至 56×84 像素的图片。M4 把静态图复制成两帧，成对送入视觉通路。14×14 的空间块先得到 $4\times6=24$ 个位置；32 层视觉 Transformer 编码后，再把相邻的 2×2 位置合并，因此只向语言模型交付六个视觉嵌入。它们与文字嵌入一起进入共享解码器。

若同一视频片段有五帧，大小相同，最后一帧要重复一次，形成三对。每对贡献六个位置，总数为 18。这里数的是融合后的视觉位置；每张图或每个压缩帧的边界标记和题目文字还会占用输入长度。图 4 中不同视觉片段间有注意力边界，分段不能随意跨过去配对。[报告图 4 及第 8–9 页式 8](https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/docs/MiniMax_M4_Technical_Report.pdf#page=7)

### 两段各三帧，能按连续六帧计数吗？ {#separate-pairs}

两段三帧视频中间插一句文字，每帧仍为 56×84。把第一次采样的三帧记成 A、B、C，第二次记成 D、E、F。先按段配对，再算视觉嵌入。

<details class="check-question"><summary>同样是六帧，为什么会相差六个视觉位置？</summary>

连续六帧在同一段里，配成 AB、CD、EF，共三对，得到 18 个位置。若中间有文字，两段要各自补齐。第一段配成 AB、CC，第二段配成 DE、FF，共四对，得到 24 个位置。两次都只数视觉嵌入，不含文字和边界符。

更一般地，每个奇数长度的片段都要重复一帧。六帧拆成任意非空片段时，若其中有 $q$ 段是奇数长度，配对数就是 $(6+q)/2$。这个算式还要遵守[固定报告中片段的上限与边界](https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/docs/MiniMax_M4_Technical_Report.pdf#page=8)。

</details>

<details class="check-question"><summary>选中 128 块，已有 96 块在显存，还要取回多少字节？</summary>

假定块号互不重复，余下的主路块全部需要从存储读取。缺 32 块，每块 4,096 字节，合计 131,072 字节，即 128 KiB。把 128 个索引块都算一遍得到的是 $128\times288=36{,}864$ 字节，不能用它替代 32 个主路缺块的大小。可以到[临时文件实验](../labs/lookahead-kv#cache-walk)逐步数命中与缺失。

</details>

<details class="check-question"><summary>提前两层选块，最前面的两层向哪里取更早的残差？</summary>

从零编号的第 0、1 层没有相隔两层的前驱，直接用本层输入。到第 2 层才有第 0 层的中间状态可取。这条支路提前给出块号，主路的查询仍要等本层输入准备好。块号早到，也不保证数据已经到齐。

</details>

## 训练图里的 28 位专家在什么时候起作用？

架构图里的专家是一次前向计算中的参数块。后训练图里的 28 个领域专家是分别训练的策略模型。作者先从监督微调起步，在不同领域开展强化学习，再让多个教师在学生当前策略产生的轨迹上提供训练信号，把能力集中到一个模型。图 2 右半的实线连接已有实验点，虚线伸向尚待验证的计算规模。后训练用了多少计算，也要记清分母：发布文把 M4 强化学习计算量表为预训练计算量的约 20%；另一个 30–40% 的说法指研发总计算中强化学习与评测合计的占比。[报告图 2](https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/docs/MiniMax_M4_Technical_Report.pdf#page=4) · [作者的计算预算口径](https://www.minimax.io/blog/m4)

## 报告、系统代码和权重从哪里取得？

12 月 4 日的发布文给出服务入口及技术报告；12 月 7 日公开的是 MFlashKV 的存储引擎代码，该仓库根目录标注 MIT 许可。12 月 11 日核对的 M4 模型仓库在 Release Status 中仍把权重列为后续发布，所核文件树提供报告与配图。想先复核本文，可以从原报告算页大小、在 CPU 上重演缓存替换。测试真实 M4 的生成质量则需要对应权重或有权限的模型服务。[模型仓库的发布状态](https://github.com/MiniMax-AI/MiniMax-M4/blob/d9eb072eccf724f68ad96c53d0a57cd887d4843c/README.md#release-status) · [引擎代码许可](https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/LICENSE) · [MFlashKV 发布说明](https://www.minimax.io/blog/mflashkv-open)
