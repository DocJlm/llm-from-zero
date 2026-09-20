---
id: paper-code-llama
title: Code Llama带读：怎样教模型补上程序中间的一段
description: 从代码继续训练、PSM/SPM中间补全到长上下文微调和执行反馈，逐项读懂训练目标、分词边界与评测条件。
kind: paper
originalTitle: "Code Llama: Open Foundation Models for Code"
originalUrl: https://arxiv.org/pdf/2308.12950v3
part: Llama模型报告
order: 126
sourceChecked: 2026-09-20
prerequisites:
  - id: course-next-token-objective
    title: 预测下一个token
    link: /zh-cn/course/05-text-language/next-token-objective
  - id: paper-llama-2
    title: Llama 2的后训练
    link: /zh-cn/papers/llama-2
related:
  - model-llama-history
  - paper-llama-3
  - lab-llama-supervision
  - course-rotary-long-context
sources:
  - title: Code Llama — Open Foundation Models for Code
    url: https://arxiv.org/pdf/2308.12950v3
    version: v3，2024-01-31，含后续70B；§2—3与附录B/E/G
  - title: 固定Code Llama推理与补全格式
    url: https://github.com/meta-llama/codellama/blob/e81b597e44dbecc2a0dedb9949fdf84adfc22395/llama/generation.py
    version: infilling_prompt_tokens、text_infilling及70B对话格式
  - title: 固定Code Llama分词包装
    url: https://github.com/meta-llama/codellama/blob/e81b597e44dbecc2a0dedb9949fdf84adfc22395/llama/tokenizer.py
    version: 特殊标记与encode_infilling，不包含真实分词器二进制
---

# Code Llama带读：怎样教模型补上程序中间的一段

学习助手的编辑器里已经有这段程序：

```text
def add(a, b):
    return [光标在这里]

print(add(2, 3))
```

我们希望补进去的是`a + b`。模型既需要知道前面在定义加法函数，也应该利用后面怎样调用它。如果只会接着末尾的`print`往下写，它就没有完成光标处的工作。

Code Llama研究了怎样把已有通用模型变成代码模型：继续读大量代码，调整一部分训练样本的排列方式，增加长序列训练，再用指令和执行反馈改进回答。模型没有因为见过`.py`文件就自动具备所有这些能力，每一步都有自己的数据、目标和代价。

