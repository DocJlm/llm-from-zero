---
id: paper-kimi-k3
title: 带读 Kimi K3：沿序列、深度和专家三个方向检查证据
description: 逐项拆解有界衰减、MLA投影吸收、AttnRes在线合并、LatentMoE、蒸馏与系统评测，区分代数等价、实现选择和作者报告的训练结果。
kind: paper
part: 混合架构与长任务训练
order: 114
originalTitle: "Kimi K3: Open Frontier Intelligence"
originalUrl: https://github.com/MoonshotAI/Kimi-K3/blob/3cb39dfd32e51c3328e2e4b4af21341247d06c43/k3_tech_report.pdf
sourceChecked: 2026-09-20
prerequisites:
  - id: model-kimi-k3
    title: Kimi K3：序列、深度与专家
    link: /zh-cn/models/kimi-k3
  - id: course-multi-head-attention
    title: 多头注意力与形状
    link: /zh-cn/course/06-transformer/multi-head
related:
  - lab-kimi-k3
  - paper-kimi-linear
  - paper-kimi-k2
  - course-residual-normalization-ffn
sources:
  - title: Kimi K3技术报告
    url: https://github.com/MoonshotAI/Kimi-K3/blob/3cb39dfd32e51c3328e2e4b4af21341247d06c43/k3_tech_report.pdf
    version: 3cb39df；47物理页
  - title: K3文本模型固定实现
    url: https://huggingface.co/moonshotai/Kimi-K3/blob/f831ab66814297da540d832a5235f8e904f29d06/modeling_kimi_linear.py
    version: f831ab6；是K3实现，不是原Linear版本
  - title: Attention Residuals原报告
    url: https://github.com/MoonshotAI/Attention-Residuals/blob/85e22310fe5ee860b4a023de312d791de8a5a5e6/Attention_Residuals.pdf
    version: 85e2231；本文使用方法与证据，不代替独立完整带读单元
---

# 带读 Kimi K3：沿序列、深度和专家三个方向检查证据

K3报告把架构、训练和服务系统放在一起。阅读时，最有用的做法是先问每个变化解决哪一个具体问题，再检查证据属于哪一层：公式能证明什么，代码实际做了什么，实验又测了什么。

