---
id: paper-kimi-linear
title: 带读 Kimi Linear：怎样把逐步纠错变成一块一块地算
description: 从单步KDA推导块内三角系统，读懂遗忘区间、输出因果性、架构消融和长上下文性能条件，并对照固定参考代码。
kind: paper
part: 线性注意力与训练系统
order: 112
originalTitle: "Kimi Linear: An Expressive, Efficient Attention Architecture"
originalUrl: https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf
sourceChecked: 2026-09-20
prerequisites:
  - id: model-kimi-linear
    title: Kimi Linear：固定大小的关联记忆
    link: /zh-cn/models/kimi-linear
  - id: course-tables-vectors-matrices-tensors
    title: 向量、矩阵与张量形状
    link: /zh-cn/course/03-math-ml/tables-vectors-matrices-tensors
related:
  - lab-kimi-linear
  - course-causal-attention
  - course-language-model-evaluation
  - paper-deepseek-v3
sources:
  - title: Kimi Linear固定技术报告
    url: https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf
    version: 28物理页；以下页码均按PDF物理页
  - title: FLA KDA朴素递推与chunk参考
    url: https://github.com/fla-org/flash-linear-attention/blob/f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/ops/kda/naive.py
    version: f0de028；仅用于公式/接口对应
  - title: FLA原始KDA门控
    url: https://github.com/fla-org/flash-linear-attention/blob/f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/ops/kda/gate.py
    version: f0de028
---

# 带读 Kimi Linear：怎样把逐步纠错变成一块一块地算

一次KDA更新很简单：衰减旧状态，预测当前值，把预测误差写回。可一段提示有几万个token时，照着公式逐个启动小运算，往往用不好GPU。论文要同时解决两个问题：状态怎样更新更有用，以及同样的更新怎样组织成较大的矩阵计算。

读完[模型专题](../models/kimi-linear)后，可以把第4页的递推式当作起点。下面按它推到第5页的块输出公式，再回头看架构、消融和性能。报告共28页；正文在1—18页，参考文献在19—23页，附录在24—28页。[固定原报告](https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf)

## 第3—4页：先认清状态更新的对象

一个头的状态$S_t\in\mathbb R^{d_k\times d_v}$，键$k_t$和查询$q_t$为$d_k$维，值$v_t$为$d_v$维。定义$D_t=\operatorname{diag}(\alpha_t)$，KDA为：

$$
\begin{aligned}
\bar S_t&=D_tS_{t-1},\\
e_t&=v_t-\bar S_t^\top k_t,\\
S_t&=\bar S_t+\beta_tk_te_t^\top,\\
o_t&=S_t^\top q_t.
\end{aligned}
$$

如果只看最后一行，会以为模型只是在从矩阵读取；前面三行才解释矩阵怎样形成。$e_t$由已有记忆决定，因此对同一个键反复写入正确值时，后续修正会变小。这里的$S$是上下文状态，报告中MuonClip更新的则是模型训练参数。

把误差展开，定义转移矩阵：

$$
\begin{aligned}
A_t&=(I-\beta_tk_tk_t^\top)D_t,\\
S_t&=A_tS_{t-1}+\beta_tk_tv_t^\top.
\end{aligned}
$$

两步以后是$A_2A_1S_0$加上两项经过不同后续转移的写入。矩阵乘法有时间顺序：先来的更新在右边，后来的更新在左边。第14页把KDA联系到“对角加低秩”的状态转移，正是因为$A_t$由对角衰减与秩一修正组成。

如果想用一个小反例确认顺序，取$\alpha=[0.5,0.8]$、$k=[1,1]^\top/\sqrt2$、$\beta=0.6$。这时$D$与$I-\beta kk^\top$一般不交换。公式应始终回到“先衰减，再由衰减状态预测误差”的更新意义。

## 用两次写入，看见块内的依赖

现在只看一个包含$C$个位置的块，块开始前的状态为$S_0$。定义累计遗忘向量：

$$
\Gamma_0=\mathbf1,\qquad
\Gamma_r=\alpha_1\odot\cdots\odot\alpha_r.
$$

$\odot$表示逐元素乘法，$r=1,\ldots,C$。为便于写公式，先假设各遗忘系数为正。第$i$次写入发生后，到第$r$个位置之间经历的衰减是：

