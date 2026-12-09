---
{
  "id":"paper-seed-diffusion", "title":"Seed Diffusion带读：从遮词到纠错，再把每一轮算进成本",
  "description":"解释离散噪声、编辑增强、轨迹筛选和块并行，并核清速度与质量的比较条件。",
  "kind":"paper", "part":"Seed与推理训练", "order":211, "sourceChecked":"2026-10-26",
  "originalTitle":"Seed Diffusion: A Large-Scale Diffusion Language Model with High-Speed Inference",
  "originalUrl":"https://arxiv.org/abs/2508.02193v1",
  "prerequisites":[{"id":"course-diffusion-language-models","title":"掩码与扩散语言模型","link":"/zh-cn/course/09-modern-architectures/diffusion-language-models"}],
  "related":["model-seed-code","paper-seed-coder","paper-stable-diffcoder","course-inference-prefill-decode","course-inference-kv-cache"],
  "sources":[
    {"title":"Seed Diffusion technical report","url":"https://arxiv.org/abs/2508.02193v1","version":"v1全11页，公式与图表原页核读"},
    {"title":"Seed Diffusion发布文","url":"https://seed.bytedance.com/en/blog/seed-research-seed-diffusion-preview-released-a-diffusion-language-model-delivering-breakthrough-2-146-tokens-s-inference-speed","version":"2025-07-31正文；与报告口径分别核对"}
  ]
}
---

# Seed Diffusion带读：从遮词到纠错，再把每一轮算进成本

## 1. 这一轮填上的词，下一轮还能改吗

给一段程序遮住几个词，让模型填写，似乎很像完形填空。但有一个关键区别：练习册里未遮住的词通常是正确的，模型自己上一轮填上的词却可能是错的。如果把“可见”当作“可信”，错误就会被锁在结果里。

Seed Diffusion Preview以代码为实验场景，在mask训练之外引入编辑扰动，让模型学习重新检查可见内容。它还筛选生成轨迹，并研究怎样用更少去噪轮数达到可接受质量。它是离散扩散路线的探索，不是从图像模型直接移来一个高斯噪声公式就完成的系统。

阅读顺序可以按第3节的四个环节走：先看怎样破坏样本，再看哪些恢复路径值得学，然后看训练如何推动更快收敛，最后看块并行与缓存。第4节的成绩和速度需要在这些实现条件下理解，不能反过来用一个速度数字补齐未公开细节。

## 2. 给每个位置加噪，不等于独立地猜每个词

设原文某位置是词x，噪声强度为gamma。mask过程让它以1−gamma的概率保留，以gamma的概率变成专用的空位标记m：

$$
q(x_t[i]=c\mid x_0[i])=
\begin{cases}
1-\gamma_t,&c=x_0[i],\\
\gamma_t,&c=m.
\end{cases}
$$

多个位置的加噪可以独立抽样，但恢复词的Transformer仍读取整段可见上下文。两件事不要混淆：独立的是如何制作损坏输入，不是语言中的词彼此没有依赖。若两个位置需要共同选成AA或BB，单独从各自边缘概率抽样仍可能得到AB，这一点在[扩散语言模型主线](/zh-cn/course/09-modern-architectures/diffusion-language-models)有精确小分布示例。

对于更强噪声t与较弱噪声s，在gamma_s小于1的未mask位置上，保持原词的条件概率和新变成mask的概率分别为：

$$
\frac{1-\gamma_t}{1-\gamma_s},\qquad
\frac{\gamma_t-\gamma_s}{1-\gamma_s}.
$$

两者之和为1。已是mask的位置继续保持mask，这叫吸收状态。本书对三位置、十组噪声强度组合、每组八种目标mask布局做80项有理数检查，确认先从干净样本到s、再到t，与直接加到t的边际一致。这是概率机制验证，没有训练语言模型。

## 3. 两次编辑，为什么可能等于零距离

先把`ab`插入一个c，得到`acb`，再把c删除，回到`ab`。实际做了两次操作，起点到终点的最少编辑距离却为0。操作记录和两段文本之间的距离回答不同问题。

