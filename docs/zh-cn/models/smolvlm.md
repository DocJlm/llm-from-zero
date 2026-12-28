---
id: model-smolvlm
title: SmolVLM 怎样用小模型读一张图和一段视频
description: 沿初代与二代的六个发布件，追踪切图、连接器、行列标记和视频抽帧，并用实际文件头核算权重大小。
kind: model
part: 小模型与多模态
order: 383
family: SmolVLM / SmolVLM2
versions:
  - SmolVLM-Instruct，初代 2.2B
  - SmolVLM-256M-Instruct、500M-Instruct
  - SmolVLM2，256M、500M 视频指令版与 2.2B 指令版
sourceChecked: 2026-12-10
prerequisites:
  - id: course-image-resolution-and-documents
    title: 图像分辨率和裁块
    link: /zh-cn/course/16-multimodal/image-resolution-and-documents
related:
  - paper-smolvlm
  - lab-smolvlm-views
  - model-smollm
  - resource-memory-ledger
sources:
  - title: SmolVLM 首次发布与两档小模型更新
    url: https://github.com/huggingface/blog/blob/bfcde35eff55cf63a39c5ed6041c39dd9429dbb5/smolervlm.md
    version: 固定作者博客，并对照同一提交的 smolvlm.md 和 smolvlm2.md
  - title: SmolVLM 初代 256M
    url: https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct/tree/d039ab0d4b9311b617e8ffec1d06c8464364aeb3
    version: 初代固定权重、分词器与图像处理配置
  - title: SmolVLM2 256M Video Instruct
    url: https://huggingface.co/HuggingFaceTB/SmolVLM2-256M-Video-Instruct/tree/9cda5c165b28c68a52e9bb542d2b89f0f6963709
    version: 二代配置、卡片、权重头及视频采样字段
  - title: "SmolVLM: Redefining small and efficient multimodal models"
    url: https://arxiv.org/abs/2504.05299v1
    version: v1，视觉重排、输入编码与评测条件
---

# SmolVLM 怎样用小模型读一张图和一段视频