$$
\frac{\Gamma_r}{\Gamma_i}
=\prod_{s=i+1}^{r}\alpha_s.
$$

除法也逐元素进行。当$i=r$时比值为全1：刚写入的内容没有再经历自己之前的那次遗忘。这个端点决定了后面的式子是否正确。

令$E_r=\beta_r e_r$，把写入率并入误差值。第一步有：

$$
\begin{aligned}
E_1&=\beta_1\bigl(v_1-S_0^\top(\Gamma_1\odot k_1)\bigr),\\
S_1&=\operatorname{diag}(\Gamma_1)S_0+k_1E_1^\top.
\end{aligned}
$$

第二步查询衰减后的状态，既会读到原来的$S_0$，也会读到第一步留下的写入。定义两个位置的相互作用系数：

$$
c_{ri}=k_r^\top
\operatorname{diag}(\Gamma_r/\Gamma_i)k_i,
\qquad i<r.
$$

于是：

$$
\begin{aligned}
E_2={}&\beta_2\bigl(v_2-S_0^\top(\Gamma_2\odot k_2)\bigr)\\
&-\beta_2c_{21}E_1.
\end{aligned}
$$

$c_{21}$是一个标量：第一步写下的值经过遗忘后，第二个键能读到多少。减去这部分，是为了只修正还没有被记忆解释的内容。

推广到第$r$步：

$$
\begin{aligned}
E_r={}&\beta_r\bigl(v_r-S_0^\top(\Gamma_r\odot k_r)\bigr)\\
&-\beta_r\sum_{i<r}c_{ri}E_i.
\end{aligned}
$$

右边只依赖更早的$E_i$，因此这是一组下三角依赖关系。将它写成矩阵，才有机会批量计算。[报告式6—9及附录C](https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf)

## 第4—5页：从依赖关系得到UT形式

把块内向量按行堆起来，$K,Q\in\mathbb R^{C\times d_k}$，$V,E\in\mathbb R^{C\times d_v}$。虽然单个向量之前按列写，这里每一行存它的转置；状态$S_0$仍为$d_k\times d_v$。

先构造：

$$
\begin{aligned}
K^+&=\Gamma\odot K,\\
K^-&=K/\Gamma,\\
B&=\operatorname{diag}(\beta_1,\ldots,\beta_C),\\
L&=\operatorname{StrictTril}\bigl(BK^+(K^-)^\top\bigr).
\end{aligned}
$$

StrictTril只保留严格下三角，连对角线也去掉。$L_{ri}=\beta_r c_{ri}$，正好对应前一节求和中的系数。整个块满足：

$$
(I+L)E=B(V-K^+S_0).
$$

$I+L$的对角线全部为1，是单位下三角矩阵。可以用前代法或专门的三角求解算子求$E$；符号中出现逆矩阵，不意味着代码要调用一个通用稠密矩阵求逆。

报告进一步把与块初态有关和无关的项拆开。定义：

$$
\begin{aligned}
M&=(I+L)^{-1}B,\\
W&=MK^+,\qquad U=MV,\\
E&=U-WS_0.
\end{aligned}
$$

$M$为$C\times C$，$W$为$C\times d_k$，$U$和$E$为$C\times d_v$。这里的$U$只是辅助矩阵名，与SVD里常用的$U$无关；$E$是已经乘过$\beta$的误差写入，不要再额外乘一遍写入率。

附录B用WY表示解释转移矩阵的结构，正文采用UT形式组织求解。两种表示都服务于同一件事：把一串依次纠正的关系整理成适合块计算的线性代数。上面从误差出发的推导，可以直接与附录C代码的辅助value和状态相对照。

## 整块输出与块末状态

把各次写入展开，位置$r$的状态为：

$$
\begin{aligned}
S_r={}&\operatorname{diag}(\Gamma_r)S_0\\
&+\sum_{i\le r}
\operatorname{diag}(\Gamma_r/\Gamma_i)k_iE_i^\top.
\end{aligned}
$$

这次求和包含当前位置。令$Q^+=\Gamma\odot Q$，整块输出按行堆成$O$：

$$
\begin{aligned}
O={}&Q^+S_0\\
&+\operatorname{Tril}\bigl(Q^+(K^-)^\top\bigr)E.
\end{aligned}
$$

