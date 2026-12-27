---
id: model-molmo-grounding
title: Molmo 三代怎样指出一个物体
description: 从单张桌面的计数到跨帧对象编号与分割掩码，对照三个发布检查点的视觉输入、位置输出和权重载荷。
kind: model
part: 多模态理解与评测
order: 378
family: Ai2 Molmo
versions:
  - Molmo-7B-D-0924，初代单图
  - Molmo2-8B，2025 年 12 月发布的视频与多图分支
  - Molmo3-8B，2026 年 12 月发布的几何与分割分支
sourceChecked: 2026-12-27
prerequisites:
  - id: course-visual-evidence-evaluation
    title: 视觉证据怎样判定
    link: /zh-cn/course/16-multimodal/visual-evidence-evaluation
related:
  - paper-molmo-pixmo
  - lab-card-points
  - model-olmo-3
  - course-image-resolution-and-documents
sources:
  - title: Molmo and PixMo
    url: https://arxiv.org/abs/2409.17146v2
    version: v2，第 3、4、8 页的架构、数据与计数消融
  - title: Molmo-7B-D-0924
    url: https://huggingface.co/allenai/Molmo-7B-D-0924/tree/cab33fb7f1a40091911f81165f8481920621948f
    version: 固定卡片、配置、权重索引与七份分片头
  - title: Molmo2-8B
    url: https://huggingface.co/allenai/Molmo2-8B/tree/e28fa28597e5ec5e0cca2201dd8ab33d48bc4a1b
    version: 固定卡片、视频点解析示例与八份分片头
  - title: Molmo3-8B
    url: https://huggingface.co/allenai/Molmo3-8B/tree/b00d957bc9516a4483c7ee83d63718c25a53c108
    version: 固定卡片的架构、训练、几何输出与八份分片头
  - title: Molmo3-8B 的后版模型卡与内置处理器
    url: https://huggingface.co/allenai/Molmo3-8B/blob/41612eb8cacef77d4e635c7c4b934c659fd9e41b/README.md
    version: 41612eb8，12 月 27 日增核加载、配置与文件清单。分片头仍按 12 月 10 日的固定版本。
---

# Molmo 三代怎样指出一个物体

桌上有三张卡片。你问“有几张”，助手答“三张”。再请它逐张指给你看，却发现它指了左上、左上、左下，漏掉了右上角。数目可以碰巧正确，位置能让你追问它是怎样数的。沿着这个问题读 Ai2 的 Molmo，有三个变化值得亲手检查：单张图上的坐标、不同画面间的对象编号，以及物体占据的整片区域。

## 一张照片怎样变成一个点？ {#image-to-point}

