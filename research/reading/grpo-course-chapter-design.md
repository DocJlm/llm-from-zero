# 1106 候选教学结构：每题采一组回答——GRPO、归一化和长度

状态：**完整章节设计，不是已写正文，等待root审阅；不执行实验。** 预定id course-group-relative-policy-optimization，order1106，第十一编。正式文件名/导航与Lab编号由root确认，本文件不生成死链接。

## 前置与本章边界

依赖1102的完整轨迹score、1103的baseline/含自身均值/LOO/停止梯度、1104的old-current-reference及KL值与梯度、1105的PPO分段与旧rollout。会在正文开头用一个4回答例子重建所需直觉，不让读者先翻四章才看得懂。

1106解释如何用组内比较替代value critic、各项归一化改变了什么、DAPO/Dr.GRPO分别改变哪些旋钮。1107再详细讲验证器的正确性和投机，1108再真实训练小模型，1111再完整核RL资源。此处不抢先搭全套训练器。

核心学习助手例子：同题4份回答，1份正确、3份错误；错误中有短有长。均值1/4，正确的居中优势3/4，错误−1/4。先让读者看见“同样错、为什么每个token系数不同”，然后才命名GRPO。不会沿用“两条回答都错但仍都有负优势”的不完整开场。

## 逐节内容、推导与原证据

| 节 | 具体问题与例子 | 要展开的数学/代码含义 | 一手依据，经已有冻结研究定位 |
|---|---|---|---|
| 1 | 4份回答只得到[1,0,0,0]，没有每步价值预测，怎样比较？ | 组均值、居中差、同回答各token广播；G是每题回答数，不是token数；没有critic仍有评分成本 | DeepSeekMath v3 p13–14、Algorithm1 |
| 2 | 为什么还要除标准差？[1,0,0,0]对[1,1,0,0] | 先总体std再样本std；两者相差sqrt(G/(G−1))；epsilon放在std后；全同分为0；二值正确比例k/G解释尺度 | DeepSeekMath式3及未披露项；Dr.GRPO p5–6；固定Oat、DAPO std约定 |
| 3 | 同一批组数据，哪些东西固定？ | q、旧回答/旧logprob、R和A均固定；ratio在token上；写原始GRPO逐回答平均与KL独立项；reference不是old，外层可换reference | DeepSeekMath p13式3、p14式4/算法1；1104/1105 |
| 4 | 包含自己的平均值真是无偏baseline吗？ | 固定G条件下(G−1)/G期望因子；LOO=G/(G−1)×centered在每个G>1组内始终代数成立；变量G/筛组/clip/std后不能直接延用的是对原目标的无偏结论；不重做GAE | Dr.GRPO p13–14，独立derivation；1103 |
| 5 | 两个错答案，一长一短，到底谁被除得更多？ | 逐回答均值、全有效token均值、固定Lmax三式；用已有原理和新三分支G=4精确组比较；同batch倍数与跨batch期望分开 | Dr.GRPO p6 Listing1、独立review；DAPO p6 §3.3 |
| 6 | Dr.GRPO去掉什么，保留什么？ | 去std、去各回答动态长度分母，保留居中均值/ratio/clip；固定Lmax只是尺度；β=0是该实验配方；不是全程真实回报无偏保证 | Dr.GRPO p5–7及附录p13–14 |
| 7 | DAPO怎样放宽好回答的上升区间？ | eps_low=.2、eps_high=.28；正负分段；A正且ratio1.25时两上界不同；公开配方另含dual-clip，单独小注，不混入论文式 | DAPO会议版p4式8–10、表2p9；固定core_algos相关行 |
| 8 | 所有回答都同分，该题能用来更新吗？ | 动态采样留整个混合组；s(p)=1−p^G−(1−p)^G；条件题目分布P(q|keep)；实际批量、裁余、最多轮数/数据耗尽 | DAPO p5 §3.2、Algorithm1；固定trainer与root-review |
| 9 | token-level loss是否意味着每一步都被评分？ | 单题组token分母、跨题组token合并、microbatch加权分别算；最终奖励广播仍无逐步信用证据；EOS/PAD/提示目标掩码 | DAPO p4式8、p6式12；fixed actor/agg_loss |
| 10 | 长度上限、罚分与丢掉梯度有什么区别？ | 缩小软区6到10的合成元数据例；correctness和长度总分；同acc组reward可不同；mask后均值是否重算；正常EOS与强制截断分开 | DAPO p6式13、公开recipe README；Dr.GRPO mask代码范围 |
| 11 | 原GRPO的KL放在哪里，怎么求导？ | 引回1104：k3=ref/current−log(ref/current)−1；old抽样不自动无偏current KL；固定样本AD不同于完整KL梯度；β=0及reference生命周期 | DeepSeekMath p14、p30式20；已验grpo-primary-arithmetic-review |
| 12 | 怎样比较配方与成本？ | 把历史G/长度/reward/β/分母/clip分别列；生成数与保留数和token账；分数上涨不等于各改动贡献可相加；无critic不等于全部RL便宜 | DeepSeekMath实验设置；Dr.GRPO表6；DAPO表1/2和资源边界 |
| 13 | 有限机制实验能看见什么？ | 81有序组与15计数组独立核、解析score、4坐标差分、固定流预算；0训练；不能据此测模型质量 | 本批待审设计，不写“已通过” |
| 14 | 六题及完整解答路线 | 见后续计划；每题具体量或条件有明确核对办法 | 本书原创，不以外链代答案 |