在一张宽 200、高 100 的桌面图上放三张青色卡片。你问“有几张”，模型答“四张”。若改给它两张局部图和一张全景，它会不会改口？在本书的固定实验里，初代 256M 对这张图两次都答“四张”；把左下的卡平移到右下，同样两种设置却分别答“一张”和“四张”。理解这些输出，得先看送到文字模型前面的究竟是什么。[四张原图与八份真实回答](../labs/smolvlm-views#view-the-input)

## 从文字模型到能看图的小模型 {#where-the-image-enters}

SmolLM2 是文字模型。SmolVLM 给它配上 SigLIP 视觉编码器，把每个图像视图切成小块，得到一串特征；再将相邻特征重新排列、投影到文字模型的隐藏宽度。在表示“这里有一张图”的那些位置，模型接收图像特征。接下来的问题和生成出的答案仍按文字 token 处理。[初代作者说明](https://github.com/huggingface/blog/blob/bfcde35eff55cf63a39c5ed6041c39dd9429dbb5/smolvlm.md) · [SmolLM 文字家族](./smollm)

先发布的 2.2B 指令模型使用 SmolLM2-1.7B 文字基座。后来推出的 256M 和 500M 改用更小的视觉编码器，文字侧分别来自 135M 和 360M 分支。再到 SmolVLM2，三个规模都能处理视频。一个视频有许多帧；每帧留下多少视觉位置、抽几帧，都会挤占文字和输出可用的上下文空间。[两档小模型](https://github.com/huggingface/blog/blob/bfcde35eff55cf63a39c5ed6041c39dd9429dbb5/smolervlm.md) · [二代视频模型](https://github.com/huggingface/blog/blob/bfcde35eff55cf63a39c5ed6041c39dd9429dbb5/smolvlm2.md)

## 一幅视图留下 64 还是 81 个位置？ {#positions-per-view}

以 256M 为例，视觉编码器处理一个 512×512 视图，按 16×16 像素切出 32×32 个小块。每块得到 768 个特征值。连接器将每个相邻的 4×4 块合并到一个位置，得到 8×8 个位置，每个位置暂存 $4\times4\times768=12288$ 个值。随后用权重矩阵投影到 576 维；在这个实验中，连接器的实际输入输出形状分别是 [1,1024,768] 和 [1,64,576]。

| 初代与二代的对应规模 | 单视图边长 / 小块边长 | 每边完整小块数 | 每组小块 | 每视图视觉位置 | 投影输出宽度 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 256M | 512 / 16 | 32 | 4×4 | 64 | 576 |
| 500M | 512 / 16 | 32 | 4×4 | 64 | 960 |
| 2.2B | 384 / 14 | 27 | 3×3 | 81 | 2048 |

最后一行取能放下的完整小块，$27\times14=378$，不能把 384/14 向上取成 28。全景加两个局部视图时，256M 会收到 $3\times64=192$ 个视觉位置；图像边界、行列标记以及题目本身还要另计。[初代 2.2B 配置](https://huggingface.co/HuggingFaceTB/SmolVLM-Instruct/blob/bb436dc36521da6d8cf80a8fdeb12e6b2e323f81/config.json) · [初代 500M 配置](https://huggingface.co/HuggingFaceTB/SmolVLM-500M-Instruct/blob/753c1752602b5e739af7a7fa6947a635051897a3/config.json)

<details class="check-question"><summary>把切块开关打开，视觉位置就会从 64 增到 192 吗？</summary>

拿宽 200、高 100 的桌面图试。先缩放到长边 512，图为 512×256。这里的处理器会把两边调整到 512 的整数倍，得到 512×512。两边都没超过一个视图的边长，所以只有全景，仍占 64 个位置。

若长边设为 1,024，同一张图先到 1,024×512，开切块后得到两张局部图和一张全景，才有 `3 × 64 = 192`。可以对回[四种组合的生成记录](../labs/smolvlm-views#same-panorama)和[固定版本的切块条件](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/idefics3/image_processing_idefics3.py#L411-L459)。

</details>

一张图切成左右两块，右图里横坐标为 8 的字，放回原图后还在第 8 列吗？先假设没有缩放，给 8 加上裁切起点。若视图又换过尺寸，按[坐标换算实验](/zh-cn/labs/crop-coordinates#crop-to-original)倒着撤销缩放和裁切，再检查框有没有落回那个字上。

## 六秒钟里，哪几帧真的进了模型？ {#frames-or-seconds}

假设视频按每秒 12 帧拍摄，共 6 秒、72 帧，编号从 0 到 71。二代 256M 的处理配置写着目标每秒 1 帧，最多 64 帧。在所核的 Transformers 4.57.3 采样函数中，给定这段等帧率视频的元数据，它先算出要六帧，再在首末帧之间均匀取整数位置。实得 **0、14、28、42、56、71**。若一张卡只在第 12 帧闪现，这组输入便没有那张画面。

再把时长从 66 秒改到 67 秒，拍摄帧率保持每秒 12 帧。两次都取 64 帧。前者从 0 取到 791，后者却从 12 取到 792；这是固定函数对较长视频启用首尾跳过的结果。这里实际运行了采样函数，计算的是帧号。要判断模型能否发现闪现的卡，还得解码选定画面并运行视频模型。[二代 256M 的视频处理设置](https://huggingface.co/HuggingFaceTB/SmolVLM2-256M-Video-Instruct/blob/9cda5c165b28c68a52e9bb542d2b89f0f6963709/preprocessor_config.json) · [固定采样实现](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/smolvlm/video_processing_smolvlm.py)

## 同样写着 256M，为什么文件载荷相差一倍？ {#two-bytes-or-four}

两份固定 256M 发布件都存有 256,484,928 个元素。初代文件头写 BF16，每元素两字节，共 512,969,856 字节；二代写 F32，每元素四字节，共 1,025,939,712 字节。2.2B 的情况还多一层变化。对照全部 657 个张量名，词输入矩阵和输出头各增加 125 行，每行宽 2,048，共多存 $2\times125\times2048=512000$ 个元素。相同张量形状只能核算容量，不能说明参数值相同。[初代 256M 文件](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct/tree/d039ab0d4b9311b617e8ffec1d06c8464364aeb3) · [二代 2.2B 文件](https://huggingface.co/HuggingFaceTB/SmolVLM2-2.2B-Instruct/tree/be92141c8d0ceb98596a923c308ac2bbb4a7c466)

实际选模型时也要核版本。二代 256M 的模型卡在元数据中指向初代 256M，架构说明里却链接 360M 文字模型。二代 256M 的实际配置是隐藏宽 576、30 层，与初代 256M 相同；500M 两个版本都是宽 960、32 层。文件能确认要装入的结构，训练初始化的历史还需对应的训练记录。[二代 256M 卡片](https://huggingface.co/HuggingFaceTB/SmolVLM2-256M-Video-Instruct/blob/9cda5c165b28c68a52e9bb542d2b89f0f6963709/README.md) · [原论文里的训练与显存对照](../papers/smolvlm#read-the-memory-rows)
