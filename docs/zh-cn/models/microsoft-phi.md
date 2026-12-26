---
id: model-microsoft-phi
title: Phi 家族，小模型换了哪些课本
description: 对照训练材料、查询头与键值头、上下文上限和多模态输入，看懂同一家族的不同版本。
kind: model
part: 数据、训练与评测
family: Microsoft Phi
versions: ["Phi-1 / 1.5 / 2", "Phi-3 mini / vision", "Phi-3.5-MoE", "Phi-4 / mini / multimodal / reasoning", "Phi-4-reasoning-vision"]
order: 339
sourceChecked: 2026-11-14
code: labs/182-catalog-neighbors
prerequisites:
  - id: course-data-cleaning-dedup
    title: 清洗与去重
    link: /zh-cn/course/08-data-pretraining/data-cleaning-dedup
related: [paper-phi-textbooks, lab-catalog-neighbors, course-evaluation-contamination, paper-phi-vision-budget, lab-patch-budget, paper-phi-speech-inputs, lab-audio-frame-ledger]
sources:
  - title: Textbooks Are All You Need
    url: https://arxiv.org/abs/2306.11644v2
    version: v2，第 2、4、7 与 13 页
  - title: Textbooks Are All You Need II
    url: https://arxiv.org/abs/2309.05463v1
    version: v1，第 3–4 页
  - title: Phi-4-mini-instruct 配置
    url: https://huggingface.co/microsoft/Phi-4-mini-instruct/blob/cfbefacb99257ffa30c83adab238a50856ac3083/config.json
    version: cfbefac
---

# Phi 家族，小模型换了哪些课本

给两组学生同样多的课时，一组读程序片段，另一组还读自然语言解释、做短练习。只看教室有多少座位，能知道哪一组更会解题吗？Phi 的早期报告把这两个问题分开了。参数和层数描述模型能容纳怎样的计算；练习内容、重复次数和考试方式决定怎样解释它交出的成绩。

## 同样宽的两种模型，读过的材料有何差别

