# GAE 原创机制核查：预先固定输入

2026-09-20。本文件在新数值脚本运行前保存。只做标准库 Fraction 算术与完整有限枚举，不训练策略/价值模型，不采样环境，不下载模型，不将结果当作论文复现。没有随机种子：所有结果路径完整列举，无RNG。

## 1. 两步记录与片段边界

固定 reward=[1,2]，当前状态值=[3/2,1/2]，gamma=9/10。分别检查 lambda=0、4/5、1。

- 真终止：最后 next-state 即使提供名义预测4，bootstrap mask也为0。
- 采样片段截断：任务尚未终止，实际 next-state value=4，bootstrap mask为1；本片段GAE递归到此停止，尾部优势初始化0。
- 片段末位的 trace-continuation mask均为0。两种结束语义不共用同一个mask。

用向后递归、显式TD和、有限k-step混合三种算术核对。L个残差对应的有限混合末项权重为lambda^(L−1)，不能机械把无限混合前L项截掉。检查lambda=1的bootstrap回报减旧V与lambda=0的单步残差。value target若选择V_old+GAE，只是在这组选择下生成另一组标量目标，不等同优势本身，也不把它冒称论文主critic目标。

另固定拼接记录 reward=[1,2,100]，V_current=[3/2,1/2,7]，V_next=[1/2,4,0]，bootstrap=[1,1,0]，trace_continuation=[1,0,0]，gamma=9/10、lambda=4/5。第三条来自新episode。核不跨片段/episode传播优势；分别展示把截断错误当终止及把bootstrap mask当trace mask的反例，不用反例误导真实终止该bootstrap。

## 2. gamma-just 与 baseline 的区别

一个状态、两个动作A/B，概率[1/4,3/4]，Q=[4,0]。标量Bernoulli logit score为[3/4,−1/4]。

- 真状态值为按概率求和的Q。
- 换任意固定状态baseline=2，核优势条件均值改变，但score加权梯度不变。
- 改用动作baseline=[1,0]，核梯度改变。
- 在这一个样本上把baseline过拟合为实际返回值，优势恒0；说明“输出只有state参数”不自动保证它在统计上与本批采样动作独立。该示例不宣称一切critic更新顺序都会出错。

## 3. gamma 与 lambda 的两步完整分布

第0步动作A/B概率[1/4,3/4]，即刻reward为0。A后进入s_A，B后进入s_B；第1步没有待优化的动作参数，随后终止。

- s_A奖励等概率为2或6，s_B奖励等概率为−2或2；四条完整路径的概率分别1/8、1/8、3/8、3/8。
- 对每个gamma∈{1/2,9/10,1}，真V(s_A)=4、V(s_B)=0、V(s_0)=gamma×1。
- 对每个lambda∈{0,1/2,1}，核三种价值预测：exact；asymmetric-error（s0加3/10，s_A加2，s_B减1）；common-child-error（s0加3/10，两后继均加2）。终止价值始终0。
- 共3×3×3×4=108条路径算术。完整枚举score×GAE均值与方差，不用样本均值近似。

核 exact 情况下所有lambda的期望相同；asymmetric情况与自身误差公式对应，lambda=1只剩不影响score期望的当前state baseline误差；common-child-error说明错误V也可能保留正确score期望，不能把论文的“only when exact”简化成数学必要条件。exact情况下另核解析方差，对有误差的critic不预定普遍单调结论。

另设只有第1步有可优化二项动作、t0仅占位reward0，Q仍[4,0]。核无外层gamma^t的g^gamma与真正从起点计算的折扣目标梯度不同；如果使用折扣占据分布则需另说采样权重，本例不偷偷换分布。

## 4. 固定范围

至多80个断言、上述108条完全枚举路径，加两步/三步固定数组的有限求和。无自动求导、无神经网络、无训练、无bootstrap随机采样。失败原样保留，在不改这些输入/范围的前提下修正真正的算术或代码错误。首先记录本文件SHA，再运行新脚本；结果与脚本身份进入独立冻结。
