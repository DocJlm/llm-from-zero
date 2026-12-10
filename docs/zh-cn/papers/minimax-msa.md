---
{
  "id": "paper-minimax-msa",
  "title": "带读MSA：少看一些历史，怎样选、算和验证",
  "description": "从因果选块推导KL教师和LSE合并，分开注意力FLOPs与真实模型效率。",
  "kind": "paper",
  "part": "注意力与推理系统",
  "order": 144,
  "sourceChecked": "2026-12-11",
  "prerequisites": [
    {
      "id": "course-causal-attention",
      "title": "亲手算一次因果Attention",
      "link": "/zh-cn/course/06-transformer/causal-attention"
    },
    {
      "id": "course-flash-attention",
      "title": "分块计算相同的Attention",
      "link": "/zh-cn/course/12-training-systems/flash-attention"
    }
  ],
  "related": [
    "model-minimax-m3",
    "lab-sparse-blocks"
  ],
  "sources": [
    {
      "title": "MSA原论文v2",
      "url": "https://arxiv.org/abs/2606.13392v2",
      "version": "30页文字与14图6表19式；109B/3T实验、128K质量与1M效率分开"
    },
    {
      "title": "M3固定模型卡与配置",
      "url": "https://huggingface.co/MiniMaxAI/MiniMax-M3/tree/f0e1c1e04d40177e4673a22097036854f536e9c0",
      "version": "60层配置与处理器/模板；与发布图分数差异保留"
    },
    {
      "title": "M3.1固定模型卡与配置",
      "url": "https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash/tree/ce7f4df87d2e05262f5775f373dac4772f134041",
      "version": "2026-12-11 对回混合量化、DSpark、effort 模板和许可；多芯片指南更名，正文相同"
    },
    {
      "title": "MSA固定代码",
      "url": "https://github.com/MiniMax-AI/MSA/tree/80434d7f67877c6570ca19cac444b84bc9855dac",
      "version": "采用README/adapter/index utils与接口范围；实际paged合同与旧README不同"
    },
    {
      "title": "M3发布稿",
      "url": "https://www.minimax.io/blog/minimax-m3",
      "version": "独立正文/评测说明与静态图；OSWorld概览75.2对详细表70.06差异保留"
    },
    {
      "title": "M3.1发布稿",
      "url": "https://www.minimax.io/blog/minimax-m31f",
      "version": "2026-10-19发布文；成本图按日期/每题或整套分母区分"
    }
  ],
  "originalUrl": "https://arxiv.org/abs/2606.13392v2",
  "originalTitle": "MiniMax Sparse Attention"
}
---

# 带读MSA：少看一些历史，怎样选、算和验证

## 1. 先给一个不该答错的例子

一段材料有四个块：开头约定、无关记录、后来修订、当前问题。如果只保留最近两块，可能错过开头定义；如果永远保留开头和当前块，又可能错过修订。我们希望访问范围随内容改变。

MSA为每个GQA组选择历史块。它保留标准softmax注意力的计算形式，改变参与计算的集合。阅读原文时要分别追问：选择是否正确、选中集合上的计算是否正确、节省是否转化为真实速度。这三个问题不能用同一个分数回答。