Phi-1 的任务集中在基础 Python。研究者从代码与问答中筛选材料，另生成带讲解的教材，用这些材料预训练，再用短编程练习和解答做微调。Phi-1.5 沿用 24 层、每层宽 2048、32 个注意力头的骨架，从随机权重开始，将新增的合成自然语言教材与前代材料混合训练。因此“沿用”指的是架构和一部分材料。想知道练习对表现的影响，还要看保留哪些题、改变了哪些训练条件。[Phi-1 报告第 4、7 页](https://arxiv.org/pdf/2306.11644v2#page=4) · [Phi-1.5 报告第 3 页](https://arxiv.org/pdf/2309.05463v1#page=3) · [两篇报告的带读](/zh-cn/papers/phi-textbooks)

Phi-2 同时改变了材料和网络尺寸。模型卡列出进一步使用的合成文本及按教育价值等条件筛选的网页；配置给出 32 层、宽 2560。即使它在某道题上比前代答得好，单凭两份成绩也分不清有多少提高来自参数，有多少来自材料。可以先在小实验里固定考核卡，只改练习库。[Phi-2 固定模型卡](https://huggingface.co/microsoft/phi-2/blob/810d367871c1d460086d9f82db8696f2e0a0fcd0/README.md) · [书架近邻实验](/zh-cn/labs/catalog-neighbors)

## 从 4K 到 128K，先看配置改了哪里

Phi-3-mini 的 4K 和 128K 指令版本都有 32 层，宽 3072。每层把查询 Q、键 K、值 V 的投影放在一张矩阵里。三者各有 32 个头，每头 96 维，所以矩阵行数是 $3\times32\times96=9216$，列数是输入宽度 3072。两个版本的这张表一样大。它们的位置上限分别是 4096、131072；长版本还为旋转位置编码给出两组各 48 项的缩放系数。判断长文能否读准，需要在不同位置放置待找的信息，再观察答案。[4K 配置](https://huggingface.co/microsoft/Phi-3-mini-4k-instruct/blob/f39ac1d28e925b323eae81227eaba4464caced4e/config.json) · [128K 配置](https://huggingface.co/microsoft/Phi-3-mini-128k-instruct/blob/f3c06aed622e14ca0abf5115094e4fc9a9948f36/config.json)

Phi-3 还有视觉指令分支，可以把图像与文字一起作为输入。Phi-3.5-MoE 改的是前馈层的计算路径：配置列出 16 个本地专家，每个词元选 2 个专家参与。不同词元可以选到不同专家。“每次选 2 个”只说明路由方式；核算模型文件大小时仍要算上保存的全部专家。[Phi-3 视觉模型卡](https://huggingface.co/microsoft/Phi-3-vision-128k-instruct/blob/ed2772fabe9dc9acd0caad54b62761d92520cc44/README.md) · [Phi-3.5-MoE 配置](https://huggingface.co/microsoft/Phi-3.5-MoE-instruct/blob/43688451b462a3351d8580625ebe1931adb3986d/config.json)

## Phi-4 的头数、输入和答题方式

Phi-4 让 40 个查询头共用 10 组键和值，每头宽 128。合并投影需要 $(40+10+10)\times128=7680$ 行。Phi-4-mini 换成 24 个查询头、8 个键值头，仍取 128 维，得到 5120 行。前者每四个查询头共用一组键值，后者每三个共用一组；部署时，留给历史词元的键值缓存也要按实际键值头数记账。[Phi-4 配置](https://huggingface.co/microsoft/phi-4/blob/2db69c1c3e91a05d2c64a3185acfbaf36f744e25/config.json) · [Phi-4-mini 配置](https://huggingface.co/microsoft/Phi-4-mini-instruct/blob/cfbefacb99257ffa30c83adab238a50856ac3083/config.json)

遇到带后缀的版本，先问它收什么输入。Phi-4-multimodal-instruct 支持文字、图像和语音；Phi-4-reasoning 用于需要多步推理的文字任务；Phi-4-reasoning-vision-15B 将 SigLIP 2 视觉编码器接到语言骨干上，把图像特征投影到语言模型的嵌入空间。其训练混合包含直接作答和展开推理的样本。读一份评测时，把模型全名、是否给图、给了什么提示和推理预算写在同一行，才能知道具体是在比较谁。[多模态卡](https://huggingface.co/microsoft/Phi-4-multimodal-instruct/blob/93f923e1a7727d1c4f446756212d9d3e8fcc5d81/README.md) · [推理卡](https://huggingface.co/microsoft/Phi-4-reasoning/blob/1de18ec97600877ce63dbf60c73b998da99f0195/README.md) · [视觉推理卡](https://huggingface.co/microsoft/Phi-4-reasoning-vision-15B/blob/c3e4fac79ddace21976ced56fbf1564b8bd8c89f/README.md)

多模态版接收声音时，语音前端先提取每帧的 80 个特征，再由音频编码器压缩时间轴。在 16 kHz 下，把一段信号从 15759 点补到 15760 点，刚好多出第 97 帧。预留位置也从 12 个增到 13 个。[Phi 语音报告带读](/zh-cn/papers/phi-speech-inputs) · [计算音频占位](/zh-cn/labs/audio-frame-ledger)

视觉推理版给不同大小的图留出不同数量的图块。报告用一个 5B 变体比较图块上限，读分数时要把模型尺寸和每幅图占用的位置都记下来。[分辨率与数据配比消融](/zh-cn/papers/phi-vision-budget) · [逐行核对图块与掩码](/zh-cn/labs/patch-budget)

<details class="check-question"><summary>Phi-1.5 的 24 层能证明它接着 Phi-1 的权重训练吗？</summary>

不能。层数说明网络结构；第二份报告第 3 页另外交代了随机初始化及训练混合比例。

</details>

<details class="check-question"><summary>128K 版的位置上限变了，QKV 权重也得扩大 32 倍吗？</summary>

两套 mini 配置的词元表示宽度、头数相同，每层合并 QKV 都是 9216 行、3072 列。序列能放多少位置另由位置编码等条件决定。

</details>

<details class="check-question"><summary>对 Phi-4-mini，每个词元每层要保存几组 K 和 V？</summary>

8 组 K 和 8 组 V，分别供 24 个查询头使用。按每头 128 个数计算，共 2048 个键值标量，实际字节数还取决于缓存精度。

</details>
