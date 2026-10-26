---
{
  "id": "model-seed-code",
  "title": "Seed代码路线：怎样挑教材，怎样补程序，怎样算速度",
  "description": "从评分器挑错材料到扩散反复修整，区分公开模型、输入协议与可核查的计算代价。",
  "kind": "model", "part": "Seed与推理训练", "order": 170,
  "sourceChecked": "2026-10-26", "family": "Seed",
  "versions": ["Seed-Coder-8B-Base", "Seed-Coder-8B-Instruct", "Seed-Coder-8B-Reasoning", "Seed Diffusion Preview", "Stable-DiffCoder-8B-Base", "Stable-DiffCoder-8B-Instruct"],
  "prerequisites": [{"id":"course-tokenizers-bpe","title":"文字怎样变成编号","link":"/zh-cn/course/05-text-language/tokenizers-and-bpe"}],
  "related": ["paper-seed-coder", "paper-seed-diffusion", "paper-stable-diffcoder", "course-data-mixtures", "course-diffusion-language-models", "model-seed-continuous", "paper-cola"],
  "sources": [
    {"title":"Seed-Coder report","url":"https://arxiv.org/abs/2506.03524v2","version":"v2，全文及附录；与固定仓库PDF去重"},
    {"title":"Seed Diffusion report","url":"https://arxiv.org/abs/2508.02193v1","version":"v1，全文；未公开参数与系统细节保持未知"},
    {"title":"Stable-DiffCoder report","url":"https://arxiv.org/abs/2601.15892v2","version":"v2全文与公开推理采用路径；固定8B配置"},
    {"title":"Seed-Coder Base配置","url":"https://huggingface.co/ByteDance-Seed/Seed-Coder-8B-Base/blob/049f843238b40ea67671836204f3d8585a679327/config.json","version":"固定配置与权重名称索引，未下载权重"}
  ]
}
---

# Seed代码路线：怎样挑教材，怎样补程序，怎样算速度

## 1. 写得整齐，和算得正确，是同一件事吗

设想要教模型写程序，手边有许多现成文件。一份程序注释完整、变量名清楚，却把“温度小于0或大于1”写成了“小于0并且大于1”。另一个文件挤满数字，看起来像无意义的表，实际上保存着显示屏需要的图案。只凭注释数量或数字比例来筛选，可能留下前者、删掉后者。

Seed-Coder研究的是怎样让语言模型帮助挑选代码训练材料。Seed Diffusion研究的是生成时能否一次处理多个位置，再反复修整。这两项工作都围绕代码，却改变了不同环节：一项主要改进训练数据和后训练配方，另一项探索生成顺序与推理效率。不要把它们理解成同一模型换了名字。

读本页时可以一直带着三个问题：评分是谁给的？模型实际看到什么输入？报告的速度究竟计了哪些工作？它们分别通向数据、模型和系统。

## 2. 三种Coder版本，经历不同的训练

Seed-Coder公开了Base、Instruct和Reasoning三个8B版本。Base先学习大量代码与代码相关文本，适合继续训练和补全研究。Instruct在Base上学习“要求—回答”，再通过偏好优化改善回答。Reasoning从Base出发，先用筛选后的推理示例热身，再用强化学习增加正确程序的概率。

Reasoning没有简单接在Instruct后面。报告解释，他们在试验中观察到那条路径可能影响推理模式，因此采用另一条起点。这是该工作的选择，不能推广成“所有推理模型都不能从指令模型继续训练”。

| 公开配置 | 最大位置数 | 保存精度 | 消息模板 |
|---|---:|---|---|
| Base | 32768 | BF16 | 未提供聊天模板 |
| Instruct | 32768 | BF16 | 可接受显式system；没有时补默认system |
| Reasoning | 65536 | FP32 | 不接受首条system，要求交替的对话形式 |
| Reasoning-bf16 | 65536 | BF16 | 与Reasoning相同 |

这些是固定公开版本的配置，不等于每个长度的答案质量都有保证。FP32与BF16描述数值存储精度；更低精度可能节省容量，却不能仅由配置文件确认两套权重在每个元素上如何转换。上下文还要容纳输入、历史和新输出，不能把65536全部当作新回答预算。

## 3. 让模型给教材打分，仍要先决定什么算好

Coder先对仓库和文件去重，做基本规则与语法处理，再用教师模型评分。教师依据可读性、模块化、清晰度和可复用性评价文件；随后用222066份教师标签训练一个1.3B回归评分器，让较便宜的模型处理更多文件。回归在这里就是预测一个数，而不是直接生成代码。

