---
id: model-magistral
title: Magistral 怎样从答案反馈中学会做题
description: 跟随 Medium 与 Small 的训练过程，读懂三个 Small 版本的思考标记、视觉输入和上下文预算。
kind: model
part: Mistral与小模型
family: "Magistral"
versions: ["Medium", "Small 1.0（2506）", "Small 1.1（2507）", "Small 1.2（2509）"]
order: 280
sourceChecked: 2026-10-29
code: labs/163-operation-order
prerequisites:
  - id: model-mistral-general-models
    title: Mistral 通用模型
    link: /zh-cn/models/mistral-general-models
related: [paper-magistral, lab-operation-order, course-reasoning-model-pipeline, course-answer-verifiers]
sources:
  - title: Magistral 技术报告
    url: https://arxiv.org/pdf/2506.10910v1
    version: v1，2025-06-12
  - title: Small 1.0 模型卡
    url: https://huggingface.co/mistralai/Magistral-Small-2506/tree/ad2fce5b4113139e1877dcadfd826c9262ad8e8c
    version: 2506
  - title: Small 1.1 模型卡
    url: https://huggingface.co/mistralai/Magistral-Small-2507/tree/b3583a426ca23186681c4297926dfe9219be6161
    version: 2507
  - title: Small 1.2 模型卡
    url: https://huggingface.co/mistralai/Magistral-Small-2509/tree/a31cc96ab10cf19bc42c628fedf1e359e0853c49
    version: 2509
---

<script setup>
import MinistralTable from '../../.vitepress/theme/components/MinistralTable.vue'
</script>

# Magistral 怎样从答案反馈中学会做题

把 5、10、2、7、3 各用一次，能得到 133 吗？Magistral Small 1.1 模型卡给出的一段回答判断这组数做不到。我们可以直接验算：先算 $5-2=3$，再乘题目中的 3 得 9，加 10 得 19，最后乘 7 得 133。五个数恰好各用了一次。

