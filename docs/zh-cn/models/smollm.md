---
id: model-smollm
title: SmolLM：小模型怎样把有限容量用好
description: 从135M到3B，沿着数据、架构、训练阶段和资源账本，理解SmolLM三代文字模型的选择与边界。
kind: model
part: 小模型与开放训练
order: 102
family: SmolLM / SmolLM2 / SmolLM3
versions:
  - SmolLM，135M / 360M / 1.7B，含Instruct v0.1与v0.2
  - SmolLM2，135M / 360M / 1.7B，含SFT与16k分支
  - SmolLM3，3B Base与双模式指令模型
sourceChecked: 2026-12-27
prerequisites:
  - id: course-model-parameters-training
    title: 模型、参数与训练
    link: /zh-cn/course/01-understanding-models/model-parameters-training
  - id: lab-count-model-parameters
    title: 不下载模型，也能把参数数清楚
    link: /zh-cn/labs/count-model-parameters
related:
  - lab-count-model-parameters
  - paper-smollm-training
  - course-inference-kv-cache
  - course-chat-templates-labels
  - model-smolvlm
  - model-pythia
  - resource-memory-ledger
sources:
  - title: SmolLM3-3B · 指令版模型配置
    url: https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/fcdab600285a1a9288ed2b08a38e2499bb9cca79/config.json
    version: fcdab600，与 a07cc9a0 的配置逐字节相同。本次复核限于第三代的配置、模板与缓存行为
  - title: SmolLM3-3B · 指令版生成配置
    url: https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/fcdab600285a1a9288ed2b08a38e2499bb9cca79/generation_config.json
    version: fcdab600，结合 Transformers 4.57.6 的加载流程核对
  - title: SmolLM3-3B-Base · 模型配置
    url: https://huggingface.co/HuggingFaceTB/SmolLM3-3B-Base/blob/d78a42f79198603e614095753484a04c10c2b940/config.json
    version: d78a42f7，层间隔与默认缓存开关
  - title: Transformers · SmolLM3 注意力与缓存
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/models/smollm3/modeling_smollm3.py#L147
    version: 4.57.6，旋转开关、缓存更新和输出，另做四层随机模型对照
  - title: SmolLM2-135M · 配置和权重文件
    url: https://huggingface.co/HuggingFaceTB/SmolLM2-135M/tree/93efa2f097d58c2a74874c7e644dbc9b0cee75a2
    version: 93efa2f097d58c2a74874c7e644dbc9b0cee75a2，2026-12-09 复核 1 份文件头。
  - title: SmolLM2-360M · 配置和权重文件
    url: https://huggingface.co/HuggingFaceTB/SmolLM2-360M/tree/f8027fd0eaeea54caa13c31d31b9fdc459c38b49
    version: f8027fd0eaeea54caa13c31d31b9fdc459c38b49，2026-12-09 复核 1 份文件头。
  - title: SmolLM2-1.7B · 配置和权重文件
    url: https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B/tree/effd688a12921b4cc83e3312b6feb579f70f9c71
    version: effd688a12921b4cc83e3312b6feb579f70f9c71，2026-12-09 复核 1 份文件头。
  - title: SmolLM3-3B · 配置和权重文件
    url: https://huggingface.co/HuggingFaceTB/SmolLM3-3B/tree/a07cc9a04f16550a088caea529712d1d335b0ac1
    version: a07cc9a04f16550a088caea529712d1d335b0ac1，2026-12-09 复核 2 份文件头。
  - title: SmolLM官方发布说明
    url: https://huggingface.co/blog/smollm
    version: blog仓库e59fe9267cd24ecf0fe431eb7a38ec933789cc38
  - title: SmolLM2论文
    url: https://arxiv.org/abs/2502.02737v1
    version: v1，2025-02-04
  - title: SmolLM3官方发布说明
    url: https://huggingface.co/blog/smollm3
    version: blog仓库e59fe9267cd24ecf0fe431eb7a38ec933789cc38
  - title: Smol Training Playbook
    url: https://huggingface.co/spaces/HuggingFaceTB/smol-training-playbook
    version: 179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9
  - title: SmolLM训练与评测代码
    url: https://github.com/huggingface/smollm/tree/2d5a30033dce0eaf0fbfd53e51a0182e8e5cd6b7/text
    version: 2d5a30033dce0eaf0fbfd53e51a0182e8e5cd6b7
