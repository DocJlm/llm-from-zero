---
id: paper-minimax-h3
title: 带读 MiniMax H3，十秒为什么要按 243 帧算
description: 从发布稿和模型卡找到同一段视频的三种长度，逐行检查帧数对齐、时长限制、尾部裁切和重叠解码。
kind: paper
part: 视频生成与系统实现
order: 360
originalTitle: "MiniMax H3: An Open Model Breaking the Boundaries Between Tasks and Modalities"
originalUrl: https://www.minimax.io/blog/minimax-h3
sourceChecked: 2026-12-09
prerequisites:
  - id: course-video-time-evidence
    title: 视频里的先后关系怎样保留
    link: /zh-cn/course/16-multimodal/video-time-evidence
related: [model-minimax-h3, lab-av-layout, course-video-generation, lab-replication-target]
sources:
  - title: MiniMax H3 发布原文
    url: https://www.minimax.io/blog/minimax-h3
    version: 原文开头与 2K 再生成说明，用于划分系统和组件的范围。
  - title: H3 模型卡
    url: https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/README.md
    version: 42ed227e，帧率、时长与 Base 的边界。
  - title: H3 视频 VAE 配置
    url: https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/vae/config.json
    version: 42ed227e，时间下采样、块长和尾部裁切。
  - title: Diffusers 中的 H3 帧数与组件属性
    url: https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/modular_pipeline.py
    version: d035dcd7，帧数函数和布局参数。
  - title: H3 布局准备
    url: https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/before_denoise.py
    version: d035dcd7，MiniMaxH3PrepareLayoutStep 的时长检查与位置数。
  - title: H3 视频自编码器
    url: https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/autoencoders/autoencoder_kl_minimax_h3.py
    version: d035dcd7，时间分块、拼接、裁切与重叠处理，限正文所列部分。
---

<script setup>
import H3FrameGrid from '../../.vitepress/theme/components/H3FrameGrid.vue'
</script>

# 带读 MiniMax H3，十秒为什么要按 243 帧算

做一个十秒的倒计时，每秒显示 24 帧。你在表格里写下 240。负责序列长度的同伴写下 243，读到编码器时又冒出一个 255。多出来的 15 帧，观众都能看见吗？

先把这三个数字各留一行。我们要找出它们分别在哪一步出现，哪些会传到下一步。读完你还可以解释，为什么把请求从 243 帧改成 244 帧，比从 227 改成 243 更可能改变计算量。

## 1. 先问清原文的主语