一个标签为0的文件可能包含大量配置或常量。这个判断服务于预训练材料选择，不是在宣布该文件对软件没有用。教师也可能偏爱格式整齐的网页，低估论坛讨论；报告因此采用类别相关的筛选和采样处理。把手写规则换成模型，并没有消除评价标准和偏差。

本书的原创伴随实验生成704份小程序。人工风格规则保留176份带文档注释的程序，其中正确88份，保留集正确率仍为50%。同数量的固定哈希抽样保留93份正确程序，正确比例略高，但只覆盖62个有正确样本的语义组；风格筛选覆盖88组。两项指标不一致，提醒我们同时检查正确性、数量与覆盖。这不是Seed教师模型的实测。

<SeedCodeFilterLab />

训练消耗量也要单独记。报告说Coder预训练消耗6万亿token，包含常规和继续训练阶段；不能据此断言收集了6万亿互不重复的token。相同材料可以重复进入训练，见[数据混合主线](/zh-cn/course/08-data-pretraining/data-mixtures)。

## 4. 为什么补中间，要先读后面的代码

假设原句是`return price * count`，我们删掉`price`中间的`ic`。此时前缀是`return pr`，后缀是`e * count`。模型如果只看前缀，很难知道要补成哪个名称；后缀提供了另一侧的约束。

Coder的FIM把原文切成前缀、中间、后缀，采用SPM排列：

```text
<[fim-suffix]>后缀<[fim-prefix]>前缀<[fim-middle]>中间
```

训练时让模型预测最后的中间段。实际应用先给到`<[fim-middle]>`，等待生成。报告在字符位置切分，允许切口落在单词内部；这与“先分词、再挖完整token”不是相同的数据过程。公开tokenizer配置里前缀、后缀、中间的特殊ID分别是124、125、126。

还要选择正确的消息形式。Base没有聊天模板；Instruct会在缺省时补一条system；Reasoning的模板没有自动插入`<think>`。把裸补全、聊天请求和思考标签任意拼在一起，可能改变模型面对的任务。FIM与[GLM补空实验](/zh-cn/labs/glm-blank-infilling)都涉及挖空，但拼接、位置和可见性应按各自设计解释。

## 5. 报告写36层，下载配置为什么是32层

这是一个需要保留的来源差异。Coder报告第12页写36层；四份公开配置都写32层，Base权重索引也只列第0至31层。进行公开模型的源码与容量分析，应采用对应检查点的配置，同时说明报告的数字不同。

公开结构隐藏宽度4096，MLP中间宽度14336，查询32头、键值8头，词表155136，输入embedding与输出投影不共享。按这些配置做参数算术，得到8250462208，约8.25B；乘每个BF16参数2字节，与索引给出的总字节数一致。

这个计算核对了结构记录，没有读取权重数值。约16.50GB的BF16参数存储也不是运行总内存：还需激活、KV缓存、临时张量和运行时。训练还要额外保存梯度、优化器状态等。不能因型号叫8B就默认任意机器可以直接训练。

## 6. Diffusion为什么要改已经写出来的词

普通遮词训练让每个位置要么是正确词，要么是`[MASK]`。模型容易学到“只要看得见，就值得相信”。但真正生成时，可见词可能是上一轮填错的。如果推理永远复制它，就失去了纠错机会。

Seed Diffusion在前80%的扩散训练步骤使用mask噪声，在后20%额外加入编辑噪声，包含插入、删除和替换，让模型重新评估可见内容。接着，它从自己的多条生成轨迹中筛选较好的路径继续学习，并研究怎样减少去噪轮数。

推理采用块内并行、块间有顺序的方式：先完成前一块，缓存其信息，再处理后一块。因此它并不是“整段代码只计算一次就完成”。每轮处理多个位置也有开销，改错、反复修改和最终验证都需要计入成本。进一步推导见[Seed Diffusion带读](/zh-cn/papers/seed-diffusion)与[扩散语言模型主线](/zh-cn/course/09-modern-architectures/diffusion-language-models)。

## 7. Stable-DiffCoder怎样把旧知识接到新练习上

2026年的Stable-DiffCoder沿用Seed-Coder架构、数据与训练流程，把研究重点放在“已会写代码的AR模型怎样稳定转为小块扩散”。最终8B从退火前检查点继续训练1.3T token，采用块长4、8192上下文和无logit shift，再使用原SFT数据。这1.3T是新增阶段的消费，不能抹去此前的AR训练成本。

它用逐渐增加腐化难度的warmup缓和切换，还处理小块训练里的空监督：四个位置各以1/4概率遮住，平均空一格，却有81/256的概率一格都没空。把概率下限设为1/4只保证期望；抽到零空位后均匀补遮一位，才保证这一块产生监督。两种操作改变的分布不同。

