---
id: model-mistral-early
title: Mistral早期路线：少留一些便签，还是多备几组专家
description: 用抽屉标签理解Mistral7B与Mixtral的两条效率路线，区分GQA、滑窗、稀疏FFN、参数账与历史评价。
kind: model
part: Mistral与稀疏专家
family: "Mistral / Mixtral"
versions: ["Mistral 7B v0.1", "Mixtral 8x7B"]
order: 270
sourceChecked: 2026-12-27
code: labs/160-label-window
prerequisites:
  - id: course-causal-attention
    title: 亲手算一次因果 Attention：Q、K、V 与不能偷看的位置
    link: /zh-cn/course/06-transformer/causal-attention
related: [paper-mistral-7b, paper-mixtral, lab-label-window, course-mixture-of-experts, course-inference-kv-cache]
sources:
  - title: Mistral 7B
    url: https://arxiv.org/abs/2310.06825v1
    version: v1，9页；早期v0.1路线
  - title: Mixtral of Experts
    url: https://arxiv.org/abs/2401.04088v1
    version: v1，13页含附录；8x7B路线
  - title: 早期Mixtral参考实现
    url: https://github.com/mistralai/mistral-inference/tree/eb3d6c271eedd52a30e9d2125c959b97a36d9f72
    version: 2023-12-12初始支持提交；推理实现
  - title: 早期路由函数的原始实现
    url: https://github.com/mistralai/mistral-inference/blob/eb3d6c271eedd52a30e9d2125c959b97a36d9f72/mistral/moe.py
    version: eb3d6c27，12 月 27 日用两行教学输入核对 forward。论文范围沿用 10 月记录。
---

# Mistral早期路线：少留一些便签，还是多备几组专家

## 1. 同一本登记簿，有两种省事办法

八只抽屉反复换颜色标签。登记簿写着“A改成黄”“B改成青”，过了一百行又写“A改成紫”。最后有人问A现在是什么颜色，你需要找到最后一次相关记录，并处理这条信息。

如果登记簿很长，读取和保存所有旧记录会越来越贵。一种办法是每层只直接看最近一段，同时让中间表示传递更早的信息。另一种办法是准备多组处理模块，每次只调用其中少数。前一种改变信息怎样流动，后一种改变当前位置经过哪些计算。

Mistral7B与Mixtral让我们把这两种选择分开研究。这里讨论2023年发布的7B早期版本，以及2023年底发布、2024年初形成报告的Mixtral8x7B。后续同名版本、其他规模和新家族成员，需要各自的配置与报告，不能从这两篇历史资料直接推出来。

## 2. 先把两张结构表放在一起

| 结构量 | Mistral7B早期报告 | Mixtral8x7B报告 |
| --- | --- | --- |
| 层数 / 隐藏宽度 | 32 / 4096 | 32 / 4096 |
| query头 / KV头 | 32 / 8 | 32 / 8 |
| 单头宽度 | 128 | 128 |
| FFN中间宽度 | 14336 | 每个专家14336 |
| FFN选择 | 每层一个稠密FFN | 每层8个专家，每token选2个 |
| 注意力范围 | 滑动窗口4096 | 完整32K上下文注意力 |
| 报告表中的上下文长度 | 8192 | 32768 |

共享很多结构不意味着所有机制都继承。尤其不能把7B的滑窗画在Mixtral8x7B上：后者报告明确使用完整32K注意力。[7B带读](/zh-cn/papers/mistral-7b)解释窗口，[Mixtral带读](/zh-cn/papers/mixtral)解释专家。

## 3. GQA省下的是哪些东西

Attention为当前位置生成query，再与历史key匹配，用权重混合value。普通多头注意力可以让每个query头都有自己的K/V头；分组查询注意力GQA让若干query头共用一组K/V。

这里32个query头对应8组KV，平均每4个query头共享一组。它们的query仍然不同，因此匹配权重也可以不同。不能把GQA理解为“四个头只算一个答案”。

生成时，每个新位置要保留K/V供后续读取。减少KV头，直接减少常驻KV张量的元素数。实现里为了矩阵运算而临时展开K/V，不等于常驻cache也必须按32头保存。[KV课程](/zh-cn/course/13-inference-deployment/kv-cache)可以帮助你区分保存量、重算量和实际内存峰值。

## 4. 窗口是直接读取范围，不是整个模型的记忆开关