标准差、分母、clip、动态采样会逐项引入，不先给一大张算法缩写表。论文历史成绩作为读懂实验条件的一小节，不用结果排名组织本章。作者未公开的std/epsilon和batch单位保留未知，不用本实验约定补成历史事实。

## 必须分别展示的公式

令同题G回答长度L_i（有效回答token，含实际发出的EOS），PPO单项
s_it(A)=min(ρ_it A, clip(ρ_it,1−ε_low,1+ε_high)A)。
所有回答来自old，统计量停止梯度，回答与题目抽样分布不能偷偷改为current。

1. **组统计**：
   μ=ΣR_i/G；
   σ_pop=sqrt(Σ(R_i−μ)^2/G)；
   σ_sample=sqrt(Σ(R_i−μ)^2/(G−1))。
   本书实现约定A_std=(R_i−μ)/(σ_sample+10^−6)，不是sqrt(var+epsilon)。
   A_center=R_i−μ，A_LOO=G/(G−1) A_center。后一式对每个G>1的组都是代数恒等式，即使组经过筛选也成立；它不自动证明筛选后估计对原题目分布仍无偏。
   先在epsilon=0且非同分时讲二值总体std的sqrt((1−p)/p)与−sqrt(p/(1−p))；不能声称加epsilon后仍精确相等。

2. **原始GRPO结果监督的结构**：
   E_q E_{o_1:G~old} [ (1/G) Σ_i (1/L_i) Σ_t (s_it(A_std)−β k3_it) ]。
   论文未规定本书的sample std/epsilon；该式展示其结构，不伪造实现细节。
   过程监督要另写A_it为后续步骤归一化奖励的和，不能把同一个A_i广播当通用过程奖励。

3. **Dr.GRPO的本章对照**：
   E[(1/(G Lmax)) Σ_i,t s_it(A_center)]，β=0、对称clip。
   展开“Lmax为事先固定常数”；与每条除实际L_i及随机总N不同。
   若展示不除Lmax的式子，应说两者只差固定尺度，不擅称任何优化器等价。

4. **DAPO论文单题组式**：
   在保留混合正确/错误组的采样域上，
   E[ Σ_i,t s_it(A_std) / Σ_i L_i ]，
   ε_low=.2、ε_high=.28、无reference KL项。
   外层题目及保留事件要写明。跨多题合并为全batch token mean是另一个实现约定，并非这个式子自动给定。
   固定公开配方负优势dual-clip只作为额外源代码项；不覆盖论文展示式。

5. **有限机制的比较目标**：
   未裁剪当前采样完整回答score目标 g=∇E[R]；
   含自身均值在原始iid完整序列score下为(G−1)/G g。
   实验固定旧组测度下的clip替代函数用F(θ; θ_old)命名，FD只改变θ；
   不能把它标成对随θ重新采样并重算组优势的完整期望求导。

6. **动态采样预算**：
   s(p)=1−p^G−(1−p)^G；
   P(q|keep)=P(q)s(p_q)/Σ_q' P(q')s(p_q')。
   无上限逐组理想化E[attempts]=B/s；
   本实验批量流用实际整批生成/过滤/裁余计数，不把B/s当其运行预算。

## 六题设计与答案要求

1. [1,0,0,0]：算均值、centered/pop std/sample std优势，epsilon=0与1e−6明确区分；再算全同奖励，解释仍可能有KL项。
2. G=4：展开baseline交叉项，得到3/4和LOO4/3；指出筛混合组后不能直接沿用原题目分布无偏说法。
3. 指定三分支与一组[A,B,B,C]：算三个长度分母的有效系数；按4×5存放时13个有效token、7个PAD，提示不入目标；说明全token平均在同一组是整体尺度，在跨组不必如此。
4. 固定ratio=1.25、A=+2及A=−2：分别算对称与Clip-Higher，说明负分支不变；dual-clip与它分开，零梯度平台不是硬概率上界。
5. 固定6组批流：列生成/淘汰/裁余/保留回答数与token数，max_batches=1是否够，数据耗尽与阈值停止分开；不能只报8份保留回答。
6. acc全1、长度[6,8,9,10]：算shaped reward并解释acc过滤为什么仍丢弃；说明最终分数广播不是逐token过程奖励，长度mask并非把奖励改0。这里只核统计/优势符号/mask身份，不计算mask后loss，不暗选原4条/33token或剩余3条/23token的分母。

解答要列中间步骤，不只报一个公式名。先把这份设计与fixture交root，获批才写完整章节与实现，不先放占位正式页。