本文读的是2024年1月的v3报告，包含后加入的70B。初版7B/13B/34B与后续70B的训练分支不同，不能把旧流程图套给所有型号。[固定报告](https://arxiv.org/pdf/2308.12950v3)

## 1. 继续训练解决什么，代价从哪一步开始算

Code Llama从Llama 2已有权重出发。通用底座已经学过语言、知识和一部分代码；再用代码占多数的数据训练，让有限的参数更多地适应编程任务。

报告表1给出早期500B代码训练阶段的抽样比例：代码85%，代码相关自然语言8%，普通自然语言7%。代码相关自然语言包括解释、问答和讨论，普通自然语言则帮助保留通用理解能力。它们是训练抽样条件，不是把磁盘文件体积按这三个百分比切开。

若按这些比例分配500B token的名义预算，三部分对应425B、40B、35B token。这是条件预算换算，不是作者逐来源的唯一token统计。B表示十亿，500B就是5000亿token。训练可因重复采样而多次看到相同材料；不能把425B理解成425B份互不重复的数据。[§2.1—2.2、表1，p3、5](https://arxiv.org/pdf/2308.12950v3#page=3)

已有底座为什么有用？设自己从零学编程需要先学语言结构和一般模式；继续训练则接着已经学到的表示走。但“新增训练更省”与“总成本很低”是两回事：

$$
C_{\rm lineage}=C_{\rm Llama2}+C_{\rm code}+C_{\rm branch}.
$$

第一项是底座成本，第二项是代码继续训练，第三项是Python专门化、长上下文或指令等后续分支。使用公开底座时，你未必亲自支付第一项，却不能在分析这份模型如何形成时把它删掉。

## 2. Base、Python、Instruct不是三个随意改名的文件

先把报告中几条路径分开：

| 分支 | 7B/13B/34B的主要安排 | 后续70B的重要差异 |
|---|---|---|
| Code Llama基础分支 | 额外500B代码训练；7B/13B加入中间补全，34B没有 | 初始代码阶段正文明确为1T；支持中间补全 |
| Python | 再用偏Python的数据训练100B；早期三款不做中间补全训练 | 从Python分支再得到70B Instruct；图8标注该分支支持补全 |
| Instruct | 在Code Llama路径上做指令训练，早期约5B token | 从Python 70B出发，图8另给260M指令阶段 |
| 长上下文微调LCFT | 早期各发布路径包含此阶段，具体步数有例外 | 只有基础Code Llama 70B做了LCFT，Python/Instruct 70B没有 |

这张表的作用是防止错误继承条件。例如“Code Llama都能FIM”“Python/Instruct 70B也做了同样16K微调”都不成立。

报告v3还留有一处预算口径没有对齐：p3多处说明70B初始代码训练为1T，附录图8箭头上却写500B。分析初始预算时应注明采用正文1T；图8可以用于看分支关系，但不能替作者编出另500B藏在哪一步。这个不一致不影响学习各阶段的目标，却影响精确累计成本。[§2.1与附录B，p3、28](https://arxiv.org/pdf/2308.12950v3#page=28)

对于实际选择，先问任务：从函数说明生成代码、补光标中间、自然语言对话解释，是三个不同输入协议。即使模型规模一样，训练过的任务和模板也可能不同。

## 3. 中间补全怎样继续使用下一个token预测

把程序分成三段：前缀$P$、缺失的中间$M$、后缀$S$。原来的顺序是$PMS$，现在模型已知$P,S$，要生成$M$。

并不需要让模型违反因果掩码，偷看右侧尚未输入的token。可以先把已知后缀移到缺口前面，让它成为已读上下文。PSM就是prefix-suffix-middle：

```text
训练排列： BOS PRE 前缀P SUF 后缀S MID 中间M EOT
补全输入： BOS PRE 前缀P SUF 后缀S MID
生成部分： 中间M EOT
```

PRE/SUF/MID/EOT在这里是特殊标记的可读记号，告诉模型接下来是哪一段。EOT表示补全片段结束；不是要求把后缀再生成一遍。

SPM把后缀放在前面。固定推理源码给出的兼容格式可以写成：

```text
训练排列： BOS PRE SUF 后缀S MID 前缀P中间M EOT
补全输入： BOS PRE SUF 后缀S MID 前缀P
生成部分： 中间M EOT
```

这里`PRE`后面紧接`SUF`是格式的一部分，并非漏写前缀；前缀挪到了`MID`后面。在训练排列里，前缀和中间先拼接，再一起分词，下一节会看到这一细节为什么重要。

设重排、分词后的整串为$z_0,\ldots,z_T$，仍可使用因果自回归分解：

$$
p_\theta(z)=\prod_{t=0}^{T}p_\theta(z_t\mid z_{<t}).
$$

生成中间的第一个目标时，后缀已经位于上下文里，所以条件概率能够利用它。变化主要发生在数据的排列与标记，不是突然允许Attention越过因果边界。训练的完整归约、padding、跨样本处理应由具体实现说明；仅凭这段格式不能断言作者只对中间片段计loss。

报告在字符层随机取两个切点；对没有跨多个模型上下文截断的文档，以0.9概率做这种变换，PSM/SPM各半。这不是要求每个batch恰好90%样本变换；前提也不能省略成“所有文档都随机挖洞”。[§2.3，p4](https://arxiv.org/pdf/2308.12950v3#page=4)

## 4. 光标切开一个词，为什么可能改变问题

还记得我们以字符为单位移动光标，但模型以token为单位读输入吗？把字符串切成两段之后分别分词，通常不等于先把字符串分词再切token。

考虑`return`，在`ret`后插入光标。用一个原创的最小“最长匹配词表”看边界，它只是说明用的小分词器，不是Code Llama的真实BPE：

```python
pieces = ("return", "ret", "urn")

def tokenize(text):
    result = []
    while text:
        piece = next((p for p in pieces if text.startswith(p)), text[0])
        result.append(piece)
        text = text[len(piece):]
    return result

prefix, middle = "ret", "urn"
print(tokenize(prefix) + tokenize(middle))
print(tokenize(prefix + middle))
```

输出：

```text
['ret', 'urn']
['return']
```

如果训练总是先把前缀和中间拼起来，模型看到的是完整的`return`。补全时却只拿到`ret`作为最后一个token，再要求接`urn`，便出现训练时没有以同样方式处理的边界。它可能知道要写return，却没有把字符接缝补对。

PSM分别处理前缀和中间，训练时也能遇到这种切开的子词；SPM训练时将二者拼起来再分词，避免了该接缝。因此两种格式在随机字符缺口上的表现可以不同，不能只说它们把标签换了个顺序。

报告附录E给出了SPM随机跨度补全退化的例子，建议此类缺口用PSM，或给SPM配合token healing。后者通常需要回退可能被切开的末尾token，重新生成覆盖这段字符的续文；只在提示中再加一句“请接好单词”，并不完成分词边界修复。具体回退和保留字符约束还要由实现定义。[附录E，p30](https://arxiv.org/pdf/2308.12950v3#page=30)

空格也是内容。论文特意抑制SentencePiece对后缀和中间默认添加的前导空格；固定`tokenizer.py`为此有自己的处理方式，依赖其真实词表。不要把某个特殊字符前缀加上再删几项的技巧，抄成所有分词器都适用的公式。我们的玩具分词器没有模拟真实SentencePiece空格规则。[固定分词包装](https://github.com/meta-llama/codellama/blob/e81b597e44dbecc2a0dedb9949fdf84adfc22395/llama/tokenizer.py)

## 5. 长上下文微调同时改了数据长度与位置频率

代码中的定义可能在文件开头，调用却在后面。输入再长一些，模型就有机会使用远处信息，但“接口接受更长数组”不意味着已经学会利用它。

Code Llama的LCFT把训练长度从4096增加到16384，同时调整RoPE的基础参数。对一个偶数维的头，令其旋转维度为$d$，第$i$对分量的角频率为：

$$
\omega_i=\theta^{-2i/d},\qquad i=0,\ldots,d/2-1.
$$

位置$p$上的这一对坐标乘二维旋转矩阵：

$$
\begin{bmatrix}
\cos(p\omega_i)&-\sin(p\omega_i)\\
\sin(p\omega_i)&\cos(p\omega_i)
\end{bmatrix}.
$$

这里只改Q/K中的旋转，不把V也一起旋转。论文把$\theta$从$10^4$改为$10^6$；$d$要与实际旋转的头维度对应，不能误用整个隐藏层宽度。

取原创$d=8$，四对频率分别为：

| $i$ | $\theta=10^4$ | $\theta=10^6$ | 新频率/旧频率 |
|---:|---:|---:|---:|
| 0 | 1 | 1 | 1 |
| 1 | 0.1 | 约0.031623 | 约0.316228 |
| 2 | 0.01 | 0.001 | 0.1 |
| 3 | 0.001 | 约0.000031623 | 约0.031623 |

不同分量变化不同，第一对甚至完全不变。因此“把所有频率除以100”是错误解释。它也不同于把所有位置统一除以4的线性插值。[§2.4，p4](https://arxiv.org/pdf/2308.12950v3#page=4)

只改推理参数够不够？附录表18比较了几种方案。在其早期7B设置中，代码训练结束后仅把$\theta$改成$10^6$，并没有恢复8K以上的检索；长序列训练与频率调整共同使用才获得对应改进。这里有具体消融，不能把结论简化成“一行配置解锁100K”。[表18，p33](https://arxiv.org/pdf/2308.12950v3#page=33)

训练配方也不是一张固定表可以覆盖所有分支：报告给LCFT学习率$2\times10^{-5}$，7B/13B的batch为2M token，34B为1M，默认10,000步；为处理稳定性问题，基础7B改为3000步，34B改为11,000步。按报告的名义token batch计算，2M乘3000为6B，1M乘11,000为11B；这解释了为何图2概括的20B不能套用所有例外。[§2.6，p6](https://arxiv.org/pdf/2308.12950v3#page=6)

资源增长也要按量来算。单条序列的密集Attention分数矩阵有$T^2$项，长度变4倍，矩阵项数变16倍。若固定的是全局token batch，同批序列条数相应变为四分之一，整批这一项的算术量则近似变4倍。内核是否保存整矩阵、是否重计算还会改变显存，不能把16直接当进程显存倍数。修改RoPE不会自动消除二次Attention的计算量。

## 6. “100K稳定”究竟测了哪一种能力

论文图4左边是在大源文件上计算困惑度，右边是约16K长度下找回某个函数返回值的准确率。两者问的问题不同。

困惑度是平均负对数概率的指数：

$$
\begin{gathered}
\bar L=-\frac1N\sum_{t=1}^{N}\log p_\theta(x_t\mid x_{<t}),\\
\operatorname{PPL}=\exp(\bar L).
\end{gathered}
$$

它告诉我们整段代码的下一个token预测有多困难。代码里大量局部规律容易预测，平均值可以很好；少数远处关键定义仍可能没被找对。

图4的困惑度在到100K的长度范围表现稳定，不等于每个位置的关键信息都能可靠检索。附录表17中，基础7B在16K、关键信息位于开头时是54.7%；34B在24K、相对位置0.2处为0.0%。这些特定格子已经足够说明：不能把最长可接受长度、平均预测质量和关键事实检索写成同一个指标。[图4与表17，p12、33](https://arxiv.org/pdf/2308.12950v3#page=12)

LCC-balanced单行补全还涉及另一层条件：作者重新平衡了文件长度；非LCFT模型只取待补行之前的4000 token，而LCFT模型可使用长输入；脚注明确LCC数据点包含在代码训练数据中。因此它可以展示这个使用方案的差异，却不是“所有其他条件不变、完全未见数据”上的纯权重消融。[§3.3，p11—12](https://arxiv.org/pdf/2308.12950v3#page=11)

给自己的中文编程助手做长上下文评测，可以分别固定题目和答案，只移动关键函数位置、增加无关但合法的代码，并记录总token数。再加“信息根本不存在”的负例，检查模型会不会编造。不要仅把一份长文件喂进去、收到通顺回答，就宣布长上下文有效。

## 7. 让程序跑过测试，怎样变成训练数据

指令训练除了Llama 2已有示范和筛选数据，还需要代码题。请专业程序员逐题标注很贵，论文于是用了执行反馈：

1. 用Llama 2 70B生成62,000道面试风格编程题，精确去重后约52,000道。
2. 用Code Llama 7B为每道题生成测试，再生成10份Python候选解答。
3. 按候选顺序执行测试，取第一个通过的解答，最终得到约14,000个“题目—测试—解答”三元组。

这是生成数据再筛选的过程。并不是从每道题中挑出“最优”程序，也不保证52,000道题都留下样本。作者还在Instruct数据里保留6%代码数据和2%普通自然语言数据，以减轻能力退化。[§2.5，p5](https://arxiv.org/pdf/2308.12950v3#page=5)

执行反馈比只看文字更具体，但测试也可能不全。看一个无需模型、只运行预先写好纯函数的例子：目标是“去重，保留首次出现的顺序”。

```python
def sorted_unique(values):
    return sorted(set(values))

def first_seen(values):
    return list(dict.fromkeys(values))

candidates = [sorted_unique, first_seen]
selection_tests = [([1, 2, 1], [1, 2]), ([2, 2], [2])]
chosen = next(fn for fn in candidates
              if all(fn(x) == expected for x, expected in selection_tests))

held_out_input = [2, 1, 2]
held_out_expected = [2, 1]
print(chosen.__name__)
print(chosen(held_out_input), held_out_expected)
print(chosen(held_out_input) == held_out_expected)
```

结果为：

```text
sorted_unique
[1, 2] [2, 1]
False
```

第一份程序确实通过了筛选测试，却违反保序要求。错误不在测试运行器，而在测试没有覆盖关键条件。更强的设计应把一部分检查独立保留，并覆盖空输入、重复、原序与数值序不同等边界；不同类型的题还需要不同合同。

这里的固定函数只是机制验证，没有让模型生成任意程序再自动执行。若构建真实执行数据流水线，还需要约束运行环境、时间和可访问资源；这些工程条件属于数据筛选系统，不会由“模型会写代码”自动解决。

## 8. 读pass@k时，同时看候选数量和采样条件

一题生成$k$个候选，只要至少一个通过测试，这题的pass@$k$事件就发生。它并没有告诉你：如果只能交一个答案，该怎样从$k$份中识别正确的那份。

若已经生成$n$个候选，其中$c$个通过，从这组候选均匀无放回抽$k$个，“全部失败”的比例为：

$$
\frac{\binom{n-c}{k}}{\binom{n}{k}}.
$$

于是至少一个成功的估计为：

$$
\widehat{\operatorname{pass@}k}
=1-\frac{\binom{n-c}{k}}{\binom{n}{k}}.
$$

条件是$1\le k\le n$；若$n-c<k$，全部失败不可能，结果为1。这个公式先对每道题使用，再按任务集规则聚合。它不是任意重试$k$次都会成功的保证。

例如$n=5,c=2,k=2$，失败组合有$\binom32=3$种，全部组合有$\binom52=10$种，结果为0.7。单次从同一组均匀选一个成功率为$2/5=0.4$。生成更多候选花费更多推理量；如何筛选又是另一项工作。

报告表2中作者自家模型的pass@1采用贪心生成，pass@10/100采用temperature 0.8、top-p 0.95；HumanEval是零样本提示，MBPP是3-shot。其他团队的结果来自外部资料，不意味着作者用统一协议重跑了整张表。附录C对表10中7B/13B/34B的消融进一步说明，pass@10/100从200个采样候选估计；不能据此替后加70B补上未明确的候选数。表5的FIM消融则统一用temperature 0.1，且在LCFT之前比较。**不能把不同表中的pass@1和pass@100当作同一采样分布下只改变次数。**[表2、表5、附录C，p6、11、28](https://arxiv.org/pdf/2308.12950v3#page=6)

同样，指令版也没有每个指标都胜过基础版：表2的34B HumanEval贪心pass@1，基础为48.8%，Instruct为41.5%；MBPP却从55.0%变成57.0%。这提示我们检查任务、格式和分支取舍，而不是把Instruct理解成每个数字都更高的版本。

## 9. 把论文落实到一个可以排错的编辑器实验

先用自己写的短函数建立三组任务：末尾续写、完整token边界的中间补全、字符切断处的中间补全。每个任务保存原字符串、字符切点、实际token ID、PSM/SPM输入、停止标记和参考输出。没有真实tokenizer时，可以先运行本文小例子，但不能把玩具拆分结果称作Code Llama的真实token序列。

常见错误可以沿输入一步步查：

| 现象 | 先检查什么 |
|---|---|
| 模型把后缀又写一遍 | PRE/SUF/MID顺序、缺口输出范围、EOT停止规则 |
| 单词大意对、字符拼接错 | 光标是否切开token、PSM/SPM的训练边界差异 |
| 行首缩进或空格异常 | 输入是否被strip、分词是否额外加前导空格 |
| 16K能输入但找不到开头定义 | 实际LCFT分支、位置设置、关键内容位置和对应检索测试 |
| 测试通过但用户说不对 | 测试是否覆盖题目合同，是否存在独立保留测试 |

固定`generation.py`的`infilling_prompt_tokens`展示了PSM/SPM输入，`text_infilling`使用补全结束标记；普通文本续写的停止协议不同。70B对话还使用`Source`/`Destination`及step标记，不能复用早期7B/13B/34B的INST模板后只换权重路径。该文件提供推理协议，不提供完整FIM训练管线。[固定生成源码](https://github.com/meta-llama/codellama/blob/e81b597e44dbecc2a0dedb9949fdf84adfc22395/llama/generation.py)

与[Llama 2带读](/zh-cn/papers/llama-2)对照，会看到同一件事的不同版本：先定义希望模型做的事，再让数据、标记、监督目标和评测与它一致。后面的[Llama 3带读](/zh-cn/papers/llama-3)会进一步讨论代码数据生产、执行反馈和能力专用模型。

## 练习

**1. 已知前缀`return `、后缀换行、缺失片段`a + b`。写出PSM和SPM的输入顺序。后缀出现在输入里是否破坏因果性？**

<details><summary>展开解答</summary>

PSM输入为`BOS PRE return空格 SUF 换行 MID`，随后生成`a + b EOT`。SPM输入为`BOS PRE SUF 换行 MID return空格`，随后生成同一缺口。因果性按重排后的序列定义，生成缺口时后缀已属于过去输入，没有读取尚未输入的未来位置。不能按原文件的左右位置误判Attention可见关系。
</details>

**2. 玩具词表里有return、ret、urn。为什么“先拼再分词”和“分开分词再拼”不等价？SPM遇到任意字符光标时有何影响？**

<details><summary>展开解答</summary>

前者把return作为一个token，后者得到ret与urn两个token。SPM训练时前缀和中间先拼接，避免训练时在接缝切开子词；推理若以前缀的残缺子词结束，就可能遇到分布差异。可选择适合任意字符缺口的PSM，或明确实现token healing；不能用真实模型名给玩具token划分背书。
</details>

**3. $d=8$时，RoPE基础参数从$10^4$变成$10^6$，第0对和第2对频率各怎么变？推理时改这一项能替代LCFT吗？**

<details><summary>展开解答</summary>

第0对指数为0，两者都是1；第2对指数为−1/2，从0.01变成0.001，为原来的十分之一。不是所有频率同倍变化。附录表18的特定7B消融中，只在推理阶段改参数未恢复长距离检索；需要结合长序列训练和实际评测，不能把改配置与训练等同。
</details>

**4. 能否把Code Llama 70B Instruct说成“500B代码训练后，统一做20B长上下文微调和5B指令训练”？**

<details><summary>展开解答</summary>

不能。正文说70B初始代码阶段1T；70B Instruct从Python 70B而来，只有基础70B做LCFT，图8的指令阶段为260M。图8前端500B与正文1T没有解释清楚，应保留口径差异，不编造累计路径。早期7/13/34B的图2不能直接套给后续70B。
</details>

**5. 本文筛选器为什么挑出sorted_unique？如何用一个独立例子揭示问题，又为何不能因此宣称另一候选对所有输入都正确？**

<details><summary>展开解答</summary>

它按顺序选择第一份通过筛选测试的程序；已有测试的首次出现顺序碰巧都与排序一致。独立输入`[2,1,2]`应得`[2,1]`，排序去重却得`[1,2]`。第二候选通过这次检查，只增加了一条证据；需要明确输入类型、可哈希性等合同，再系统覆盖其他边界。测试通过与完备证明不同。
</details>

**6. 5个候选中2个通过，抽2个至少一个通过的比例是多少？为什么不能拿它预测论文贪心pass@1？**

<details><summary>展开解答</summary>

比例为$1-\binom32/\binom52=0.7$。同一候选池随机抽一个为0.4，但论文表2的pass@1使用贪心生成，候选池的pass@10/100来自temperature 0.8、top-p 0.95采样；生成分布已经变了。再加任务集/提示条件差异，不能用单个数字跨协议换算。
</details>