论文第3.1节前80%的扩散训练步骤采用mask噪声，后20%额外加入编辑噪声。编辑可以插入、删除或替换；目标操作数近似按原长度L与调度量alpha决定：

$$
k_t=\lfloor L\alpha_t\rfloor,\qquad 0\leq\alpha_t\leq0.1.
$$

kt控制施加多少次扰动，不保证最终Levenshtein距离恰好等于kt。后者计算从起点到终点至少需要几次单词级编辑；有抵消时它会更小。具体实现还必须说明编辑位置、删除后索引如何变化、变长样本怎样对齐。

加入编辑扰动后，非mask词也可能错误，模型因此需要重新预测它们。报告明确没有直接沿用“把所有未mask输入原样复制到输出”的策略。注意后20%是加入额外目标，并不是丢弃mask学习。正文只能解释已公开的目标结构，不能补造完整变长对齐代码。

## 4. 学会所有恢复顺序，和学会好用的顺序

四个空位理论上可以有许多填充次序。如果无限制地学习全部次序，就会包含一些在有限模型和数据下很难利用的路径。比如后面的函数使用某个变量，先决定变量表示方式，再补后续调用，可能比每次毫无结构地选择位置容易。

这里说的是生成决策之间的依赖，不是要求最终程序必须按模型生成顺序执行。FIM可以先读后缀再写中间，仍得到正常排列的代码。语言的书写顺序、程序的运行顺序、模型恢复词的顺序是三个概念。

第3.2节从预训练扩散模型生成许多候选轨迹，用证据下界ELBO作为筛选依据，再用选出的轨迹训练模型。ELBO可理解成用于学习概率模型的一种可优化下界，而不是独立执行测试分数；它更高不自动证明代码符合用户需求。

这些轨迹也不是免费出现的。被筛掉的路径同样消耗过生成计算，筛选自身也需要计算。如果只记最后留下的训练样本数，会低估总成本。论文的路径筛选与[Coder教师筛选](/zh-cn/papers/seed-coder)作用对象不同，但都需要保留筛选前后的数量与依据。

## 5. 缩短轨迹，还要避免很快地产生错误

第3.3节的意图是联合考虑采样步数和最终输出质量。报告写出类似“轨迹长度减验证器分数”的期望目标，说明直接压短轨迹会不稳定，因此改用基于不同轨迹状态之间编辑距离的代理目标。

这里的V是模型验证器。它提供学习信号，不能仅由名字就保证每份程序正确。正式实验还需要独立测试，记录验证器自身的漏判、误判与成本。若模型用更少轮数迅速生成错误，速度本身不是成功。

式(11)原图写的是距离倒数的期望。给两次距离1和3，平均倒数为：

$$
\frac12\left(1+\frac13\right)=\frac23,
\qquad
\frac{1}{(1+3)/2}=\frac12.
$$

它不等于先平均距离再求倒数。更关键的是，选到同一状态或两个相同状态时距离为0，倒数没有有限值。轨迹`ab→ab→ac`的九个有序状态对中有五个距离为0，排除同一索引也还会留下重复状态。

这份报告没有给出完整采样分布、排除规则或平滑细节。因此本书保留机制解释与这个边界，不把自行添加一个很小常数的代码称作“官方代理损失复现”。这也不证明作者实际运行的代码发生除零；公开公式与实际实现需要更多证据才能对齐。

## 6. 为什么一轮能填32个位置，仍未必快32倍

块并行每一轮要处理整个块，有些位置还会被多次重写；块之间保持因果顺序，已生成块的KV可以缓存。缓存减少重复计算，但不让当前块的全部去噪过程消失。先了解[预填与逐步生成](/zh-cn/course/13-inference-deployment/prefill-and-decode)及[KV缓存](/zh-cn/course/13-inference-deployment/kv-cache)，就能分清减少了哪部分工作。

本书用两组人工假设计算，均生成128个最终位置，每块32个位置，并另加8毫秒预填和10毫秒验证：

| 假设 | 去噪计算 | 全过程 | 实际预测位置数 |
|---|---:|---:|---:|
| 每块4轮、每轮2毫秒 | 4×4×2=32毫秒 | 50毫秒 | 512 |
| 每块8轮、每轮5毫秒 | 4×8×5=160毫秒 | 178毫秒 | 1024 |