Tril保留下三角及对角线。原因可以用单位置检查：当前键刚写入的值，当前查询应该能读到；若误删对角线，这部分就消失了。构造$L$时删对角线，是为了让当前误差只依赖过去的误差；计算输出时保留对角线，是为了读取当前更新后的状态。

最后一个状态将传给下一个块：

$$
\begin{aligned}
S_C={}&\operatorname{diag}(\Gamma_C)S_0\\
&+\left[(\Gamma_C/\Gamma)\odot K\right]^\top E.
\end{aligned}
$$

这没有消除块与块之间的因果依赖。收益来自块内能使用较大的矩阵运算、减少逐token的小操作和部分中间计算。整块运算的结果仍必须与逐步递推一致。[Lab31](../labs/kimi-linear)用六个位置比较块长1、2、3、4、6和10，其中块长4会留下一个两位置的尾块。

把块切在第二次写入之前，给下一块传一份状态。再按[从半句话接着算的步骤](/zh-cn/models/qwen-hybrid-state#carry-one-number)检查，下一次读取用的是更新前还是更新后的数。这个检查可以跨模型使用，具体更新式需要分别核对。

## 第27页和参考代码：把符号落到接口上

报告附录C给出完整的PyTorch式分块伪码，核心参考另见[固定FLA `naive.py`](https://github.com/fla-org/flash-linear-attention/blob/f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/ops/kda/naive.py)。对照时先查这些细节：

| 项目 | 公式或代码约定 |
|---|---|
| 输入排列 | FLA核心用`[B,T,H,K]`等形状，单头推导省略batch和head轴 |
| 遗忘输入 | 代码中的`g`为$\log\alpha$，进入递推时取指数 |
| 查询尺度 | 参考默认乘$d_k^{-1/2}$；小实验提前乘进q |
| 状态方向 | 状态为`[B,H,K,V]`，不是把K/V两个末轴交换 |
| 块边界 | 原朴素chunk参考要求长度整除块长；本书实验另支持短尾块 |
| 状态返回 | 参考接口支持初态和可选末态，报告伪码的返回范围较简略 |

真实长序列还有数值问题。若直接计算$\exp(-1001)/\exp(-1000)$，两项可能都下溢为0，得到无意义的0/0。先相减再取指数则为$e^{-1}$。报告使用对数累计及进一步的分块组织；教学中的显式$\Gamma$比值只适合温和的小矩阵。验证这个小例子不能替代生产kernel的数值和性能验证。

读原文时还需保持同一套符号端点：第3页的区间定义与附录B末项存在含起点歧义，第14页表6的简化表达也与式1的非标量衰减顺序不完全一致。本文统一从第4页式1推导，使用$\Gamma_r/\Gamma_i$。一位置与两位置的手算能发现这类问题，比把所有公式原样搬过来更可靠。

## 第7—12页：方法有效，由什么实验支持

第7页用回文、关联检索和多个独立栈测试状态机制。模型很小，训练长度与步数有限，并在若干学习率中选择较好的结果。图里包含最佳训练准确率和收敛曲线；它们告诉我们模型能否在这些设置下学会规则，尚不足以推出任意长度的新任务泛化。

第8页表1再比较混合比例、输出门和短卷积等部件。3:1、1:1、7:1的验证PPL分别为5.65、5.66、5.70，作者选择3:1。几个接近的数字加上计算开销共同影响设计，不能从一个小表得到永远最优的固定比例。训练PPL与验证PPL来自不同分布，验证数值较低也不能单独证明数据泄漏。

第9页的规模实验覆盖约653M至1.7B激活参数，参数口径不含embedding，用拟合曲线报告约1.16倍的计算效率。这里比较的是达到某种损失的计算预算关系，尚未给出任意设备上的墙钟加速。

第10—12页的主对照更接近实际模型：共同1.4T训练token、48B总参数/3B激活规模、4k训练窗口及共同训练安排，再比较MLA、GDN-H与KDA。阅读表3—5时应同时保留评测方式。多选题可能用选项PPL，生成题可能用Avg@k；Avg@64表示多次结果取平均，并不等于从64个答案里挑一个最好答案。

KDA有多项提升，也有例外。例如base的EvalPlus为60.2，GDN-H为63.1；SFT的LiveBench为45.2，另外两种为46.4和45.7。第12页长上下文表的平均分KDA较高，个别子任务仍由其他架构领先。平均分能概括某套任务权重下的表现，读者部署时还需找自己的目标任务。

最后看第28页：发布的5.7T模型与Moonlight同为约3B激活，但总参数分别为48B和16B。这是两个完整系统的比较。若研究问题是“只换注意力核心有多少收益”，应回到1.4T那组共同设置。

## 第13—16页：把三种效率分开

论文涉及三种不同的量：注意力kernel运算量、单条请求延迟、增大batch后的吞吐。它们可以相关，但不相等。

第13页图7明确给batch1，在1M长度处标prefill约2.9倍、decode约2.2倍；第16页文字将后者写成约2.3倍。开头更大的约6.3倍与更大batch的条件相关。引用时带上图、长度与batch，比只摘最大倍率更有用。完整硬件、精度和每点配置没有形成足够详细的复现实验表，读者仍需在目标环境重新测量。

第15页还给出每头注意力核心的FLOPs近似式。头宽为$d_h$、块长为$C$：

$$
\begin{aligned}
F_{\mathrm{KDA}}&=6Td_h^2+3TCd_h+TC^2,\\
F_{\mathrm{full}}&\approx2T^2d_h.
\end{aligned}
$$

代入$d_h=128,C=64$，两式在$T=496$代数相等。这不表示长度到497时GPU必然更快；投影、MoE、内存、通信、算子启动和硬件利用率都影响整模型时间。混合模型还保留全局注意力层，整体prefill仍有二次项。

这篇论文值得带走的判断方式是：先从更新规则确认模型做了什么，再看计算组织节省了什么，最后用对应条件下的实验确认节省是否转化成有用的质量和速度。三者各有证据，不能互相代替。

## 练习

### 1. 写入发生在位置2，查询位于位置4。它们之间该乘哪些遗忘系数？

<details><summary>展开解答</summary>

位置2的写入发生在该位置衰减之后，因此后续经历$\alpha_3\odot\alpha_4=\Gamma_4/\Gamma_2$。再次乘$\alpha_2$会把当前写入错误地多衰减一次。查询若就在位置2，比值应为全1。

</details>

### 2. 一块有4个位置，键宽2，值宽3。M、W、E和输出O各是什么形状？

<details><summary>展开解答</summary>

$M$为$4\times4$，$W$为$4\times2$，$E$为$4\times3$，$O$为$4\times3$。块初态$S_0$为$2\times3$，因此$WS_0$为$4\times3$，可与$U=MV$相减。

</details>

### 3. 为什么构造L删掉对角线，计算O却保留对角线？

<details><summary>展开解答</summary>

求当前位置的误差时，只扣除较早写入对当前预测的贡献，所以L使用严格下三角。输出读取更新后的状态，必须包括当前刚写入的内容，所以O使用含对角线的下三角。取单位置、初态0、单位键、写入率1即可验证：输出应读到本次value，若删对角线则误成0。

</details>

### 4. 把UT中的逆矩阵写成代码，最直接就用torch.linalg.inv吗？

<details><summary>展开解答</summary>

需要求的是$(I+L)M=B$，而$I+L$是单位下三角矩阵。可以使用`torch.linalg.solve_triangular`，直接求所需解，利用三角结构。符号逆表示线性关系，不要求显式构造一般矩阵的逆。

</details>

### 5. 拟合说计算效率1.16倍，能否把实测30分钟直接除以1.16？

<details><summary>展开解答</summary>

需先确认30分钟对应何种工作和配置。拟合讨论一定模型/数据范围内达到损失目标所需的计算量；墙钟时间还受数据读取、通信和硬件利用率等影响。要给时间预测，至少需要目标配置的吞吐或同条件实际运行，而不是直接拿FLOPs倍率换时间。

</details>

### 6. 两个模型都标3B激活、都训练5.7T，比较就只剩架构差异了吗？

<details><summary>展开解答</summary>

还要检查总参数、专家稀疏度、数据组成、优化器及后训练等。报告的Kimi Linear与Moonlight总参数为48B和16B。激活规模相近只说明每token访问的参数规模相近，并没有控制全部模型容量和训练条件。共同1.4T的主对照更适合分析注意力替换。

</details>