[发布稿](https://www.minimax.io/blog/minimax-h3)开头把时长上限和 2K 分辨率放在一起。继续读介绍高分辨率的段落，会看到作者还提到把低分辨率结果和原始条件一起送回系统。这条线索很重要。你正在读整套系统的说明。

再打开[固定版本的模型卡](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/README.md)，分别搜索 `Output duration`、`Output frame rate` 和 `Regenerate-2K`。前两处给出 4 至 15 秒、每秒 24 帧。第三处把高分辨率再生成单独列出来。按模型卡的分工，开放的 Base 负责中间一步，前面的条件整理和后面的 2K 再生成另有服务。可对照[模型专题里的三段流程](../models/minimax-h3)。

现在缩小问题。假设把秒数乘以 24，得到整数帧，直接交给固定版本 Diffusers 的 `MiniMaxH3PrepareLayoutStep`。这个入口能接受哪些帧数？下面查的是这个入口的时长条件。其他前端可能先改参数，或在拿到结果后另行裁切。

## 2. 先对齐，还是先判定 {#frame-rule}

翻到[几何函数第 97 至 113 行](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/modular_pipeline.py#L97-L113)。它从请求帧数出发，除以 17 看余数。余数还没到 5，就把帧数加一再试。对于 240，除以 17 得 14 余 2。再走三步，余数刚好是 5。第二行可以填上 243 了。

再到[布局代码第 395 至 419 行](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/before_denoise.py#L395-L419)，看计算时长的那一行用的是哪个变量。程序先拿到对齐后的帧数，再除以帧率，最后与[组件规定的 5 至 15 秒](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/modular_pipeline.py#L239-L251)比较。于是这次参加检查的是 243 ÷ 24 = 10.125 秒。

试着在下面选择 **107**，再按一次加号。两次请求都小于 120 帧，为什么只有第二次能过去？再试 **345** 和 **346**，上限处发生了什么？

<H3FrameGrid />

107 的余数已经是 5，原地停下，仍不足五秒。108 要前进到 124，越过了五秒门槛。反过来，345 已经对齐，346 却要一直走到 362，超过 360。模型卡的通用说明和固定代码里的限制都要保留。看到 4 秒的说明，无法推出这个入口会接受 96 帧。

## 3. 倒过来列出所有能到达的长度

用 $R$ 表示请求，$F$ 表示对齐后的帧数。所有候选终点都能写成 $17n+5$。能通过时长检查的终点还需满足

$$
120 \le 17n+5 \le 360.
$$

所以 $n$ 最小为 7，最大为 20。列出来是 124、141、158、175、192、209、226、243、260、277、294、311、328、345，一共 14 个。

在尺上选 243，沿着数字向左走。到 227 还会补到 243，再往左一步就碰到上一个终点 226。每个终点都收下从 $F-16$ 到 $F$ 的 17 个整数。14 段首尾接起来，得到 108 至 345，共 238 个请求。若直接按请求值是否在 120 至 360 之间决定放行，就会漏掉开头 12 个，又多放进末尾 15 个。

**想要整秒且无需补帧怎么办？** 把刚才的 14 个数逐个除以 24，只有 192 整除，恰好 8 秒。更快的算法是找出 $17n+5$ 除以 24 余零时的 $n$。因为 $17\times17=12\times24+1$，两边同乘 17 后，$n$ 与 $-85$ 除以 24 的余数相同，即 11。在 7 至 20 里只剩 $n=11$。

## 4. 为什么 243 还要补到 255 {#chunk-tail}

前面跟踪的是生成前的布局。现在换一个问题。假设手头已经有一段 243 帧的视频，把它交给视频自编码器，压缩再解开。这个对照可以检查布局和编解码的长度是否一致。纯文字生成时并没有一段现成的目标视频要先编码。

先打开[视频 VAE 的配置](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/vae/config.json)。VAE 是把画面压成较短的内部表示、又能把表示还原成画面的模型。这里先只数时间位置。配置里的 `clip_length` 为 17，时间下采样因子相乘为 4，`token_drop` 为 3。在[构造函数第 593 至 599 行](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/autoencoders/autoencoder_kl_minimax_h3.py#L593-L599)，每个完整块取 17 除以 4 再向上取整，得到 5 个潜在时间位置。

回到[编码第 774 至 791 行](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/autoencoders/autoencoder_kl_minimax_h3.py#L774-L791)，请用手指沿着缩进往下读。

1. 一帧的输入单独返回。以下按多帧分支算。
2. 243 帧装得下 14 个整块，末尾还有 5 帧。再重复最后一帧 12 次，凑满第 15 块。第三行出现了 255。
3. 15 块各得到 5 个位置，拼起来共 75 个。裁尾操作写在拼接之后，整个序列只裁一次，剩 72 个。

可以把这一段与[几何函数第 116 至 130 行](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3/modular_pipeline.py#L116-L130)交叉核对。对齐长度为 $17n+5$ 时，编码要处理 $n+1$ 块，于是位置数为

$$
5(n+1)-3=5n+2.
$$

代入 14，结果也为 72。若读到解码器注释里“每块”的字样就先给每一块删 3 个位置，会算成 $15\times(5-3)=30$。检查切片位于循环之内还是之外，比单独背一个压缩倍数更可靠。

## 5. 解码时，为什么只多出一段 5 帧

读[解码第 801 至 842 行](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/autoencoders/autoencoder_kl_minimax_h3.py#L801-L842)。把 72 个位置从 0 编到 71。第一次读 0 至 6，第二次读 5 至 11，最后一次读 65 至 71。每次看 7 个位置，起点前进 5，前后两次共享 2 个位置。一共读 14 次。

按[时间维的展开方式](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/models/autoencoders/autoencoder_kl_minimax_h3.py#L478-L498)，7 个位置展开为 28 帧。把前 20 帧和后 8 帧分开，两段各去掉起头 3 帧，就得到一段 17 帧和一段 5 帧。后一段暂存，与下一次的开头融合。只有最后一次留下的 5 帧要另外接在末尾。因此最终长度为 $14\times17+5=243$。

现在回到[帧数尺](#frame-rule)，切到“切块与还原”。把 243 改成 244，第一步会跳到 260，潜在位置从 72 增至 77。这个变化能告诉你序列预算如何跳变。运行要慢多少，还要测硬件、内核和其他计算开销。

## 6. 给一次复核写清边界

[Lab141](../labs/av-layout#full-design)里有自己的小模型和实验条件。先看清它的单位，再把本篇的计算记到单独一栏。对 240 帧请求，可以这样记。

| 观察位置 | 数值 | 能检查的事 |
| --- | ---: | --- |
| 用户请求 | 240 帧 | 10 秒乘以 24 |
| 布局 | 243 帧 | 时长检查采用 10.125 秒 |
| 对照编码内部 | 255 帧 | 15 个块，每块 17 帧 |
| 拼接后裁尾 | 72 个潜在位置 | 与布局函数相符 |
| 对照解码 | 243 帧 | 长度回到第二行 |

尺上 1 至 400 的每个整数都与固定代码中的帧数函数和时长判断逐项对照。14 个可达长度另用零张量检查过分块装配，两个神经网络由只改变长度的函数代替。这个检查能发现拼接顺序错误。要评价一段倒计时有没有漏字、运动是否平顺，还需要实际画面和时间戳。

<details class="check-question"><summary>1. 4 秒和 15 秒分别送多少帧，检查结果如何？</summary>

96 帧补到 107，低于 120。360 帧补到 362，高于 360。两者都过不了这里的时长检查。

</details>

<details class="check-question"><summary>2. 哪些请求会得到 192 帧的布局？</summary>

176 至 192 都可以。175 自己已经是上一个终点。若要求输入也恰好是 8 秒，应送 192 帧。

</details>

<details class="check-question"><summary>3. 直接把 243 除以 4 再向上取整，为什么少算了？</summary>

那样只有 61 个位置。这里每个 17 帧块分开向上取整，末块先补齐，拼接后还有一次裁尾。顺序会影响结果。

</details>

<details class="check-question"><summary>4. 请求 244 帧，重新编码对齐长度需要几个完整块？</summary>

布局是 260 帧，编码内部补到 272，得到 16 块。拼接后裁尾留下 77 个位置。解码用 15 个重叠窗口还原为 260 帧。

</details>

<details class="check-question"><summary>5. 单张参考图可以照搬 17 帧一块的计算吗？</summary>

不可以。先看编码入口的单帧分支。若手工把图片重复到 17 帧，就换成了另一个输入，可能得到不同的条件长度。

</details>

<details class="check-question"><summary>6. 拿到的文件刚好 10 秒，能否推翻这张表？</summary>

先核文件的帧率、实际时间戳和裁切记录，再核入口版本与交给布局的帧数。最终容器时长与组件内部的对齐长度分别发生在不同步骤。

</details>