原文：[MiniMax Sparse Attention v2](https://arxiv.org/abs/2606.13392v2)。预备知识：[因果注意力](/zh-cn/course/06-transformer/causal-attention)、[FlashAttention](/zh-cn/course/12-training-systems/flash-attention)。

## 2. 为什么先取块内最大值

索引query与历史索引key点积，得到每个token的相关分数，再对连续块取最大值。一个块只要有一个高度相关的token，就有机会入选。

例如两个块的分数分别是[10,0]与[6,6]。取max会选前者，取平均会选后者。它们代表不同的检索偏好，不能为了方便把max改成mean。未来token必须先遮住，否则一个尚未出现的高分token可能替整个块拉票。

softmax在同一行保持排序，因此按最大概率选块与按最大logit选块有相同排序，可以省掉指数计算。但这不说明块概率之和的排序也相同。相同分数的tie规则也需固定。

## 3. 同组共享选择，当前块占一个名额 {#group-block-budget}

GQA让多个query头共享一组KV。MSA进一步让同组头共享索引器选出的块。不同组仍可作不同选择，并不把所有头压成一个检索偏好。

每组选择k个块时，当前自块包含在这k个之内，不是额外加一个。选k=2时，若必须看当前块，就只剩一个远程名额。可见块不足k时使用实际可见集合；不能填入未来块，也不能重复块使它获得双倍权重。

主注意力只在选中集合上归一化，所以它与完整注意力通常不同。把所有可见块都选上时，应退化回相同的完整注意力，这是一个很有用的程序检查。

<SparseBlocksLab />

## 4. 索引器向谁学习 {#teacher-distribution}

TopK是一项离散选择。索引器选第1块还是第2块，没有像连续乘法那样自然的导数。论文让主分支提供教师概率，用KL训练索引器。

设同组两个教师头给出[.9,.1]与[.2,.8]，正确平均为[.55,.45]。先平均各头logit再softmax却会得到[.6,.4]。平均对象变了，教师就变了。

限制到选中支持集时，还须先让每个头各自归一化，再平均。完整分布[.8,.1,.1]与[.1,.2,.7]若只保留前两项，教师应为[11/18,7/18]；先平均再归一化会得到[.75,.25]。

$$
L_{KL}=\sum_j p_j\log\frac{p_j}{q_j},\qquad
\frac{\partial L_{KL}}{\partial z_j}=q_j-p_j.
$$

这里p是固定教师，q是学生logit z的softmax。论文既阻断教师分支梯度，也在索引输入处detach，防止KL反过来改变骨干。warmup先用完整注意力给索引器稳定目标，再启用稀疏选择；附录早期的额外value输出在最终设计中被去掉。

## 5. 把循环反过来，还要正确合并 {#lse-combine}

按query逐个计算，会重复读取许多相同KV块。KV-outer先找出哪些query选了一个块，把这些query收集起来处理，改善数据复用。

但一个query的不同块可能由不同工作单元计算，各自的softmax分母不同。假设两块只有一个token，logit为0与ln9，value为0与10。局部输出分别0与10，直接平均得到5；正确全局输出却是9。

$$
O=\sum_s e^{\ell_s-\ell}O_s,\qquad
\ell=\log\sum_s e^{\ell_s}.
$$

这里ell_s是第s块的logsumexp。权重应来自各块分母，而不是块数。反向索引、调度、局部输出buffer和合并都要花时间，计时不能只测最漂亮的一段kernel。

<ProbabilityMergeLab />

三个算例的[独立算术参考](/labs/140-sparse-blocks/interactive-arithmetic-reference-v1.json)与[交互计算代码](/labs/140-sparse-blocks/interactive-arithmetic.mjs.txt)可逐项核对。

## 6. 28.4倍到底减少了什么

原文注意力FLOPs近似为：

$$
F_{full}=2H_qd_hN^2,\qquad
F_{MSA}=H_{kv}d_{idx}N^2+4H_qd_hNkB_k.
$$

第一项索引仍然是二次项，只有固定k/Bk下的主分支项随N线性增长。取64Q、4KV、head128、index128、k16、块128，N=1,048,576时两式之比约28.44；这是公式估算，不是实测吞吐。

N不断增大时，在这些固定参数下比值趋向32，而不是无限增大。内存访问、选择与调度、MLP、通信不在这个简式里，真实端到端速度也不会自动等于28.44。

论文图4分别报告1M时14.2倍prefill注意力加速、7.6倍decode注意力加速。M3发布稿相对前代M2的9/15倍属于不同模型和基线，不能混在这张对照里。

## 7. 质量证据也要看分母

论文主要验证41层109B总/6B激活模型，在3T训练预算下比较完整注意力、从头稀疏训练与完整模型转稀疏继续训练。后者从2.6T检查点继续400B，其中40B用于warmup；不是无需训练的替换。

结果并非每项都不下降。HumanEval为61.0/64.0/57.9，MMMU为46.8/45.9/44.5，分别对应完整、从头稀疏、继续稀疏。再进行约140B长上下文训练后，128K的HELMET总体46.53→45.93，RULER总体72.00→72.12。1M效率测量不能替代1M质量评价。

另一处容易误读的是score recall。它比较“索引器找回的理想TopK质量”与“理想TopK本身的质量”。若五块均分概率，理想Top1只有.2质量，正确找回它的相对召回是1，绝对覆盖却只有.2。高相对召回并不保证保留了几乎所有上下文信息。

## 8. 练习与源码入口

<details><summary>[10,0]与[6,6]，max和mean为何选不同块？</summary>max强调单个最相关位置，mean强调块内平均相关性；前者10大于6，后者5小于6。</details>

<details><summary>k=2且保留当前块，最多还选多少远程块？</summary>最多1块。当前块已经占用预算；早期可能连两个可见块都没有。</details>

<details><summary>教师概率[.9,.1]和[.2,.8]如何合并？</summary>逐项平均得到[.55,.45]。不要先平均logit，那对应另一种分布。</details>

<details><summary>两个局部输出0、10为什么不能直接平均？</summary>两块softmax分母可能不同。logit0与ln9时质量比例1:9，正确输出9。</details>

<details><summary>固定选2048个token，为什么整体仍有二次项？</summary>索引器仍为query与历史key打分；固定的是主注意力预算，不是索引计算范围。</details>

<details><summary>相对TopK召回1，是否意味着覆盖全部概率质量？</summary>不是。它的分母是理想TopK质量；五块均匀且k=1时可相对召回1、绝对覆盖.2。</details>

固定[MSA源码](https://github.com/MiniMax-AI/MSA/tree/80434d7f67877c6570ca19cac444b84bc9855dac)提供SM100实现。阅读顺序是输入合同、索引与CSR、调度、attention与合并，再看基准；硬件特定代码不能直接套到任何GPU。固定接口实际要求分页KV为[num_pages,Hkv,page_size,D]，页大小等于块大小，并同时传cu_seqlens_q/k与page_table；旧README的互斥说明不可直接照抄。输入支持BF16/FP8，FP16只可作为partial选项。

配套[Lab140](/zh-cn/labs/sparse-blocks)提供严格CSR往返、1152次标量对照、教师分布与梯度检查，以及三步CPU恢复诊断；[完整实验设计](/zh-cn/labs/sparse-blocks#full-design)继续列出单卡至8卡方案。微型PyTorch实现用完整矩阵加mask检验数学，不用于证明稀疏kernel速度。
