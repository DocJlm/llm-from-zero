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

## 把同一幅全景送进去三次 {#same-panorama}

选空桌面，只看一张全景答 1，给两张局部图和一张全景却答 0。空桌面从左到右都是同一种背景色，局部图能多提供什么细节？

先拆开两个动作。一个是缩放时把长边定为多少，另一个是是否允许切块。四张原图、题目和模型都不变。下面每格只记这次生成的数字，括号里给出每张图的正确张数。

| 长边和切块设置 | 左下有卡（3） | 只留左上（1） | 移到右下（3） | 空桌面（0） |
| --- | ---: | ---: | ---: | ---: |
| 512，关 | 4 | 1 | 1 | 1 |
| 512，开 | 4 | 1 | 1 | 1 |
| 1,024，关 | 4 | 1 | 1 | 1 |
| 1,024，开 | 4 | 1 | 4 | 0 |
| 1,024，开，再把左右块都换成全景 | 4 | 1 | 4 | 0 |

第五行是额外做的对照。保留第四行的 222 个位置和全部编号。只把前两个位置段里的画面换成最后一张全景。模型仍会读到“第一行第一列”“第一行第二列”的标记，看到的却是同一张全景的三个副本。

<details class="check-question"><summary>前三行答案相同，送进去的图也完全一样吗？</summary>

先比前两行。图像、输入编号和掩码都相同，开了切块也只得到一张图。[用尺寸算一次](../models/smolvlm#positions-per-view)。

再比第一、三行。两行给模型的全景都是 512×512。逐像素对照，四张图依次有 20,898、7,129、20,409、0 个位置的颜色不同。前三张的画面确实变过，这次生成的数字仍相同。每个位置只要有一个颜色通道变了，就记一次。

</details>

<details class="check-question"><summary>空桌面答对了，能归功于左右两块让模型看清了细节吗？</summary>

先比第三、四行。末张全景没变，空桌面从 1 改成 0。再看第五行，去掉局部内容，仍答 0。更直接的检查是取出空桌面的左块、右块、全景，逐像素比较，三张完全一样。这道题的改口用不着新细节。

单张和三张之间还同时改变了图像重复次数、位置标记和输入长度。用这组记录还分不开它们各自的作用。右下有卡那张也改口了，从 1 变 4，实际有 3 张。改口的两题里只有一题由错变对。

</details>

[下载五组记录与复算程序](/labs/view-controls/view-controls.zip)，进入解压后含 `labs` 和 `research` 的目录，运行下面两行。无需下载权重。

~~~bash
python -m pip install Pillow numpy
python -B labs/195-smolvlm-views/compare_views.py
~~~

先读 `answers` 的五行，再看 `global_pixel_changes` 里的四个数。程序还会从图片和编号重建每次输入的四个数组，核对尺寸、数值类型与内容。`recovered_tensors` 应为 80。包里的 `START.txt` 给出了重新生成的方法。另一个实验用相同的原图解释[多交一个点为什么会少一次命中](./card-points#one-more-point)。

## 从二十幅 PNG 和原始回答复查 {#replay-model-views}

下载[卡片原图、处理后的视图与生成程序](/labs/smolvlm-views/smolvlm-views.zip)。解压后，在含 `labs` 和 `research` 的目录运行：

~~~bash
python -m pip install Pillow
python -B labs/195-smolvlm-views/inspect_views.py
~~~

程序会从原图中数出连通的青色区域，再核对每份回答的参考数量、占位编号、连接器形状、结束编号和像素散列。若还想重新生成，包内说明给出了固定模型版本、所需环境与本地运行命令。先选纯 CPU 复核；要测 GPU，再用相同的四张原图、两组设置和输出预算，分开记录生成耗时、峰值与答案。多卡分不同图时，每张图的两种设置要能按图号重新配对。
