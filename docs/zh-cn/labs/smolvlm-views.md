---
id: lab-smolvlm-views
title: 把一张桌面切成两块，模型会改口吗
description: 在四张卡片图上比较全景和三视图的真实生成，逐张查看进入视觉编码器的像素、输入位置数和输出 token。
kind: lab
part: 小模型视觉输入与计数
order: 385
hardware: 现有答案与 PNG 可用 CPU 和 Pillow 复核。重新生成需要固定本地权重与 CPU 版 PyTorch。单卡和多卡另列对照设计。
code: labs/195-smolvlm-views
sourceChecked: 2026-12-10
prerequisites:
  - id: course-visual-evidence-evaluation
    title: 怎样比较两份视觉证据
    link: /zh-cn/course/16-multimodal/visual-evidence-evaluation
related:
  - model-smolvlm
  - paper-smolvlm
  - lab-card-points
sources:
  - title: SmolVLM-256M-Instruct
    url: https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct/tree/d039ab0d4b9311b617e8ffec1d06c8464364aeb3
    version: 固定初代 256M，模型文件按清单逐项校验。原图、位置变换与问题组合为本书原创。
---

<script setup>
import SmolVlmViews from '../../.vitepress/theme/components/SmolVlmViews.vue'
</script>

# 把一张桌面切成两块，模型会改口吗

先数卡片，再看模型回答。四张图使用相同的背景和卡片颜色，每次输入同一句英文：`How many teal cards are visible? Answer with a single digit.` 问的是青色卡片的张数，只接收一个数字。下面八份回答都由同一个 SmolVLM-256M-Instruct 检查点生成。

## 模型实际收到哪几幅图？ {#view-the-input}

<SmolVlmViews />

先选“三张卡，左下有一张”。只给全景时，处理器把原图制成一个 512×512 视图。另一种设置先把长边设为 1,024，按 512 的视图边长切出左右两块，再补一幅全景。对照上方原图，末尾的方形全景中卡片的宽高比例也变了。网页的小图来自这次处理器输出的像素，显示尺寸由屏宽决定。

再选“三张卡，左下移到右下”。数量仍为三，局部画面的内容却换了。只看全景答 1，加入左右块答 4，两个回答都没有数对。空桌面上则从 1 改为 0。全景设置在四张图中命中一张，三视图命中两张。同时改变了长边和切块设置，这四张图能说明发生过哪些变化，单靠它们还无法估计日常照片上的收益或确定是哪项改动造成的。

## 输入为什么多了 133 个位置？ {#extra-input-positions}

一个视图提供 64 个视觉位置。加入左右块后，视觉位置从 64 增为 192，多了 128 个。但完整输入从 89 增为 222，差了 133 个。扣掉视觉位置，两份输入各有 25、30 个其他位置，它们用于题目、行列位置、视图边界和对话格式。展开上方的生成编号可以看到，输入虽长短不同，八次在这道题上都生成了三个新编号，包括结束标记。[从小块算出 64 个位置](../models/smolvlm#positions-per-view) · [行列标记怎样分词](../papers/smolvlm#location-spellings)

## 从二十幅 PNG 和原始回答复查 {#replay-model-views}

下载[卡片原图、处理后的视图与生成程序](/labs/smolvlm-views/smolvlm-views.zip)。解压后，在含 `labs` 和 `research` 的目录运行：

~~~bash
python -m pip install Pillow
python -B labs/195-smolvlm-views/inspect_views.py
~~~

程序会从原图中数出连通的青色区域，再核对每份回答的参考数量、占位编号、连接器形状、结束编号和像素散列。若还想重新生成，包内说明给出了固定模型版本、所需环境与本地运行命令。先选纯 CPU 复核；要测 GPU，再用相同的四张原图、两组设置和输出预算，分开记录生成耗时、峰值与答案。多卡分不同图时，每张图的两种设置要能按图号重新配对。