若对照逐位置1毫秒，再加相同预填与验证，为146毫秒。第一组更快，第二组更慢。表中所有时间都是算例，不是硬件测量；它说明预测位置数、最终有效位置数与耗时必须分别记录。

真实测试还要保存停止条件、输出长度、分词器、并发、缓存重算、失败和验证器调用。吞吐分母应明确数最终交付token还是内部候选token；后者大量被推翻时，数字可能变大，却没有交付更多有效结果。

<SeedCodeDiffusionLab />

## 7. 2146token/s的脚注，比柱子的高度更重要

报告给出H20上2146token/s，覆盖八个代码基准。图1脚注明确指出其他模型的条件不同：Mercury使用H100和私有数据，Gemini的速度来自混合任务，硬件未明；约束输出格式的提示也可能影响速度。因此这张图提供各自报告的线索，不能直接作为同条件系统比较。

质量也不是所有项目一起上升。Diffusion在CanItEdit为54.3，Coder为50.5，相差3.8个百分点；发布文写成4.8，按两数相减应为3.8。Aider的两次尝试条件则是44.4对57.1。不能由总模型之间一个任务的差异，单独证明编辑增强阶段贡献了全部收益。

这版重点在代码，没有LongCoT复杂推理组件，也没有给出可复建全部系统的参数表和实现。表中Diffusion参数量是空缺，不能因它使用Coder数据流程就替它写8B。更大规模、复杂推理和完整部署效果，应等待各自证据，而不是放进本版结论。

本书伴随实验覆盖编辑抵消、mask边际、成本分母等可以完整核验的小问题。完整的可选CPU小模型、单卡与多卡方案保持为设计，不用未经执行的训练曲线装饰这些说明。整体路线可回到[模型专题](/zh-cn/models/seed-code)。

[下载原创代码实验包](/labs/seed-code/seed-code-companion-v1.zip)，按[模型专题](/zh-cn/models/seed-code)的两条命令生成记录并独立复算。

在[补丁交付实验](/zh-cn/labs/repair-submissions)里打开“票号排序”。第一份改动过了测试，编辑者却继续修改。切换“已试候选覆盖”和“按信号交付”，核对同样三次尝试得几分。这里能检查编辑之后交哪一份，无法据此估算扩散模型的去噪轮数。

## 8. 阅读检查

<details class="check-question"><summary>1. mask独立抽样，意味着模型独立预测各位置吗？</summary>不意味着。前向加噪的独立性与反向模型如何利用整段上下文是不同问题。</details>

<details class="check-question"><summary>2. 做了两次编辑，最终距离一定是2吗？</summary>不是。插入后删除、替换后恢复都可能抵消，最终距离为0。</details>

<details class="check-question"><summary>3. 后20%加入编辑目标，等于不再训练mask目标吗？</summary>不是。来源说额外加入编辑增强，不能删除原有目标后仍称相同训练方案。</details>

<details class="check-question"><summary>4. 为什么不能直接实现式(11)并声称复现？</summary>公开式子未完整交代状态对采样、零距离与代理损失实现。自行补充可做原创变体，但必须标注差异，不能冒充官方算法。</details>

<details class="check-question"><summary>5. 内部预测了1024个位置，可把它们全当最终输出吞吐吗？</summary>不能。这个算例最终只有128个位置，其余是重复预测。指标要说明有效输出与内部计算各自的分母。</details>

<details class="check-question"><summary>6. 54.3对50.5能证明某个单独训练阶段提高3.8个百分点吗？</summary>只证明这两个报告结果相差3.8个百分点。若模型还在其他训练和系统环节不同，不能把总差异归因于单一阶段，需隔离消融。</details>

来源：[Seed Diffusion v1](https://arxiv.org/abs/2508.02193v1)，重点第3节、图1脚注和表1；[官方发布文](https://seed.bytedance.com/en/blog/seed-research-seed-diffusion-preview-released-a-diffusion-language-model-delivering-breakthrough-2-146-tokens-s-inference-speed)。