| 路线 | 本页关注的问题 | 不应混同的部分 |
| --- | --- | --- |
| Seed-Coder | 怎样筛选教材、补全与后训练 | 教师评分不等于程序正确性 |
| Seed Diffusion Preview | 怎样允许编辑扰动、挑轨迹并减少生成成本 | 未公开完整规模，不能自动写成8B |
| Stable-DiffCoder-8B | 怎样从AR继续训练成稳定的小块扩散模型 | 1.3T不是从零总成本，8192不是32K |

公开Stable Base和Instruct都是32层配置，但tokenizer仍有32768的长度字段。分析训练范围应以对应模型与报告的8192为准，不能把分词器提示当作扩窗验证。公开推理先完成一块，再缓存干净内容；去噪的临时KV会被裁掉。例子中steps=8可以对应完整12次调用，因为还包含提示预填和干净块回填。

继续阅读[Stable-DiffCoder带读](/zh-cn/papers/stable-diffcoder)，可操作精确概率与缓存面板，并下载标准库伴随包。它还并列报告提升和退步：CanItEdit从Seed-Coder的50.5到60.0，Aider whole两次尝试却由57.1降到54.9。不同编辑协议不能用一个数字互相替代。

## 8. 一项编辑分数提高，不代表所有编辑任务都提高

报告里，Diffusion的CanItEdit为54.3，Coder Instruct为50.5，相差3.8个百分点；但Aider whole格式、两次尝试条件下，前者44.4，后者57.1。不同题集、修改格式和重试机制，会测试不同能力。不能只选一个更好的数字称作普遍胜出。

2146token/s是Seed Diffusion作者在H20上的报告。图中其他扩散模型的硬件、题集和提示条件不同，不能直接当作同设备、同输出长度的统一赛跑。该报告也未公开完整参数规模、采样器和系统实现，不能因它复用Coder数据流程就填入8B。

本书用假设代价帮助理解：输出128个位置，4块各4轮、每轮2毫秒，加预填8与验证10，共50毫秒；若每块8轮、每轮5毫秒，共178毫秒。相同预填/验证加逐位置1毫秒的对照是146毫秒。所有时间均为算例，展示需要计哪些账，不是硬件成绩。固定来源的更细核查见[Coder原文带读](/zh-cn/papers/seed-coder)。

下载[原创代码伴随包](/labs/seed-code/seed-code-companion-v1.zip)，解压后用Python3.10+运行。只用标准库，不需要下载模型或购买GPU：

```sh
python -B -X utf8 run.py --out results/my-run
python -B -X utf8 verify_saved.py results/my-run
```

包内含704份程序的生成与独立评分、固定条件、完整资源设计和来源。已有输出目录会拒绝覆盖；得到的模型调用次数应为0。筛选、补空与编辑小例子是解析机制实验，未运行的小模型与多GPU条件在设计文档中单列。

## 9. 阅读检查

<details class="check-question"><summary>1. 教师打9分，就能把文件记作正确程序吗？</summary>不能。教师可能评价注释、结构与训练效用。程序是否符合需求还需要独立检查；评分高与正确性不能互相替代。</details>

<details class="check-question"><summary>2. 6T预训练token能证明有6T独特材料吗？</summary>不能。它是训练消耗量，相同材料可能重复采样；应另报去重后规模与采样次数。</details>

<details class="check-question"><summary>3. 挖掉price里的ic，为什么不能说挖了两个token？</summary>这里只有两个字符码点，实际token数由分词器决定。字符切分和token切分是不同过程。</details>

<details class="check-question"><summary>4. 解释公开Coder权重形状时用32层还是36层？</summary>使用对应公开配置的32层，并注明报告36层与之不同；不能偷偷改报告，也不能据报告搭出不匹配的结构。</details>

<details class="check-question"><summary>5. Diffusion是否保证不再从左到右处理？</summary>不是。该版本采用块内并行、块间因果顺序，且每块可能反复计算。</details>

<details class="check-question"><summary>6. 抽样正确率略高，但覆盖组数更少，该怎么选？</summary>先明确任务需要哪些语义与覆盖。并列报告比例、数量、覆盖和失败，不能用一个指标替所有目标作决定。</details>

来源：[Coder固定报告](https://arxiv.org/abs/2506.03524v2)、[Diffusion固定报告](https://arxiv.org/abs/2508.02193v1)、[固定Instruct模板](https://huggingface.co/ByteDance-Seed/Seed-Coder-8B-Instruct/blob/1c5af72afa21c22c9272a0b60a3a404195e88fcd/tokenizer_config.json)、[固定Reasoning模板](https://huggingface.co/ByteDance-Seed/Seed-Coder-8B-Reasoning/blob/9927b7724deb1f8189da1cc6a50328dfb885d60d/tokenizer_config.json)。
