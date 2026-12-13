---
id: model-gpt-early
title: GPT 的前三步：从预训练表示，到提示中的示例
description: 沿2018、GPT-2和GPT-3原始研究，比较任务微调、固定权重的任务迁移和上下文学习，算清规模、输入与证据的边界。
kind: model
part: 语言模型的历史演进
order: 109
family: OpenAI GPT 早期研究
versions:
  - GPT，2018
  - GPT-2，2019
  - GPT-3，2020，arXiv v4
sourceChecked: 2026-09-20
prerequisites:
  - id: course-positional-information
    title: token的位置与顺序
    link: /zh-cn/course/06-transformer/positional-information
  - id: course-next-token-objective
    title: 下一个token目标与标签
    link: /zh-cn/course/05-text-language/next-token-objective
related:
  - model-gpt4-to-omni
  - paper-gpt-2018
  - paper-attention-all-you-need
  - paper-gpt-2
  - paper-gpt-3
  - lab-gpt-early
  - paper-eliza
  - model-gpt-oss
  - course-decoder-block
sources:
  - title: Improving Language Understanding by Generative Pre-Training
    url: https://cdn.openai.com/research-covers/language-unsupervised/language_understanding_paper.pdf
    version: 2018，12页，§3–5
  - title: Language Models are Unsupervised Multitask Learners
    url: https://cdn.openai.com/better-language-models/language-models.pdf
    version: 2019，24页
  - title: Language Models are Few-Shot Learners
    url: https://arxiv.org/abs/2005.14165v4
    version: v4，2020-07-22，75页
  - title: GPT-2固定实现与参数命名说明
    url: https://github.com/openai/gpt-2/tree/9b63575ef42771a015060c964af2c3da4cf7c8ab
    version: 9b63575ef42771a015060c964af2c3da4cf7c8ab
---

# GPT 的前三步：从预训练表示，到提示中的示例

中文学习助手收到一句话：“Python列表从第一个位置开始编号，所以第一个下标是1。”我们希望它判断这句话是否正确，并解释理由。

先把“解释理由”放一边，只做正确/错误判断。可以给模型许多标注好的句子，让它调整参数；也可以保留参数不动，在输入里写几道判断题，再放入这道新题。两种做法都可能改善结果，但它们改变的东西不同。

早期三代GPT正适合用来分清这件事。这篇只讨论2018–2020年的研究模型，不把后来的聊天产品、指令微调或人类偏好训练倒填进它们的训练流程。

## 同一个问题，三种工作方式

**迁移学习**是把一个阶段学到的参数或表示，用到另一个任务上。它没有规定接下来一定更新参数。

| 研究 | 怎样把预训练知识用于任务 | 任务阶段是否更新参数 |
|---|---|---|
| GPT，2018 | 给理解任务加小分类头，用标注数据微调 | 主要实验会更新主干和任务头 |
| GPT-2，2019 | 将文章、问题或翻译示例排成文本，让同一LM续写或评分 | 报告的任务迁移实验不做专门更新 |
| GPT-3，2020 | 系统比较输入中0、1、K个演示，并比较8种规模 | zero/one/few-shot实验都不更新 |

**微调（fine-tuning）**是从已有参数继续训练。**上下文学习（in-context learning，ICL）**是模型在当前输入中利用说明和示例；这里的“学习”不表示执行了一步优化器更新。输入被移走，也不能假定示例已经永久写进参数。