设一层一次只看包括自己在内的4个位置。在位置15，它直接读12、13、14、15。上一层的位置12又能读9、10、11、12，于是两层结构允许位置9的信息间接影响15。

这解释了为什么“每层只看最近4格”不等于“整个模型只依赖最近4格”。但间接可达也不保证标签颜色被完整保留下来：中间表示有有限宽度，模型还必须学会传递有用信息。

你可以在[窗口与槽位交互](/zh-cn/papers/mistral-7b#mistral-window)把依据从9移到8，再增加一层，观察结构边界怎样变化。可达范围和任务正确率要分别验证。

## 5. 专家改变FFN，不把整台模型复制八遍

Mixtral在每层的FFN位置准备八组参数。路由器根据当前token的表示给八组打分，选出两组，分别计算后加权合并。Attention、归一化和其他共享部分仍在同一条主干中。

所以“8x7B”不能直接算成八个完整7B模型，也不能因为选两个就说每次只需要两个完整模型的内存。推理服务通常仍需让所有可能被选中的专家参数可用；不同token和不同层可以选到不同专家。

“专家”在这里是模块名称，不是预先指定的职业。不能先给编号0命名“数学老师”，再把路由到0当成数学理解证据。Mixtral报告的分析没有发现明显按大主题划分的路由模式，还观察了局部结构和相邻位置的关系。

### 落选的六组还能改变答案吗？ {#selected-denominator}

读[早期路由函数](https://github.com/mistralai/mistral-inference/blob/eb3d6c271eedd52a30e9d2125c959b97a36d9f72/mistral/moe.py#L24-L34)时，盯住两步的顺序。先用 `topk` 选出两组，再对入选分数做 `softmax`。我们给这个函数接上八个很小的算例模块，只看一个输出数。

假设前两组的输出分别为 8 和 4。把路由分数取指数后，第一组得到 3，第二组得到 1，其余六组各得 0.5。前两组入选，它们在分母里合起来是 4，因此结果是

$$
8\times\frac{3}{4}+4\times\frac{1}{4}=7.
$$

把六个落选者的数从 0.5 都降到 0.25。入选者没变，分母仍是 4。再把第一组和第二组的分数互换，输出变成 5。这两行都用原路由函数在 CPU 上算过，结果按整数显示。

<details class="check-question"><summary>如果第一行从 4 变成了约 5.09，错在哪里？</summary>

有人先让八组一起分权重，删去六组后就直接相加。这样分子仍是 28，分母却先是 7，后来是 5.5。于是先得到 4，再得到约 5.09。六个落选者的分数仍在影响答案。若先对八组归一化，选中两组以后还要除以它们的权重之和，才能恢复相同的比例。

去[论文里的八选二实验](../papers/mixtral#route-two)只调一个没入选的滑块，保持它低于第二名。对照正常输出和漏掉重新归一化的输出。那里的专家给出两个数，道理和这里一样。

</details>

## 6. 两种参数账，不能替代一次测速

固定早期源码结构得到约46.7B驻留参数，按共享参数全计、每层只计两个专家的约定得到约12.9B激活参数。前者说明要保存多少参数，后者说明一次token路径使用哪些模块。

“激活参数”这个统计约定会把共享embedding整表计入；它不表示每个元素都被同样访问。稀疏专家还带来派发、合并、设备间传输和负载不均。两个系统即使有相近的激活参数数目，延迟也不必相近。

例如46,702,792,704个参数若每个占2字节，仅参数存储就是93,405,585,408字节。这里还没加KV、激活、临时缓冲和分配开销，也没有考虑量化、卸载或分片。它是算术条件，不是机器采购结论。

## 7. 历史成绩要带着条件读

7B报告表2相对Llama2-13B的12项指标中，11项较高；Natural Questions为28.8对29.0，是一个具体例外。Mixtral报告表2相对Llama2-70B则有9项较高，HellaSwag、WinoGrande和TriviaQA三项较低。两个比较都不能改写成“所有任务全面胜过”。

更容易漏掉的是，两份报告中同名“Mistral7B”的12个分数都不同。原文没有充分解释全部差异，不能挑两张表最有利的格子拼出一条升级曲线。提示、shot、解码聚合和测评实现都是成绩的一部分。

Base模型与Instruct模型也承担不同任务。指令微调后的对话评价不等于基座的知识测评；历史Arena截图或当时API别名不构成今天的排行榜。

## 8. 从给定规则走向真正训练

[抽屉标签实验](/zh-cn/labs/label-window)已经提供完整数据和标准库规则运行。你可以先确认远处依据是否可见，再按同一份数据设计全局注意力、滑窗、混合层和Top2专家对照。

下载[抽屉标签CPU包](/labs/label-window/label-window-v1.zip)，解压后运行：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

第一条生成新结果目录，第二条独立核对答案、规则预测、配对、统计分母和身份。完整训练与CPU至多GPU方案在包内DESIGN.md；神经训练入口仍是待实现设计，不能把规则查表的正确率写成模型学会了检索。

## 9. 带着具体问题回看两篇报告

<details class="check-question"><summary>1. 32个query头共享8组KV，是否只剩8种注意力权重？</summary><p>不是。query仍可不同；共享的是K/V表示，不是强制共享最终匹配权重。</p></details>
<details class="check-question"><summary>2. 两层窗口4，位置15最早可能依赖哪个位置？</summary><p>位置9。每层最多向前传3格，两层合计6格，包括自己共7个位置；这只是结构可达。</p></details>
<details class="check-question"><summary>3. Mixtral8x7B是否继续使用4096滑窗？</summary><p>这篇早期Mixtral报告使用完整32K注意力，不能把7B的滑窗直接继承过去。</p></details>
<details class="check-question"><summary>4. 只选两个专家，为什么仍需考虑八个专家的存储？</summary><p>不同token和层可能选择不同专家。激活路径只涉及其中一部分，服务仍需要使其他专家参数可用；具体存储与通信取决于部署方法。</p></details>
<details class="check-question"><summary>5. 两张报告都写Mistral7B，分数可以直接相减吗？</summary><p>要先核版本和评测条件。两报告的同名行已经不同，未解释的协议差异不能被当作模型能力变化。</p></details>
<details class="check-question"><summary>6. 抽屉规则答对全部题，证明了什么？</summary><p>证明这套数据按最后一次更新可以被规则解决，并提供评价参照；没有证明任何神经网络学会了它。</p></details>


## 后续版本：相似名字不保证相同输入与窗口

以下补充核对至2026-10-28。早期7B/Mixtral的机制不能无条件套到后续checkpoint：

| 固定版本 | 需要重新核对的区别 |
| --- | --- |
| 7B Instruct v0.2 | 32K、theta一百万、无滑窗；不沿用v0.1窗口图 |
| 7B v0.3与Instruct v0.3 | 词表32768；v3 tokenizer与相应Instruct工具协议，base不等于聊天模型 |
| Mixtral8x22B v0.1 | 56层、残差6144、48Q/8KV头、每专家FFN16384、完整64K；不是8x7B只换一个名称 |

8x22B固定base词表32000，Instruct为32768，因此两个输入/输出表也不能直接互换。按全部共享参数都计入的激活约定，其规模约141B驻留、39B激活；8×22并不是总参数公式。发布博客的数学基座表还用了maj@8/maj@4，与正文Instruct数值应分开，不能拼成同一评测设置。

这些差异分别来自[7B v0.2固定卡片](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2/tree/63a8b081895390a26e140280378bc85ec8bce07a)、[7B Instruct v0.3配置](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/tree/c170c708c41dac9275d15a8fff4eca08d52bab71)和[8x22B发布](https://mistral.ai/news/mixtral-8x22b/)。历史API退役不等于公开权重消失；卡片中的安装命令也不能直接当成当前运行保证。

接着读[现代小模型路线](/zh-cn/models/mistral-small-models)，看NeMo如何改变投影与分词、Ministral2410如何混合窗口、Ministral3如何从已有教师剪出学生。对应[论文带读](/zh-cn/papers/ministral3)和[两区门店实验](/zh-cn/labs/shop-count)继续区分结构、恢复训练与实际结果。

在数学分支，7B 骨干还可以接到解题候选与评分器。用同一个权重名称解释成绩之前，要先核对每题交付哪份解答。[Mathstral 数学专题](/zh-cn/models/mathstral)

另一条路线让编辑器把光标两侧一并发给模型，并比较 Transformer 与状态空间模型怎样保存历史。[Codestral 代码补全专题](/zh-cn/models/codestral)