---

# SmolLM：小模型怎样把有限容量用好

假设学习助手每天要处理一万次短请求：把一句话改得更清楚、从练习记录里找出日期、根据一段材料回答问题。一个很大的模型可能做得更好，但每次加载、计算和等待也有代价。能不能把常见任务交给更小的模型？

SmolLM 是 Hugging Face 团队围绕这个问题做的一组文字模型。第一、二代提供 135M、360M 和 1.7B 三种规模，第三代主要发布 3B。M 是百万，B 是十亿：135M 大约有 1.35 亿个参数。它们适合用来观察，小模型的能力如何随数据、训练长度和后训练改变。

这里先分开三件事：**模型有多大、模型读过多少数据、运行时要保留多少状态**。SmolLM2-135M 的 BF16 权重约占 0.25 GiB，却读过 2 万亿个训练 token。能把成品放进普通设备，和能在普通设备上重做它的完整预训练，是两种条件。2T训练量来自[135M官方模型卡](https://huggingface.co/HuggingFaceTB/SmolLM2-135M/blob/93efa2f097d58c2a74874c7e644dbc9b0cee75a2/README.md)；0.25 GiB是按134,515,008个参数、每参数2字节计算的权重存储量，运行过程还需其他内存。

第一、二代主要面向英语。第三代主要支持英语、法语、西班牙语、德语、意大利语和葡萄牙语，也读过较少的中文等数据。因而在中文学习助手项目里，可以用它研究训练方法、做双语对照；是否适合直接承担中文任务，要用自己的中文题目检查，不能由“多语言”三个字决定。[官方模型卡](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/a07cc9a04f16550a088caea529712d1d335b0ac1/README.md)

## 三代解决的问题不一样

| 版本 | 主要变化 | 读资料时抓住的问题 |
|---|---|---|
| SmolLM，2024 | 教育性网页、合成教材和故事、教育性Python代码；135M/360M约600B训练token，1.7B约1T | 容量有限时，给模型读什么更有用？ |
| SmolLM2，2024发布、2025论文 | 同样三种规模，训练量增至2T/4T/11T；补数学、代码、指令数据 | 更多训练怎样和更好的数据配合？小数据集会不会被反复读太多遍？ |
| SmolLM3，2025 | 3B、多语言、分阶段混合、64k上下文训练、思考与直接回答两种模式 | 如何同时照顾能力、长输入、生成成本和指令遵循？ |

T 是万亿。这些是报告给出的近似训练量，计的是模型实际看到的 token，包含重复阅读，不是互不重复的原始语料大小。SmolLM3 的固定主训练配置换算约为 11.136T，再加约 0.099T 长上下文训练，解释了资料中约 11T 与 11.2T 两种概括。[SmolLM2论文](https://arxiv.org/abs/2502.02737v1)、[训练配置](https://github.com/huggingface/smollm/tree/2d5a30033dce0eaf0fbfd53e51a0182e8e5cd6b7/text/pretraining)

SmolLM3 并非把旧的 1.7B 加宽后继续训练。它更换了规模、分词器和多项训练安排。跨代成绩可以说明整套方案进步，不能单凭这组对比算出“某一种技术贡献了几分”。

## 第一代：先改善读物，再观察小模型

第一代的材料包含三类值得分清的数据：

- **FineWeb-Edu**：从网页中筛选有教育价值的内容。材料原先由人写成，模型辅助评分筛选。
- **Cosmopedia v2**：由模型生成的教材式解释与故事。这里改变了内容来源，不只是筛选方式。
- **Python-Edu**：从代码中挑出更适合学习的片段。能运行的代码、清楚示范知识的代码，并不是同一个标准。

设想两段关于循环的文字。一段只有“使用循环即可”，另一段包含问题、代码、输出和错误解释。后者更可能让有限容量的模型接触到完整的关系。但“教育性”并不保证事实正确，也不代表其他类型的网页没有价值。评分标准本身决定了什么会留下来。

第一代还说明，后训练数据需要匹配模型能力。Instruct v0.1 使用一组指令数据并进行偏好优化；v0.2 换成更适合小模型的混合，加入短日常对话。团队观察到问候、角色说明和保持话题等行为改善。读到后来的 v0.2 权重时，不能照搬 v0.1 的所有训练步骤。[第一代Instruct版本记录](https://huggingface.co/HuggingFaceTB/SmolLM-360M-Instruct/blob/73b7144f76331266f5f45d5642fd8da653583b13/README.md)

这和教学也有相似之处：给新手大量难题，不一定比给他合适的练习有效。不过模型不是学生，这个类比不能替代实验；模型究竟学到了什么，仍要用未见过的任务验证。

## 第二代：架构相近，训练却不能照旧

SmolLM2 保留三种规模，但训练数据和训练量发生了明显变化。1.7B 的训练量约为第一代的十一倍。研究重点由“挑一批好读物”进一步变成“不同阶段应该读多少、怎样挑、怎样验证”。

### 数学网页为什么需要重新抽取

网页下载下来，不等于数学内容已经保留。公式可能藏在特定 HTML 标记里，解答可能在论坛回帖中。早期网页清洗规则还可能把含 `{` 的页面过滤掉，而 LaTeX 公式恰好经常使用花括号。

FineMath 的流程经历了失败和修改：先识别数学相关内容，发现第一版训练效果不及基线，再扩大候选来源、改善公式抽取、重新评分。它进一步区分“提到了数学”和“包含清楚的推理与解答”。最后还要去重、筛语言，并检查和评测题的文本重合。

这里有两种常被混在一起的损失：**抽取阶段丢掉了有用文字**，以及**评分阶段留下了不合适的文字**。第一种不是把分类阈值调低就能补救，因为文字可能早已不存在了。[FineMath管线说明](https://github.com/huggingface/smollm/blob/2d5a30033dce0eaf0fbfd53e51a0182e8e5cd6b7/text/data/finemath/README.md)

### 1.7B 的四阶段课程

下表按论文的近似阶段描述。百分比的分母是该阶段训练 token 总数。

| 已训练到的区间 | 网页 | 代码 | 数学 | 合成教材 |
|---|---:|---:|---:|---:|
| 0—6T | 90% | 10% | 0% | 0% |
| 6—8T | 75% | 20% | 5% | 0% |
| 8—10T | 74% | 16% | 10% | 0% |
| 10—11T | 58% | 24% | 14% | 4% |

后期提高代码和数学比例，是在有限预算内改变能力方向。高质量数学语料比普通网页少，若从第一步起就给很高权重，它很快会被反复看到。把一部分材料放到后期，能让模型已有一定基础后再集中学习。

但论文没有证明“所有模型都应该先网页、后数学”。135M 和 360M 就采用了针对各自训练预算选择的单阶段混合，而非完整复制 1.7B 的四阶段路线。模型规模不同，吸收难题的条件和合适的数据比例也会不同。

### 基础能力和聊天能力分别检查

Base 版本训练的是根据前文预测后文。Instruct 版本继续学习“用户提问—助手回答”的格式与内容。SmolLM2 的后训练包括：

1. 用 SmolTalk 做**监督微调（SFT）**：直接学习示范答案。小规模版本使用更合适的 smol-smoltalk，删减部分难题和复杂任务。
2. 用成对偏好数据做**直接偏好优化（DPO）**：比较同一问题的较好与较差回答，调整它们相对于参考模型的概率关系。

它没有因此变成一个能可靠核验所有答案的系统。论文中，1.7B 指令模型的指令遵循进步明显，但并非每项数学、代码和对话指标都超过其他同量级模型。某个模型“总体不错”也不表示它能正确处理你的日期计算、中文解释或工具参数。

## 第三代：多语言、长上下文和两种回答方式

SmolLM3 把主要规模提高到 3B，采用约 12.8 万词表。词表里的一个位置对应一个 token ID；增大词表可能减少同一段文字需要的 token 数，却会扩大词嵌入矩阵。因此多语言压缩和参数预算要一起考虑。

### 看懂结构表，再谈“高效”

下面是固定模型配置，不是按模型名四舍五入推出来的尺寸。

| 模型 | 层数 $L$ | 隐藏宽度 $d$ | 前馈中间宽度 $f$ | 查询头 / KV头 | 每头宽度 |
|---|---:|---:|---:|---:|---:|
| SmolLM2-135M | 30 | 576 | 1536 | 9 / 3 | 64 |
| SmolLM2-360M | 32 | 960 | 2560 | 15 / 5 | 64 |
| SmolLM2-1.7B | 24 | 2048 | 8192 | 32 / 32 | 64 |
| SmolLM3-3B | 36 | 2048 | 11008 | 16 / 4 | 128 |

第一代对应规模的主要尺寸与第二代相同。它们都是稠密模型：每个 token 都经过各层的主要矩阵，并没有只激活少数专家的 MoE 路由。

**分组查询注意力（GQA）**让多个查询头共享键和值。以 SmolLM3 为例，对一个宽度 2048 的 token 表示：

- 查询投影产生 $16\times128=2048$ 个数。
- 键投影和值投影各产生 $4\times128=512$ 个数。
- 每组 4 个查询头读取同一组键和值，但各自算注意力权重。

查询 $Q$ 可以理解为当前位置用来查找相关信息的表示，键 $K$ 用来与查询匹配，值 $V$ 携带被取回的内容。它们都是从输入经矩阵乘法得到的数值表示，不是人工填写的标签。单个头的计算是：

$$
\operatorname{Attention}(Q,K,V)
=\operatorname{softmax}\left(\frac{QK^\mathsf{T}}{\sqrt{d_h}}+M\right)V.
$$

$d_h$ 是每头宽度，SmolLM3 中为 128；$M$ 是掩码，未来位置被屏蔽。softmax 把匹配分数变成和为 1 的权重。GQA 减少的是独立 KV 投影和缓存，并未取消查询之间的差别。

代码中可以顺着 `q_proj/k_proj/v_proj → apply_rotary_pos_emb → past_key_value.update → attention → o_proj` 阅读。缓存更新发生在扩展 KV 头数之前，因此长期保留的是 4 个 KV 头，而非为 16 个查询头永久复制四份。[Transformers v4.53.0实现](https://github.com/huggingface/transformers/blob/v4.53.0/src/transformers/models/smollm3/modeling_smollm3.py#L123)

### 不加位置旋转的层，还在做注意力

普通 RoPE 层会随 token 位置旋转查询和键的一部分数值。对一对坐标 $(a,b)$，角度为 $\theta$ 的旋转是：

$$
(a,b)\mapsto(a\cos\theta-b\sin\theta,\ a\sin\theta+b\cos\theta).
$$

位置不同，旋转角度不同，点积因此能反映相对位置。SmolLM3 每四层有一层不做这种旋转，称为 **NoPE** 层。其余三层仍使用 RoPE。NoPE 层依然计算 Q、K、V，遵守因果掩码。开启缓存时，它也要保存键和值。

有个字段很容易读反。指令版配置中的 `no_rope_layers` 以 `1, 1, 1, 0` 为一组，重复九次。[注意力代码](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/models/smollm3/modeling_smollm3.py#L147)把每个值直接赋给 `use_rope`，所以 1 才做旋转，0 跳过。接下来另一个判断看有没有传来缓存。36 层中 27 层做旋转，启用普通动态缓存时仍有 36 层保存键和值。这里核对的配置也没有启用滑动窗口。

### 同一张词表，输入输出共用

输入端把 token ID 变成 $d$ 个数，使用大小为 $V\times d$ 的词嵌入矩阵。输出端把最后的表示变成 $V$ 个候选 token 的分数。**权重共享（tied embeddings）**让两端共用一份参数。

SmolLM3 的这一矩阵有：

$$
128256\times2048=262668288
$$

个参数，约 2.63 亿。另造一份相同大小的输出矩阵会明显增加小模型的预算。共享不是免费午餐：它限制了两端可以独立学习的方式。Playbook 的对照也会同时调整层数以接近预算，阅读时要看清比较的是整套设计还是单一变量。

### 从大量文本到双模式助手

SmolLM3 的阶段可以这样连起来：

```mermaid
flowchart LR
  accTitle: SmolLM3从预训练到助手的阶段
  accDescr: 模型先进行分阶段预训练，再进行32k与64k长上下文训练；随后学习推理材料，进行双模式监督微调，最后通过偏好优化与检查点合并形成发布模型。
  A[分阶段预训练] --> B[32k与64k长上下文训练]
  B --> C[推理材料中期训练]
  C --> D[双模式监督微调]
  D --> E[偏好优化与检查点合并]
```

预训练仍覆盖网页、代码和数学。前期建立较广的语言与知识基础，后期增加代码、数学等材料。中期训练集中吸收较长的推理示范；随后 SFT 学习什么时候详细展开，什么时候直接回答，并补充指令、对话和工具格式。

团队最后使用 **锚定偏好优化（APO）**。与只关心成对概率差的目标相比，它的设计显式控制较好和较差回答的概率移动方向。这里采用的是 APO-zero，目标是提高所选较好回答的相对概率、压低较差回答。更强模型生成的回答用于偏好数据时，仍需过滤；“来自更强模型”不等于逐题正确。

**发布版 SmolLM3 没有使用强化学习。** 后来的 Playbook 另外记录了从该模型出发做 GRPO/RLVR 的实验。那些实验说明了长度奖励和数学表现的取舍，不能把其结果算成发布权重的能力。

早期发布博客、总览图和后来的 Playbook 对中期训练轮数、SFT数据量有差异。例如早期博客写中期训练约35B独特token、4轮；后来的 Playbook 和公开配方为约35.2B、5轮。本章解释阶段作用；需要复现实验时以选定提交的配置为起点，不能把几份资料的最大数字拼成一条训练日志。[后训练配方](https://github.com/huggingface/alignment-handbook/tree/fedd1bb5a73d28a6899c3c3f19ac996255a8c31e/recipes/smollm3)

## 思考更长，不一定每项都更好

SmolLM3 使用同一份指令模型，通过聊天模板选择思考模式。`enable_thinking=False` 关闭扩展思考；系统消息里的 `/think` 或 `/no_think` 会覆盖这个参数。它们是这个模型学过的约定，不是任意模型都认识的通用开关。

下面选取官方模型卡同一组发布评测，数字为百分制结果。它们属于作者报告，不是本书新增测量。

| 任务 | 直接回答 | 扩展思考 | 读法 |
|---|---:|---:|---|
| AIME 2025数学竞赛题 | 9.3 | 36.7 | 较长生成有明显收益，仍远非全部正确 |
| GPQA Diamond | 35.7 | 41.7 | 复杂知识推理有所改善 |
| IFEval指令遵循 | 76.7 | 71.2 | 并非所有任务都随思考变好 |

AIME 2025 题目少，多次采样的平均正确率和“多试几次至少成功一次”的概率不同，复现时要保留采样次数、温度和答案提取方式。IFEval 检查的是可核验的指令约束，例如格式、数量等，也不能直接替代事实正确率。[官方评测代码与协议](https://github.com/huggingface/smollm/tree/2d5a30033dce0eaf0fbfd53e51a0182e8e5cd6b7/text/evaluation/smollm3)

对学习助手，先把任务分清：抄出练习日期未必需要长推理；分析一道多步题可能受益。除了正确率，还记录输出 token 数、首字等待和完整回答时间。无论是否输出推理文字，都要独立检查最终答案，不能把写得长当作做对了。

## 能读多长，和能用好多长，分别算

SmolLM2 的主要发布版支持 8192 token。后来的 1.7B-Instruct-16k 分支用约 1.5 万条长短混合样本继续微调，扩大到 16384。官方报告中，HELMET 8k 平均分由 35.87 到 37.24，但所列短任务平均由 35.71 降到 32.06。这是一个明确的能力取舍，不是把配置数字改大便获得的免费升级。[16k模型卡](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct-16k/blob/e6176739e9ab04f510137531200981d8401263f9/README.md)

SmolLM3 训练到 64k，再用 YaRN 调整位置编码以外推到 128k。三个数字应分别记：训练见过的长度、配置允许的长度、特定任务上测得有效的长度。Playbook 报告扩到 256k 后表现下降，不能把“能设置到256k”写成同等质量承诺。

大海捞针测试是在长文中插入信息，再要求找出来。它能检查某类检索能力，却不能覆盖长文归纳、跨段推理、干扰信息判断。SmolLM2 论文中捞针表现很好，HELMET 的部分真实长文任务仍有明显差距，正好说明两者不能互相替代。

## 把资源分成三本账

**第一本：权重。** 每个 BF16 参数用 2 字节。GB 按十进制 $10^9$ 字节，GiB 按 $2^{30}$ 字节；下面统一用 GiB。

**第二本算推理过程。** 自回归生成时，可以保存前文各层的键和值，称为 KV cache。启用普通未量化缓存时，按以下公式估算有效内容。

$$
M_{\mathrm{KV}}=2LBSH_{\mathrm{KV}}d_hb.
$$

最前面的 2 表示 K 和 V 两份；$B$ 是同时处理的序列数，$S$ 是已缓存的 token 数，$H_{\mathrm{KV}}$ 是 KV 头数，$b$ 是每个数的字节数。还要加临时张量、运行库和可能预留的缓存空间。

**第三本：训练过程。** 全量 AdamW 训练还要存梯度、主权重和两个优化器统计量。一种实现采用 BF16 权重2字节、BF16梯度2字节、FP32主权重4字节、FP32一阶与二阶统计量各4字节，合计16字节/参数；若梯度存FP32，则是18字节/参数。不同框架不一定采用同一组合。

<div class="measurements" tabindex="0" role="region" aria-label="四种规模的资源估算，宽表可横向滚动">

| 模型 | 精确参数数 | BF16权重 | batch=1、8k的BF16 KV | 全量训练状态，16—18字节/参数 |
|---|---:|---:|---:|---:|
| 135M | 134,515,008 | 0.251 GiB | 0.1758 GiB | 2.00—2.25 GiB |
| 360M | 361,821,120 | 0.674 GiB | 0.3125 GiB | 5.39—6.07 GiB |
| 1.7B | 1,711,376,384 | 3.188 GiB | 1.5000 GiB | 25.50—28.69 GiB |
| 3B | 3,075,098,624 | 5.728 GiB | 0.5625 GiB | 45.82—51.55 GiB |

</div>

表中推理假定启用普通未量化KV缓存；实际运行也要核对 `use_cache` 等设置。训练状态列**不含激活、临时计算、分布式通信缓冲**，也不把推理 KV 列加进训练。训练通常保留用于反向传播的激活，和自回归推理缓存是不同用途。1.7B 的 KV 反而比 3B 大，是因为前者使用 32 个 KV 头，后者只有 4 个，不能只按总参数比较。

同一份 3B 模型在 64k 时，普通 BF16 KV 约为 4.5 GiB；128k 约为 9 GiB。长上下文会让“小模型”的运行内存显著增长。4位权重的理想存储量为参数数乘0.5字节，但量化元数据、未量化层和KV另算；小模型量化后也可能掉分。

| 手头条件 | 合适的实践起点 | 需要另外核算 |
|---|---|---|
| CPU | 参数计算、分词、短输入推理、自己写很小的教学模型 | 内存足够不保证生成快；先用少量题测速度 |
| 约8—12 GiB单卡 | 135M/360M的短序列小实验；较大模型的量化推理或低秩微调候选 | 上表只是下界，先跑一步检查峰值 |
| 约24 GiB单卡 | 1.7B/3B短上下文推理、LoRA类实验 | 常规1.7B全量Adam状态已超过24 GiB，需改变精度/优化器/卸载/分片策略 |
| 多卡 | 更长序列、全量训练、较高吞吐 | 权重/梯度怎样分片、通信和有效token batch，而非把单卡显存简单相加 |

LoRA 只训练附加的低秩矩阵，减少可训练参数及其梯度、优化器状态；它仍然要加载基础模型，并保留反向计算所需内容。QLoRA 再压缩基础权重，也不是把整次训练所有张量都变成4位。有关各项内存的拆分见[显存账本](../resources/memory-ledger)。

### 同一份模型，缓存到底开没开？ {#switches}

你查到指令版 [config.json](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/fcdab600285a1a9288ed2b08a38e2499bb9cca79/config.json) 里的 `use_cache` 是 `false`，同事却在生成时读出了缓存。先请他把调用的那一行也贴出来。

在 Transformers 4.57.6 里，可以沿两条路查。

- **直接算一次** `model(input_ids)`。没有传入旧缓存，也没有另开缓存时，指令版的模型配置默认关闭缓存。[Base 版配置](https://huggingface.co/HuggingFaceTB/SmolLM3-3B-Base/blob/d78a42f79198603e614095753484a04c10c2b940/config.json)同一项是 `true`。
- **连续生成** `model.generate(input_ids)`。加载检查点时还会查找 [generation_config.json](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/fcdab600285a1a9288ed2b08a38e2499bb9cca79/generation_config.json)。这份指令版文件没有写 `use_cache`。[生成配置类](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/configuration_utils.py#L348)给缺省项填入 `True`，[生成循环](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2563)再把它传给前向计算。如果只用模型配置新建模型，没有另外加载生成配置，结果可能不同。

复现实验时可以先打印 `model.config.use_cache` 和 `model.generation_config.use_cache`，再把这次调用用的开关写明。想确认是否真的复用了前文，记录每次送进模型的长度。看[四个输入、三个输出的对照](../course/13-inference-deployment/kv-cache#four-plus-three)，两种运行最后拿到同一串编号，中途做的工作却不一样。

同一模型的训练样本也有类似的核对办法。把 [SmolLM3 的两版聊天模板](../course/10-finetuning/chat-templates-and-labels#assistant-span)互换，输入编号可以完全相同，参与计分的位置却从十个变成三个。

### 先拿一个文件检查算式 {#weight-files}

135M 这一行到底是怎么核对的？先用下面的程序从层数、矩阵形状推得 134,515,008 个参数。再看这个版本的权重文件，里面有 272 个张量，类型都是 BF16。逐个把各维长度相乘再相加，也得到 134,515,008。这个配置共享输入、输出两张表的权重，文件中只存一份。

每个数占两个字节，数据区共 269,030,016 字节。加上 30,536 字节的文件头，才是文件长度 269,060,552 字节。对照 [Pythia 的文件](../labs/count-model-parameters#stored-elements)，就知道为什么不能给所有模型都套用“文件长度除以 2”。

3B 则分成两个文件。第一份存 2,483,142,656 个数，第二份存 591,955,968 个。两边没有重名张量，相加后才对得上表格。两份文件合计 6,150,235,008 字节，含文件头。在磁盘上分成两份便于保存和传输，推理时放到几张卡上仍由加载方式决定。

### 一个不下载权重的核算程序

将下列代码保存为 `smol_budget.py`，在安装好 Python 的环境运行 `python -X utf8 smol_budget.py`。只使用标准库。参数公式适用于这里没有线性偏置、使用共享词嵌入和三矩阵门控前馈网络的配置。

```python
models = {
    # L, d, f, vocab, KV头数, 每头宽度
    "135M": (30, 576, 1536, 49152, 3, 64),
    "360M": (32, 960, 2560, 49152, 5, 64),
    "1.7B": (24, 2048, 8192, 49152, 32, 64),
    "3B": (36, 2048, 11008, 128256, 4, 128),
}

def budget(spec, batch=1, length=8192):
    if type(batch) is not int or type(length) is not int:
        raise TypeError("batch和length必须是整数")
    if batch < 1 or length < 1:
        raise ValueError("batch和length必须大于0")
    layers, width, ff, vocab, kv_heads, head_dim = spec
    attention = 2 * width**2 + 2 * width * kv_heads * head_dim
    feed_forward = 3 * width * ff
    norms = 2 * width
    parameters = vocab * width + layers * (
        attention + feed_forward + norms
    ) + width
    kv_bytes = 2 * layers * batch * length * kv_heads * head_dim * 2
    return parameters, 2 * parameters / 2**30, kv_bytes / 2**30

for name, spec in models.items():
    count, weights, cache = budget(spec)
    print(f"{name:>4}: {count:,} 参数，权重 {weights:.3f} GiB，KV {cache:.4f} GiB")

assert budget(models["3B"], length=16384)[2] == 2 * budget(models["3B"])[2]
```

输出中的四个参数数应和上表一致。这里的注意力参数由 Q、输出投影两份 $d\times d$，以及 K、V 两份 $d\times H_{\mathrm{KV}}d_h$ 组成。前馈网络有 gate、up、down 三个矩阵，共 $3df$ 个参数；每层两个归一化各有 $d$ 个缩放参数，最后再有一层归一化。

若拿它去算有偏置、不共享输出层或MoE模型，结果就会少算或错算。看到差异时先检查结构假设，不要先改整数让它“对上模型名”。

## 从零训练的账，不能由权重大小推出来

稠密Transformer训练常用 $C\approx6NT$ 粗估总运算量，$N$ 是参数数，$T$ 是训练token数。它忽略或简化了长序列注意力、重计算等成本，只适合初步量级判断。

代入名义1.7B和11T，约得 $1.12\times10^{23}$ FLOPs。这说明小成品背后可以有很大的训练投入。SmolLM2论文报告使用256张H100；SmolLM3发布说明报告384张H100、约24天有效训练。后来的Playbook把停机、消融和重启也计入，得到约437,760 GPU小时的研发资源表。它们的分母不同，不能拿来当两次互相矛盾的“总成本”。

如果只想让学习助手适应自己的练习记录格式，通常先比较现成模型提示、检索、SFT或LoRA。为了理解训练原理而从零训练很小的模型也很值得做，但不需要用11T预训练的目标衡量一次教学实验。[相关方法各自改变什么](../course/01-understanding-models/prompt-retrieval-finetuning)

假设一个批次拆成两份，分别留下两个和六个有效目标。每份的平均损失各占一半时，前一份中每个目标的权重是后一份的三倍。用[小批次实验](/zh-cn/labs/microbatch-reduction#pick-the-denominator)换一次分母，再对照[日志和梯度的算例](/zh-cn/papers/ultrascale-pipeline#logged-and-backward)，找出哪一步决定更新时每个目标占多少。

## 开放到了哪一步

SmolLM家族提供了权重、模型配置、主要训练配方、评测代码，以及多种数据和中间检查点。这让我们能追到很多选择的来由。它仍不意味着每个训练时刻、每个原始网页、所有过滤日志与每个软件依赖都被完整封存。

例如已核快照的去污染目录仍有外部管线入口，某些训练配置含团队内部存储路径；SmolLM3的发布说明与后续配方还存在版本差异。复现应该固定模型、代码、数据和协议，并记录改动，不能只运行一个叫 `train.py` 的文件就宣称重现整代模型。

截至本章资料核查，还可见 SmolLM2 的SFT-only检查点、16k分支，以及 SmolLM3 的GSM8K专项SFT检查点。后者是窄任务训练，所用512生成token、零样例聊天格式与主发布评测不同；它的数字不能直接接在主发布排行榜上当作同协议进步。这些分支适合研究训练阶段和任务取舍，而不是按名字排序后认定越新越适合所有任务。

## 练习：为学习助手做一次选择

**1. 3B 比 1.7B 参数更多，为什么8k缓存更小？**

<details>
<summary>查看答案</summary>

答案：缓存由层数、序列数、长度、KV头数、每头宽度和精度决定。1.7B为24层、32个64维KV头；3B为36层、4个128维KV头。代入公式分别约1.5 GiB和0.563 GiB。权重大小与缓存大小没有固定比例。

</details>

**2. 一张24 GiB卡能放入1.7B BF16权重，是否就能按常规AdamW全量训练？**

<details>
<summary>查看答案</summary>

答案：不能据此判断。仅16字节/参数的训练状态就约25.50 GiB，尚未加入激活。可以考虑低秩微调、不同优化器状态精度、卸载或分片，并实际量一次训练峰值。

</details>

**3. 助手的任务是从一段材料中提取日期。应该默认打开长思考吗？**

<details>
<summary>查看答案</summary>

答案：先在固定题集上比较两种模式，检查提取正确率、格式、输出长度与时间。任务本身不要求长解释；打开长思考也可能降低格式遵循。决策来自任务评测，而非“思考模式一定更强”。

</details>

**4. 模型使用过中文数据，能否直接用英语评测成绩保证中文效果？**

<details>
<summary>查看答案</summary>

答案：不能。至少准备中文解释、数字单位、中英混排、原文引用与无法回答等案例，保留未用于调参的测试题。语言是否出现于训练，与特定中文任务是否可靠是两回事。

</details>

继续阅读[SmolLM训练带读](../papers/smollm-training)，我们把注意力从成品转向实验过程：如何判断数据真的有用、怎样控制重复次数、如何从看起来平稳的训练中发现问题。