本篇依据47页[固定报告](https://github.com/MoonshotAI/Kimi-K3/blob/3cb39dfd32e51c3328e2e4b4af21341247d06c43/k3_tech_report.pdf)及选定参考实现。第4—10页主要讲结构，11—16页讲训练，17—25页讲系统，26—34页给评测与案例，43—47页为附录。参考文献和贡献名单也属于文档，但其中列出的其他论文需要另读，不能从一个引用条目补齐未公开的方法。

## 第4—5页：有界衰减怎样影响分块算法

KDA按key通道衰减状态，再进行delta纠错。合并写成：

$$
\begin{aligned}
S_t&=(I-\beta_tk_tk_t^\top)
\operatorname{Diag}(\alpha_t)S_{t-1}\\
&\quad+\beta_tk_tv_t^\top.
\end{aligned}
$$

两个矩阵因子的顺序有意义：先衰减，再按当前键纠错。一般不能交换。每个输出读取本token更新后的状态，所以分块内因果矩阵保留对角线。UT推导沿用[Linear带读](./kimi-linear)，K3的重点变化在门和计算范围。

设从块开头到位置$i$的累计保持率为：

$$
\Gamma_i=\alpha_1\odot\cdots\odot\alpha_i.
$$

并行表达式中会使用逐通道的$Q_i\odot\Gamma_i$与$K_j/\Gamma_j$。当$\Gamma_j$很小时，倒数可能超出低精度范围。这解释了为何一种看似“只改门函数”的设计，会改变矩阵乘法内核的组织。

K3用$g=-5\sigma(e^Az)$、$\alpha=e^g$，16个位置的累计log衰减处于$(-80,0)$。因此逆缩放小于$e^{80}$。BF16的最大有限值约$3.39\times10^{38}$，它的自然对数约88.719，范围足以容纳这个特定因子。

Lab35取$A=0,z=8$，旧门16步逆缩放的log约128.005，K3约79.973。这里比较的是log范围；没有调用GPU核，也没有把所有中间矩阵都检查一遍。乘上大Q/K、在很多通道求和，仍可能出现其他风险。

图3展示的是$A=0$的门曲线与计算路径。它能说明参数化和设计意图，不能独自测出整个K3训练的加速倍率。固定源码调用外部FLA内核时传入`safe_gate`与`lower_bound=-5`，本篇没有把这几行调用视为外部内核全部实现已经复现。

## 第5页与参考前向：用代数检查MLA

为了避免行列记号混淆，下面全部使用行向量。一个头的压缩历史为$C\in\mathbb R^{T\times r}$，上投影为$W_K\in\mathbb R^{r\times d_c}$、$W_V\in\mathbb R^{r\times d_v}$。共享K支路为$B\in\mathbb R^{T\times d_s}$，查询分为$Q_C,Q_S$。

展开路径是：

$$
\begin{aligned}
K_C&=CW_K,\quad V=CW_V,\\
S&=\frac{Q_CK_C^\top+Q_SB^\top}{\sqrt{d_c+d_s}},\\
P&=\operatorname{softmax}(S+M),\\
O&=PV.
\end{aligned}
$$

$M$是同样的因果mask，$P$沿历史位置归一化。压缩路径利用矩阵乘法结合律：

$$
\begin{aligned}
\widetilde Q_C&=Q_CW_K^\top,\\
S&=\frac{\widetilde Q_CC^\top+Q_SB^\top}{\sqrt{d_c+d_s}},\\
O&=(PC)W_V.
\end{aligned}
$$

两者的softmax输入一样，才能得到同样的权重；不是把softmax随意穿过线性投影。query相关的输出门放在各头输出之后，两条路径保持相同位置。真实模型还会拼头并乘输出投影。

这里的$C$对应latent归一化之后的向量。归一化是非线性的，不能仅凭结合律把它也吸收到输入投影里。Lab35直接给出已归一化步骤之后的小向量，用标量循环、两条张量路径、反向梯度与逐前缀计算交叉核对。

固定K3配置中，$r=512,d_c=128,d_s=64,d_v=128$，共96头。虽然字段名仍包含“rope”，前向的`rotary_emb=None`且要求NoPE；64维共享支路直接参与点积，没有被旋转，也没有被删除。

参考实现把K/V展开后写入缓存。论文讨论压缩缓存是一种结构和系统方案，不能由此推断所有公开前向都采用它。按指定条件核算27GiB与1440GiB的差别，是检查实现的重要例子，并不是两种模型能力的比较。

## 第6页：AttnRes到底对哪一个轴做softmax

固定一个token位置，收集此前深度来源$b_0,\ldots,b_n$。每个子层有自己的参数查询$w$，分数是$w^\top\operatorname{RMSNorm}(b_i)$，softmax沿$i$归一化。

一个二维例子足以说明：来源为$[2,0]$和$[0,2]$，查询为$[1,0]$。忽略很小的eps时，归一化key为$[\sqrt2,0]$与$[0,\sqrt2]$，所以分数是$[\sqrt2,0]$。第一来源权重约0.8044，输出约$[1.6089,0.3911]$。

如果当前样本把第一来源也变成$[0,2]$，查询参数虽然没变，权重会变为各0.5。可学习的“固定查询”与“输入无关的固定混合系数”是两回事。

value保留原幅度也很关键。来源$[2,0]$与$[20,0]$在零查询下输出$[11,0]$。若顺手把value也归一化，就改了方法。RMSNorm减少大幅度来源在打分阶段的直接优势，不会把原始value整体限制成单位量级。

Block版本保留embedding、已完成块和当前部分和。部分和为空时不增加一个零向量；embedding也只出现一次。K3参考代码按完整decoder层计块长12，attention与MLP各有一次查询，因此93层最终为8块加embedding。独立AttnRes论文把attention和MLP分别计作“层”，需要先转换计数口径。

## 为什么可以在线合并深度来源

已完成块不再变化，同一组未来查询可以提前对它们计算。当前块的部分和则要等前面的子层产生。如何把两批结果精确合起来，而不是先各做softmax后再平均？

对一个来源集合$A$，保存三个量：

$$
\begin{aligned}
m_A&=\max_{i\in A}s_i,\\
\ell_A&=\sum_{i\in A}e^{s_i-m_A},\\
u_A&=\sum_{i\in A}e^{s_i-m_A}b_i.
\end{aligned}
$$

两个集合合并时，先取$m=\max(m_A,m_B)$，然后：

$$
\begin{aligned}
\ell&=e^{m_A-m}\ell_A+e^{m_B-m}\ell_B,\\
u&=e^{m_A-m}u_A+e^{m_B-m}u_B,\\
h&=u/\ell.
\end{aligned}
$$

重新缩放让所有指数使用同一个基准。$\ell$是指数和，不是它的对数。两批各自归一化后简单平均，会丢掉各自的总权重。Lab35实际使用很大的正负logit验证稳定合并。

这解释了调度怎样减少重复读取，而不是把层函数之间的顺序依赖消除。直接算每个子层对至多$N$个来源的点积，工作量仍随子层数和来源数一起增长；批量查询与缓存解决的是另一部分系统成本。

## AttnRes证据：用独立论文补方法，不挪用倍率

独立[AttnRes报告](https://github.com/MoonshotAI/Attention-Residuals/blob/85e22310fe5ee860b4a023de312d791de8a5a5e6/Attention_Residuals.pdf)有较小模型缩放实验和48B总量/3B激活主实验。主实验按27个完整块、54个子层、每6个子层一组组织，和K3的93层不是同一模型。

它的零查询、去RMSNorm、静态混合和分块长度等消融用于判断深度连接设计。在特定配置里，输入相关查询略好但增加投影和串行读取，说明质量与系统代价需要一起比较。训练曲线和梯度分布的改善是实验观察，不是“任何深度下梯度都不会消失”的证明。

论文约1.25倍同等loss计算量拟合，与K3报告的2.5倍综合配方结果有不同模型、数据和拟合条件。不能把两者相乘，也不能将其写成两个可直接叠加的墙钟提速。此处补足K3所用方法，独立AttnRes完整带读另行组织。

## 第7—9页及附录：稀疏容量带来的新问题

LatentMoE的路径可以写为：

$$
\begin{aligned}
z&=W_\downarrow x,\\
u&=\sum_{i\in\mathcal T(x)}p_iE_i(z),\\
y&=\sum_j E_j^{\mathrm{shared}}(x)\\
&\quad+W_\uparrow\operatorname{RMSNorm}(u).
\end{aligned}
$$

路由专家在3584维空间，共享专家在7168维空间。RMSNorm放在聚合后、上投影前，控制不同专家组合带来的尺度变化。SiTU再限制每个门乘积坐标的幅度；这两处处理的数值环节不同。

附录A用$\beta\tanh(z/\beta)$在原点附近约等于$z$解释局部行为，$\beta$趋向无穷时逐点恢复未截幅的线性因子。有限$\beta_1=4,\beta_2=25$给出中间坐标100的界，后续输出矩阵仍可放大。

Quantile Balancing将路由看成带容量的分配问题，用每token和每expert阈值寻找平衡偏置。训练中的实现再用全局直方图近似分位数，偏置影响下一步选择。理论最优分配、有限轮阈值迭代、实际跨batch更新是三个不同对象。

例如两token对两expert的分数为$[[0.9,0.8],[0.7,0.1]]$，各选一个且各专家目标收到一个。平衡最优分配是第一个token选expert1、第二个选expert0，总分1.5。阈值更新可能把第一行变成并列分数，此时简单按较小下标打破平局会选成同一专家。恢复可行分配需要处理tie；这个有限矩阵例子不等于对生产负载的测量。

附录中的全局分位数也不是各卡局部分位数平均。直方图跨rank相加，误差由当前bin宽决定；bin数1000不表示数值误差在任何分数范围都固定小于0.001。

## 第10—16页：训练目标和任务预算怎样连接

第10页将Muon用于attention投影的方式改为per-head：先按头切分动量矩阵，再各自做NS。这个操作与对完整Q/K/V矩阵做一次NS一般不同，因为正交化是矩阵整体的非线性变换。报告的解释是减少大尺度头对共享方向的主导；稳定性和优化器开销仍属于作者实现中的观察。本实验不将MLA的线性结合律误用于证明两种Muon操作等价，也不补写未公布的一维参数组配方。

K3同时改变架构、数据与训练配方。图7的2.5倍来自同等验证loss的拟合算量比较，缺少逐点纵轴数值时，更不应从图片反造精确原始曲线。不同学习率调度分别搜索超参数，实验比较的也不是固定所有超参数后仅更换曲线形状。

视觉从头与语言联合训练，图6显示特定设置下梯度尖峰较少。编码器初始化、归一化和bias设计同时变化，不能只凭这张图证明“所有视觉预训练都没有价值”。实际是否合算仍依赖数据量、任务和预算。

后训练将领域和effort组合成9个教师。长任务的同组轨迹全部结束才进入该组更新；全局达到一定已完成量后暂停rollout，并在下一轮优先恢复未完成轨迹。这是降低长短任务等待浪费的调度。它允许一定陈旧性，但完整目标引用其他报告，不能据此补成未经核实的PPO/GRPO公式。

第14页给学生采样token的蒸馏信号：

$$
\begin{aligned}
z_t&=\log p_{\mathrm{teacher}}(y_t\mid x,y_{<t})\\
&\quad-\log p_\theta(y_t\mid x,y_{<t}),\\
r_t&=\operatorname{clip}
\bigl(\operatorname{sg}(z_t),-R_{\max},R_{\max}\bigr).
\end{aligned}
$$

$\operatorname{sg}$让这个奖励在相应求导中保持固定，裁剪限制极端信号。领域与effort决定选哪位教师。无裁剪、特定采样与梯度约定下可以讨论KL联系，加入这套裁剪和RL目标后则应按实际定义分析，不将整套训练简单改名为“最小化一个KL”。

MTP微调为draft时，报告冻结target，只训练draft和特征融合。它最小化：

$$
L=-\log\sum_{v\in\mathcal V}\min(p(v),q(v)).
$$

这里的概率重叠是特定无损推测采样条件下的每token接受率；更高接受率不保证同比例端到端提速，draft生成、验证、KV处理和并行成本都在总时间里。公开配置MTP数为0，是另外一个需要核对的交付边界。

## 第17—25页：哪些状态需要传，哪些状态需要重算

KDA状态大小不随序列长度线性增加，但同一个头的递推仍有前后依赖。跨段并行时，一段对输入状态的作用可写成：

$$
S_{\mathrm{out}}=MS_{\mathrm{in}}+S_0.
$$

只保存从零开始得到的$S_0$不够，必须同时保留转移$M$。两段复合为$(M_2M_1,M_2S_1+S_2)$，可以按结合律组织，但一般不能交换段顺序或直接把状态相加。

前缀缓存也要保留正确语义。MLA逐token KV与KDA递归快照共用调度，只有一些hash边界真的保存了全部KDA组状态。共享前缀到2800，若共同快照在2560，需从那里继续算240个token；不能凭512的hash粒度就假设每处均有状态。已发布快照不能原地修改，继续生成需要工作副本。

专家并行中的均衡要看对象：MoonEP保证目标rank派发量的条件，不等于每个expert内部token数完全相同。附录E证明的是满足假设时冗余专家槽数量的可行性，不是网络延迟的上界。

AttnRes的历史来源、视觉编码器与激活重计算也进入系统账。视觉计算可以放进部分流水线空闲区间，仍有同步边缘；“安排了重叠”不意味着这部分计算免费。报告的沙箱累计创建次数也不是同时在线的并发峰值。

## 第26—34页：把评测和案例放回各自条件

主表默认max effort，但不同任务还有不同采样、上下文、工具和脚手架。BrowseComp的300K加压缩与1M不做上下文管理是两个设置；视觉题可能取三次均值，另一些使用pass@5。没有这些信息，只抄一列分数会失去比较意义。

同一K3在不同代码脚手架下得分不同，是系统影响的直接例子。部分基线存在回退设置、日期不同或来自外部报告，也不能看作统一环境下全部重跑。内部评测随训练失败刷新，是否完全独立未见需要额外证据。

第33页一个内核案例写283.6ms变为114.4ms。这是耗时下降约59.66%，加速倍率约2.479；对应理想吞吐提升约147.9%，三种量不应混称“提升59.7%”。它还是单个内核及指定设备的作者结果，不是本项目实测或整模型速度。

第34页的微型芯片案例属于EDA/RTL原型与模拟条件，不能当2.8T模型真实部署吞吐。成本图也依赖当时API价格、任务、effort和脚手架，不外推为训练成本或所有应用的价格优势。

可复现范围最终要落实到文件。固定参考实现说明前向结构和格式，但MoE训练分支未实现、主体要求Flash Attention，生产压缩分页缓存也没有随这个前向自动出现。配套小实验验证的是本文选出的代数、条件资源和数据流；公开权重、参考实现、完整训练过程各有不同的开放范围。

## 练习

### 1. 为什么可以把W_K吸收到查询，却不能随意把softmax移到投影前？

<details><summary>展开解答</summary>

矩阵乘法有结合律，所以$Q(CW_K)^\top=(QW_K^\top)C^\top$。softmax是非线性归一化，一般不与线性映射交换。两条路径必须先产生相同完整分数和mask，才能得到相同P。

</details>

### 2. 16步逆缩放小于e⁸⁰，能证明整个attention不会溢出吗？

<details><summary>展开解答</summary>

不能。它只限制一个因子；Q/K本身的幅度、矩阵乘法和求和、其他投影仍有各自范围。浮点端点饱和也与实数严格不等式不同。这个界支持内核设计中的局部计算条件。

</details>

### 3. 两组来源各自softmax后，直接平均输出为什么可能错误？

<details><summary>展开解答</summary>

每组独立归一化会丢失组间总指数权重。应保留最大值、移位指数和、未归一化加权和，统一最大值后重新缩放并合并。两组总权重相同只是特殊情况。

</details>

### 4. 一段KDA序列只保留从零状态算出的S₀，为何不能接上任意前文？

<details><summary>展开解答</summary>

前文状态还需要经过本段的转移M。正确结果为$MS_{\mathrm{in}}+S_0$，delta更新会改变M，不能简单加上前文状态。多段按顺序复合，结合但一般不交换。

</details>

### 5. 93个decoder层，每12层一块，为什么独立论文里的“12层”可能不是同一长度？

<details><summary>展开解答</summary>

K3配置按完整decoder层计数，每层包括attention与MLP。独立AttnRes论文的L通常把这两个子层分别计数。应先换算为同一单位；K3计算块为7个12层加1个9层，共8块，再加embedding来源。

</details>

### 6. 283.6ms变成114.4ms，耗时下降比例和速度倍率分别是多少？

<details><summary>展开解答</summary>

耗时下降为$1-114.4/283.6\approx59.66\%$；倍率为$283.6/114.4\approx2.479$。若每次工作量相同，理想吞吐增加约147.9%。这仍是特定内核的报告结果，不能替换成完整模型或其他设备结论。

</details>