这个例子适合放在推理模型的起点。模型可以花许多 token 草拟解法，读者只需一条有效算式就能推翻它的结论。训练者若想让模型在下一道题上更可靠，该给哪些输出加分？[Small 1.1 模型卡中的原例](https://huggingface.co/mistralai/Magistral-Small-2507/blob/b3583a426ca23186681c4297926dfe9219be6161/README.md)

## Medium 先尝试，Small 先看示范

六月报告里的 Magistral Medium 从已有的 Medium 3 Instruct 出发。对一道有标准答案的题，让它独立写几份解答，交给核验器评分。训练程序提高某些获高分输出中 token 的概率，并限制一次更新的幅度。这叫强化学习（RL）。报告所说的 *RL-only* 限定在这次推理训练的起点。起点模型已经经历预训练和指令训练。

Small 多了一道工序。先让训练后的 Medium 为一批题目生成推理文本，把这些示范作为 Small 预测下一个 token 的目标。这一步叫监督微调（SFT）。Small 有了起草解法和交付答案的起点，再自己生成候选并接受核验。两者的差别可以用训练材料定位：监督阶段有可模仿的输出序列，强化学习阶段有模型自己的尝试及其分数。

论文第 8 节另做过引入约 130 万条外部 R1 推理轨迹的实验。引用该节的结果时要带上这个条件。主线 Medium、由 Medium 示范启动的 Small、使用外部轨迹的对照，各自回答不同的实验问题。[技术报告第 2、5、8 节](https://arxiv.org/pdf/2506.10910v1)

## 三次发布，改变了哪些文件

<MinistralTable label="三个 Magistral Small 版本" :min-width="630">

| 版本 | 卡片标注的基座 | 发布配置的输入 | 配置长度 | 推理段的边界 |
| --- | --- | --- | ---: | --- |
| 2506 · 1.0 | Small 3.1 | 文本 | 40960 | 普通 `<think>` 文字 |
| 2507 · 1.1 | Small 3.1 | 文本 | 40960 | 两枚专用 token |
| 2509 · 1.2 | Small 3.2 | 文本、图像 | 131072 | 两枚专用 token |

</MinistralTable>

前两版模型卡提到 128k 的窗口，同时提示超过 40k 后表现可能下降。两个发布配置实际都写 40960。到 1.2，配置改成 131072，卡片建议先采用这个长度，再根据实际任务观察长输入表现。写实验记录时，分别填“配置允许多长”“给这次生成多少预算”“这个长度上做题效果怎样”，三个问题都有了可检查的答案。

六月论文图 10 还报告了视觉基准。核实可下载资产时，2506 的语言模型配置和权重索引只有文本主干，它的分词器却保留了图像字段。直到 2509 主仓库，配置与权重索引才一起给出视觉塔和投影层。训练报告里的视觉评测要保留其原始模型范围。

## 屏幕上相同的几个字符，送入模型时可能不同

假设用户要问“`[THINK]` 这几个字符是什么意思”。它们是问题正文的一部分。另一个场景中，接口用结构化的 thinking 消息块包住一段示范。显示成文字时两者看起来相似，模型实际收到的 ID 序列有区别。

2506 的 v11 协议用普通文字 `<think>` 和 `</think>` 标出段落。2507、2509 的 v13 协议为 `[THINK]` 和 `[/THINK]` 分配了 ID 34、35。原生编码器处理普通文字时走常规词表，处理 thinking 块时显式插入 34，编码正文，并在块声明闭合时添上 35。把系统提示复制到普通字符串里会改变这一步。记录推理实验时，保留模型修订、分词器版本和实际消息结构，才能重建输入。[固定的 thinking 块编码实现](https://github.com/mistralai/mistral-common/blob/df71fdd07de23091c9fd1c57f91d6d8ae54479be/src/mistral_common/tokens/tokenizers/instruct.py)

## 算一笔看图和长回答的内存账

Small 三版的语言主干共有 40 层、32 个查询头、8 个 KV 头，每头宽 128。一个 token 在全部层的缓存需要 $2\times40\times8\times128=81920$ 个元素，开头的 2 对应键和值。单序列用 BF16 保存，每元素 2 字节，40960 个位置需要 6.25 GiB，131072 个位置需要 20 GiB。这里算的是填满相应长度时的逻辑 KV 容量。

前两版按矩阵形状核得语言参数 23,572,403,200。2509 在同样大小的语言主干上增加 403,305,472 个视觉参数和 35,652,608 个投影参数，总共 24,011,361,280。即使把这些权重理想化为每参数 4 bit，权重本体也约 11.18 GiB。再考虑 KV、量化比例因子和计算临时空间，短对话的显存记录便不足以推算满窗口的可用性。图像转换成的视觉 token 也会占用输入预算。

选择文件时还要看分发说明。2509 主模型有视觉编码器，同期官方 GGUF 包提供 BF16、Q8、Q5、Q4 等文件，并明确说明该包省略视觉编码器。用这份包做图片题，需要先解决视觉部件的来源与兼容性。[官方 2509 GGUF 分发说明](https://huggingface.co/mistralai/Magistral-Small-2509-GGUF/blob/429b90d8a8f0037241db6fab46a20b0f90859b03/README.md)

## 读分数时给版本留一栏

1.0 到 1.1，Small 的 LiveCodeBench v5 从 55.84% 到 59.17%，增加 3.33 个百分点。同期 GPQA Diamond 从 68.18% 到 65.78%，减少 2.40 个百分点。模型卡同时描述了格式、语气与生成循环的改进。针对代码任务和科学问答任务，读者应查看各自那一列。1.2 卡片列出了后续成绩，要复核每道题的采样次数和投票方式，还需对应版本的评测说明。[六行版本对照表](https://huggingface.co/mistralai/Magistral-Small-2509/blob/a31cc96ab10cf19bc42c628fedf1e359e0853c49/README.md)

Small 的权重卡标注 Apache 2.0，Medium 的托管详情标注 Premier，Medium 的权重几何在这些资料中仍是未知。2026 年 10 月 29 日保存的资料里，1.2 详情标为 Deprecated，总表另列 2026 年 7 月 31 日为退役日。发布日志记 2025 年 9 月 17 日，详情日期为 9 月 18 日。这两组日期分别随来源保留。要复查历史实验，可以定位到固定修订的 Small 文件；要复查托管调用，还需对应服务和日期的记录。[模型详情](https://docs.mistral.ai/models/magistral-small-1-2-25-09) · [模型总表](https://docs.mistral.ai/models) · [更新日志](https://docs.mistral.ai/resources/changelogs)

## 自己核对

<details class="check-question"><summary>拿到纯文本输出里的 <code>[THINK]</code>，怎样确认模型收到了专用开始标记？</summary>

查看发送前的消息块和编码后的 ID。v13 中结构化 thinking 块的开始是 34。普通文本编码后同样可以显示为这串字符，只凭解码后的屏幕文字无法还原消息类型。
</details>

<details class="check-question"><summary>2509 已经使用了 8192 个输入 token，131072 的总窗口还剩多少？</summary>

在所有提示和图像标记都已计入这 8192 个位置的条件下，剩余 122880 个位置。生成的推理段、最终答案和结束标记共同使用这部分空间。
</details>

<details class="check-question"><summary>看到 Small 权重卡的 Apache 2.0 标注，能给 Medium 填同一许可吗？</summary>

权重许可绑定具体分发对象。Small 卡片支持 Small 这一项记录。Medium 需查对应服务条款或独立权重许可，缺少的资料应留空。
</details>

沿着一份候选答案走进评分和更新过程，可以接着读论文，再动手改一份凭据。[Magistral 论文带读](/zh-cn/papers/magistral) · [四张工序卡实验](/zh-cn/labs/operation-order)