GPT-2沿用的“zero-shot”主要强调没有任务专门训练。它的翻译、问答实验实际放过示例。GPT-3进一步按示例数量定义zero-shot、one-shot、few-shot，因此读两篇论文时不能只看同一个英文词。[GPT-2 §3.7–3.8](https://cdn.openai.com/better-language-models/language-models.pdf)、[GPT-3 §2](https://arxiv.org/abs/2005.14165v4)

## 2018：先学续写，再学判断

先在[原始 Transformer 的翻译例子](/zh-cn/papers/attention-all-you-need#three-reads)里找出译文前缀和原文。到了 GPT 的续写任务，只给一条前缀，模型就要预测下一格，不再另设一座编码器读原文。

预训练阶段输入“列表的第一个下标是”，目标可能是后面的token“0”。这个目标直接来自文本，不需要有人另外为每个位置标“正确答案”。

设第$t$个真实token为$u_t$，模型参数为$\theta$。我们最小化负对数似然：

$$
\ell_{\rm LM}
=-\frac1N\sum_{t=1}^{N}
\log p_\theta(u_t\mid u_{<t}).
$$

$u_{<t}$表示当前位置前面的token，$N$是实际计入损失的位置数。原论文用最大化对数似然的写法；取负号后才与代码里最小化损失一致。

做判断题时，把整句送入网络，取末位置表示$h\in\mathbb R^d$，加上一个分类头。若有$C$种标签，矩阵$W\in\mathbb R^{d\times C}$把它变成$C$个分数，再做softmax。输出维度由任务的类别数决定，不是语言模型的整个词表。

微调既可以看任务标签，也可以继续预测输入文本的下一个token：

$$
\ell_{\rm task}+\lambda\ell_{\rm LM}.
$$

$\lambda$控制辅助语言建模项的份量；报告多数任务使用0.5。损失是求和还是平均也会改变这两个数的相对大小，不能只抄一个0.5就认为实现相同。

这条路线的价值是：只有少量判断题标签时，模型已经通过大量文本学到一些可利用的表示。它不是凭空理解全部语言，也不是每个任务都使用同一份最终微调权重。[2018原论文 §3](https://cdn.openai.com/research-covers/language-unsupervised/language_understanding_paper.pdf)

## 2019：任务能不能也写在文本里

假设输入变成：

```text
问：2+1等于几？
答：3

问：5+2等于几？
答：
```

语言模型还是预测下一个token，但上下文已经说明我们想要问答格式。这是本书的原创提示示意，没有声称GPT-2实际对这道中文题输出了什么。

GPT-2在更大的WebText上训练，并探索一个模型执行阅读、摘要、翻译等任务。WebText来自Reddit外链筛选和清洗后的超过800万篇文档、约40GB文本；网站投票只是一种筛选信号，不保证每篇事实正确，也不代表所有语言均衡。

它还改变了输入表示。2018公开分词代码先清理、分词、转小写，再做字符片段合并；GPT-2从UTF-8的256种字节出发，经过BPE合并，最终词表50257项。**256是基础字节种类，50257才是最终词表大小。**这种表示可以覆盖任意有效Unicode文本，但中文可能需要较多token。

本书用固定官方分词器实际测得：“你好，世界！”有6个码点、18字节、14个token。它不是“中文一个字永远几个token”的规则；合并结果取决于上下文、词表和文本。

结构上，GPT-2把LayerNorm移到每个子模块输入前，并加最后一次归一化。LayerNorm会在一个位置的特征维上做标准化和可学习的缩放/平移；放在残差相加前后，会改变信号及梯度经过模块的路径。它仍然使用因果注意力和学习到的位置表，位置窗口从512扩至1024。[GPT-2 §2](https://cdn.openai.com/better-language-models/language-models.pdf)

## 2020：模型规模和示例数量分别起什么作用

GPT-3把8种规模都训练到300B token，B表示十亿。因而175B型号这里约是1750亿参数，300B token约是3000亿个训练token。

| 报告型号 | 层数 | 上下文 | 训练token |
|---|---:|---:|---:|
| 125M / 350M / 760M | 12 / 24 / 24 | 2048 | 各300B |
| 1.3B / 2.7B / 6.7B | 24 / 32 / 32 | 2048 | 各300B |
| 13B / 175B | 40 / 96 | 2048 | 各300B |

M表示百万。规模增加并不只靠层数，隐藏宽度、头数等也变化；详细条件见[GPT-3带读](../papers/gpt-3)。这些模型在层间交替采用稠密和局部带状稀疏注意力：前者允许读取因果范围内全部位置，后者限制某些位置连接。这里没有“每token只选择几个前馈专家”的MoE路由。

训练数据包括过滤后的Common Crawl、WebText2、两组书籍和Wikipedia。小而较受重视的数据会被重复采样，数据混合不等于把所有文件均匀遍历一次。作者公开了分类过滤、近重删除和部分训练设置，但没有公开能完整重建300B训练流的全部材料。

模型规模增大与利用示例能力增强有不少正向证据，也有边界。LAMBADA的zero/one/few准确率为76.2/72.5/86.4；一个示例没有保证改善。它的zero与one/few格式还有差别，不能解释成只改变了一个纯粹的K变量。SuperGLUE测试集few-shot总体71.8，WiC只有49.4。两位加法接近满分，也不意味着五位加法可靠，后者表3.9仅9.3%。[GPT-3 §3及表3.9](https://arxiv.org/abs/2005.14165v4)

想知道“多给例子后答对得更多”和“会利用例子推断规则”相差多远，可以试试[模 7 实验的前两题](../labs/gpt-early#mod7)。网页让你只换演示顺序，或只打乱输入与答案的配对，比较同一组参数在同一道题上有没有改选。

如果调换答案后，演示恰好构成了另一道有解的题，该按哪一个答案评分？先[对照两张答案纸](../labs/gpt-early#shifted-labels)，再试[两边都没参加训练的规则](../labs/gpt-early#mod7-paired)。在本书的小模型上，改变配对后换了选择的 78 次中，只有 6 次把原来和改后的两道题都答对。

还可以做一个反向检查。先读[ELIZA 怎样轮换答法](/zh-cn/papers/eliza#which-memory)，再看[三句留言实验](/zh-cn/labs/script-state#change-number)。即使没有在输入里放新例子，只改程序记下的回复序号，下一次输出也会变化。研究 GPT 怎样利用上下文时，除了固定权重，也要核对应用究竟送进了哪些示例，是否在模型外改写了回复。

## 参数、存储和训练量不能混成一个数

固定发布的GPT-2最小档有124,439,808个参数。对于词表$V$、位置数$T$、宽度$d$、层数$L$，该实现采用输入/输出绑权，参数可以分组相加：

$$
\begin{aligned}
P_{\rm tables}&=(V+T)d,\\
P_{\rm block}&=12d^2+13d,\\
P&=P_{\rm tables}+LP_{\rm block}+2d.
\end{aligned}
$$

最后$2d$来自末LayerNorm。共享的词表输出矩阵只计一次。GPT2018的固定预训练形状没有这个末LayerNorm，词表为40478、位置512，合计116,534,784；任务新增符号和分类头另计。

| 固定GPT-2发布名 | 参数精确计数 | 假定每参数2字节，仅权重GiB |
|---|---:|---:|
| 124M | 124,439,808 | 0.232 |
| 355M | 354,823,168 | 0.661 |
| 774M | 774,030,080 | 1.442 |
| 1558M | 1,557,611,200 | 2.901 |

GiB按$2^{30}$字节计算。上述假定存储精度的账，不是原始TensorFlow程序的实测峰值。推理还有KV缓存、临时激活；训练还需要梯度、优化器状态和保存的中间量。

GPT-3附录用近似$6ND$核训练浮点运算数：$N$是参数量，$D$是训练token量，系数6来自前向及反向矩阵计算的近似。175B档在附录较细的174.6B参数口径下约$3.14\times10^{23}$ FLOPs。它没有提供将这数值精确换成你的GPU时长或费用所需的全部条件。

CPU足以完成本书的参数账、分词和评分实验。若进一步实际训练小模型，升级GPU的理由是加速大量矩阵运算，并容纳训练状态；不能因为124M仅权重不到0.3GiB，就断言预训练非常便宜。扩大设备也不能补回未公开的数据配方。

## 看懂公开程度，再选复现范围

2018公开了预训练检查点、形状和一个ROCStories微调实现；它不等于所有论文任务的完整训练发布。GPT-2公开了各档权重、推理和分词代码，但WebText及完整预训练流程没有在该仓库中齐备。GPT-3这篇报告提供方法与结果，没有一套可直接下载并从头复现175B训练的完整权重、语料和训练代码。

本书[CPU实验](../labs/gpt-early)先复算可核对的量：参数来自哪些矩阵、相同候选为何会被两种评分规则选成不同答案、示例占去多少token。三篇带读再分别解释[监督迁移](../papers/gpt-2018)、[统一语言模型做任务](../papers/gpt-2)、[规模与上下文学习的证据](../papers/gpt-3)。

把图像或声音加入任务时，还要追踪信息经过了哪些转换。可以从[GPT‑4 到 GPT‑4o 的语音交接例子](./gpt4-to-omni)继续。

## 六个检查理解的问题

### 1. 给提示增加三个示例，是否等于微调了三步？
<details><summary>展开解答</summary>

不是。三个示例是输入内容；只执行前向运算时，参数没有由梯度更新。微调中的“一步”通常指一次优化器更新，可能处理很多样本。两种计数不能换算。
</details>

### 2. 2018的二分类头和语言模型输出头，输出维度分别是多少？
<details><summary>展开解答</summary>

一般二分类头输出2个类别分数；语言模型头输出$V$个词表分数。多选题也可对每个候选用共享标量头打分，再在候选之间归一化，此时不要把标量头误认成词表头。
</details>

### 3. GPT-2为什么不是只拥有256个token？
<details><summary>展开解答</summary>

256是UTF-8字节的可能取值数。BPE又学习了常见字节序列的合并token，固定发布词表最终50257项。一个汉字的字节可以拆到几个token，也可能与周围字节合并。
</details>

### 4. 参数量翻倍、训练token不变，6ND估算怎样变？
<details><summary>展开解答</summary>

该近似下翻倍。若两者都翻倍则约四倍。实际吞吐还受注意力、硬件、通信、batch等影响，不能据此保证墙钟时间严格翻倍。
</details>

### 5. 124,439,808个参数按2字节，能否说完整训练只要约0.232GiB？
<details><summary>展开解答</summary>

不能。$124439808\times2/2^{30}\approx0.232$只算权重。完整训练还包含梯度、优化器状态、激活和临时空间；需要给出具体训练设置再核算。
</details>

### 6. GPT-3某项few-shot高于zero-shot，是否证明示例永久写入了模型？
<details><summary>展开解答</summary>

不能。这些实验不更新权重，最多说明在该提示、分割和指标下，输入中的示例帮助完成了任务。还要检查格式是否相同、是否多次抽示例、有没有污染，不能只凭一个分数解释内部机制。
</details>