初代论文图 2 用“请指出雷尼尔山”举例。图像分成一张缩小的全景和几个清晰的局部方块，视觉编码器分别处理它们；连接器把每个小片区的特征合并、投影到语言模型的输入宽度。这样，文字问题可以连同一串视觉表示送入解码器。图 3 的自行车说明为什么容许裁块重叠：车架边缘的一小段字在这一块中只看见半截，重叠提供了相邻区域的上下文；合并时只取各块约定保留的部分。[初代论文，第 3 页](https://arxiv.org/pdf/2409.17146v2#page=3)

Molmo-7B-D 用 Qwen2-7B 作为语言基座，用 OpenAI CLIP 编码图像。初代还试过 OLMo 系列的语言基座。同一篇论文里读到的架构、训练开放程度和分数，先看清属于哪个变体。7B-D 写出的点可以是文本坐标，横纵都按原图的百分比描述。对宽 200、高 100 的图，横向 20%、纵向 24% 对应像素坐标 (40, 24)。换一张宽 400 的图，同一对百分比的横坐标变成 80。[7B-D 模型卡](https://huggingface.co/allenai/Molmo-7B-D-0924/blob/cab33fb7f1a40091911f81165f8481920621948f/README.md)

## 视频里第二次出现的点还是刚才那张卡吗？ {#same-card-next-frame}

2025 年 12 月发布的 Molmo 2 增加了多图和视频定位。以 8B 卡为例，语言基座换为 Qwen3-8B，发布资料说明训练分为视觉与语言对齐、以及含图像、视频、跟踪和文本任务的监督微调。这里要给回答多记两样东西：点对应哪个时刻，以及它属于哪个对象。[Molmo 2 发布说明](https://allenai.org/blog/molmo2)

用模型卡的轨迹解析函数读一段人为填写的答卷。在第一个时刻，编号 1、2 的两张卡位于 (40, 24)、(132, 24)；半秒后分别移到 (50, 26)、(122, 25)。这次模型卡示例的坐标按千分数换算，开启 `extract_ids` 可以保留对象编号。若只数每帧有几个点，两帧的答案都是二；就算把第二帧的两个编号写反，这个数量也不变。要检查跟踪，就得逐个编号比较前后位置。[二代模型卡的视频示例](https://huggingface.co/allenai/Molmo2-8B/blob/e28fa28597e5ec5e0cca2201dd8ab33d48bc4a1b/README.md#pointing-video-qa)

<details class="check-question"><summary>第二帧的两个编号互换，哪项检查还能通过？</summary>

先把编号遮住。两张答卷在半秒时都有 (50, 26) 和 (122, 25)，逐帧数点和不看身份的位置核对都能通过。

把编号露出来。编号 1 起点是 (40, 24)，原答卷里向右 10、向下 2。互换后就成了向右 82、向下 1。按编号逐条与原轨迹比，两个终点都错。只凭移动距离大不能断言跟踪错误，这里能判定是因为题目给了带编号的参考轨迹。

</details>

<details class="check-question"><summary>把二代示例里的横坐标 200 填进初代的百分数栏，会得到原图第 40 列吗？</summary>

二代示例按千分数读，宽 200 的图上应算 `200 × 200 ÷ 1000 = 40`。换到初代百分数栏，应该填写 20。在这个版本的[坐标提取函数](https://github.com/allenai/molmo/blob/793fa387edfd6fd0f5b21eb8e0a7620a1f3799e1/olmo/util.py#L858-L873)中，超过 100 的数会使这一对坐标被跳过。恰好填 100 又怎样？到[实验的右边界](../labs/card-points#inspect-three-points)看看最右一列的下标。

</details>

## 从一个点走到物体的边界 {#point-to-mask}

2026 年 12 月发布的 Molmo 3 延续了视频理解，又加入几何定位与分割。以 8B 卡为例，语言侧沿用 Qwen3-8B。指点头先在图像中选一块，再选子块，最后在更细的四行四列网格中定位置。要描出整张卡片时，系统从物体内部的锚点开始，借助图像特征预测掩码，再细化边界。一个点落在卡片里，只能核实一次定位；想知道掩码有没有漏掉四角，就要逐像素比参考区域。三代还可以回答深度等几何问题，这又需要带相应真值的题目。[三代发布说明](https://allenai.org/blog/molmo3) · [模型卡的结构与训练说明](https://huggingface.co/allenai/Molmo3-8B/blob/b00d957bc9516a4483c7ee83d63718c25a53c108/README.md#technical-specifications)

### 八个分片都没换，为什么示例里的加载方式变了？ {#processor-location}

照着旧例子在仓库里找 `processing_molmo3.py`，换一个版本却找不到了。是漏下载了一个分片吗？

先看[前版处理器配置](https://huggingface.co/allenai/Molmo3-8B/blob/b00d957bc9516a4483c7ee83d63718c25a53c108/processor_config.json)。`auto_map` 里给出了 `processing_molmo3.Molmo3Processor`，告诉加载程序去哪里找把图片和问题整理成模型输入的那段代码。再看[后版处理器配置](https://huggingface.co/allenai/Molmo3-8B/blob/41612eb8cacef77d4e635c7c4b934c659fd9e41b/processor_config.json)，这个指路的字段消失了。模型配置也去掉了同名字段。两个配置各自的其他 JSON 值没有变。

[后版模型卡](https://huggingface.co/allenai/Molmo3-8B/blob/41612eb8cacef77d4e635c7c4b934c659fd9e41b/README.md#using-molmo3)把处理器和模型的实现交给 Transformers 5.26 或更新版本。原先随模型仓库提供的配置、模型和处理器三个 Python 文件都移走了。对比两次发布清单，八个权重分片的文件标识却都相同。

所以排查时先记录两行，一行写检查点提交号，另一行写处理器来自哪里、软件版本是多少。要对照分割结果，还要用同一张图片检查缩放、坐标还原和掩码解码。只凭分片相同，无法保证两套处理过程给出完全相同的边界。

## 模型名字里的 8B 能告诉你要准备多大空间吗？ {#three-weights}

按三个固定检查点的索引与分片文件头逐个核算。把每份张量的形状相乘，再乘文件头标明的每元素字节数，结果如下。三组文件头中的数据类型都是 FP32，每个数四字节。

| 发布件 | 分片 | 存储张量数 | 张量载荷（GiB） |
| --- | ---: | ---: | ---: |
| Molmo-7B-D-0924 | 7 | 585 | 29.881 |
| Molmo2-8B | 8 | 706 | 32.267 |
| Molmo3-8B | 8 | 733 | 32.392 |

例如二代 8B 的文件中有 8,661,703,120 个元素，乘四得 34,646,812,480 字节，再除以 $2^{30}$ 才是表里的 GiB。文件头还要占磁盘空间。加载时采用的精度、输入图像切块数、视频帧数、缓存和临时张量都会影响运行峰值。用小图研究点的配对可以先在 CPU 完成；测模型的视觉能力则需保存模型生成的原始答卷。[动手给桌面上的点打分](../labs/card-points#inspect-three-points) · [带读原论文的计数消融](../papers/molmo-pixmo#why-point-first)
