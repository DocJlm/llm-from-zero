# 1212 / TS-F：两份逻辑布局实验设计

状态：设计候选，2026-09-21，尚未实现/执行，需root接收后另行分配实现。固定输入为同前缀design.json；不改课程/labs。本研究只占TS-F的“矩阵TP”和“上下文信息交换”两份fixture，不占状态分片和专家派发，不新建大型分布式模型。

## 要回答的两个问题

1. 两层MLP的参数切片何时拼接、何时求和？加入SP之后，参数不变，为何输入/输出激活和复制bias梯度的所有者变了？
2. 把一条序列分给两位query owner，怎样保留原注意力函数？哪些KV梯度来自远端query，最后交还给谁？

参照与候选全部在单进程CPU中做数值机制说明，不启动rank/worker/backend。这不是Megatron、TE、NCCL或Gloo实跑，不能报多卡峰值/吞吐。此次研究阶段0Torch导入、0F/B、0exp、0通信；以下数字都是未来预算。

## 一、MLP：同一输入/权重，完整、TP、TP+SP三条路径

固定4个token，输入宽2，中间宽4，输出宽2。一个逻辑网络：

\[
U=XA+a,\quad H=\operatorname{GELU}(U),\quad Z=HB+c,
\qquad L=\frac14\sum_{i,j}G_{ij}Z_{ij}.
\]

a/c按token行广播。JSON里的upstream_numerator是G，真正dZ=G/4；不再隐式mean一次。固定精确GELU为u·[1+erf(u/√2)]/2，不用tanh近似；解析导数为[1+erf(u/√2)]/2+u·exp(−u²/2)/√(2π)。全部float64，结果比较atol=1e−12、rtol=1e−10，不看结果调容差/输入。

A `[2,4]`、a `[4]`、B `[4,2]`、c `[2]`，共22个逻辑参数；另检查X的8个梯度，共每路径30个导数坐标。参数全部明确给定，无随机初始化。两rank各持A的2列、a的2项、B的2行；c复制。物理上两片参数合计24个数，其中2个c逻辑参数各有两副本，不能误数成24个独立参数。

- **完整参照：1F+1B。** 未来用PyTorch float64 dense matmul/gelu(approximate='none')，一份全量标量L，一次autograd。记录完整U/H/Z/L与X/A/a/B/c梯度。不调用候选的矩阵/导数函数。
- **TP候选：1F+1B。** 原创标准库标量循环实现各片局部U/H、局部Z贡献，SUM后只加一份c。反向从同一个G/4分发，按笔记解析式算各参数片梯度，SUM各片dX；完整输出复制只是一份逻辑输出的两个布局视图，不能把两个相同L相加。记录每片贡献及合并值。
- **TP+SP候选：1F+1B。** 相同fixture、同参数切片，进入MLP的X行先由rank0持[0,1]、rank1持[2,3]；显式记录AG后的完整X和owner顺序，再算各自特征片。行并行部分和经RS，rank0/1只持各自两行Z，之后各加c。标量损失是两组本地行贡献之和（各自仍除全局4），不是两组local mean再相加。反向把两组G/4行AG，再算片内梯度；对dX贡献SUM后沿token分回owner。输出bias各收到本地行的贡献，SUM得到完整dc。

三条路径仅是同一个fixture的三种布局，不创建三份新数据。TP/SP候选可共用低层标量matmul/GeLU，但高层布局及梯度归属分别明确；独立参照来自dense/autograd，不是同一解析函数换名字。

事前手算可以确定SP的dc：rank0为[0.3125,0.125]，rank1为[−0.125,0.0625]，SUM为[0.1875,0.1875]。这些是G/4的行和，不是训练结果。若误取AVG会少一半；只检查现有partial的关系，不新增一次错误网络运行。未加入LayerNorm/dropout，不能宣称验证了它们的完整SP/RNG行为。

必要检查按有意义的对象合并，不每个实现语句单设测试：完整输出/目标一致；全部30梯度对应；全局参数坐标无漏/重叠且复制c一致；TP输出bias只加一次；SP输入/输出/梯度owner行顺序正确；SP bias partial与SUM手算一致。保存全部数组供独立审读，不只留max-error。

## 二、上下文attention：同一条因果序列的两位owner

固定4token、单头、Q/K宽2、V宽2；Q/K/V均为JSON给定输入，不另建投影权重。CP=2，rank0拥有global位置[0,1]，rank1拥有[2,3]。无PAD、无空行、无多文档、无RoPE/dropout，因果含自身。

\[
P=\operatorname{softmax}(QK^T/\sqrt2+M),\quad O=PV,
\quad L=\tfrac14\sum_{i,j}G_{ij}O_{ij}.
\]

M由全局位置k≤q定义；10个合法query-key位置，每行至少一个，不借此重做Lab70空行策略。Q/K/V共24个输入导数坐标，模型可训练参数数为0；这是attention运算，不是训练了一个语言模型。

- **完整参照：1F+1B。** PyTorch float64 dense causal attention，单个L、一次autograd。保存S的有限未mask值、mask、P、O、L及24个输入梯度。不将−∞写进严格JSON，可将mask与有限raw score分开保存。
- **CP逻辑候选：1F+1B。** 标准库按本地Q行工作，将两个owner的KV按全局顺序逻辑AG（本设计没有真的发送消息）；对每行合法key做max平移softmax。拼本地O行与参照比。反向使用已保存P/V/Q/K和上游G/4，算各query owner的dQ、全局坐标partial dK/dV。各owner对同一KV位置的贡献SUM，再按原KV owner拆回；保存两个partial以及SUM/归还结果。

检查完整P/O/L、全部24输入梯度、global mask/行顺序、dQ独有而dK/dV跨owner汇总的关系。另只读已有P，记录rank1的query对rank0合法key有正概率质量；这直接表明丢掉远端KV会改函数，不另外跑“各段独立attention”第三条路径，也不复刻在线softmax/差分套件。

此候选把完整KV临时拼好便于看见依赖，**不是内存优化ring实现**。不会从其Python列表/张量大小推断真实CP峰值；参数梯度在CP方向的DP+CP归约用研究笔记公式/组表讲清，此QKV输入fixture只核KV激活梯度，不伪装已检验所有模型参数同步。

## 三、一次预算与独立性

| 内容 | 参照F/B | 候选F/B | 小计 |
| --- | --- | --- | --- |
| MLP完整/TP/TP+SP | 1/1 | 2/2 | 3F+3B |
| 完整/CP attention | 1/1 | 1/1 | 2F+2B |
| 合计 | 2/2 | 3/3 | **5F+5B** |

“1F”指在一条已列路径上、用完整fixture求一次输出，不把两块局部算子隐去：报告同时列MLP两rank局部块、attention两query owner；“1B”指对应一次完整解析或autograd反向。PyTorch autograd实际调用为2；另外3次是标准库解析反向。0SGD/Adam、0随机数、0差分坐标、0通信进程。没有预热、扫描、重复计时或GPU层执行。

8rank TP2CP2DP2组表只是纸面布局，不是第三个fixture/8rank运行。独立性来自dense/autograd对照标量解析和显式owner流程，不能仅用AST有函数名或两份复制公式声称独立验证。本研究未执行任一路，未预填成功阈值判断。

## 四、保存和复核的最小合同

实现另批确定代码路径并固定身份，本设计不占新Lab编号。一次正式运行应先拒绝已存在的结果目录，复制设计输入原字节，并保存执行源码/合同的SHA、Python与Torch完整版本、dtype/容差/形状/目标、路径计数和实际状态。

每完成一条路径立即保留它的数组和计数，再进入下一条；失败保留已经完成的内容及失败位置/traceback，不把未执行项记0或把部分完成标全通过。文件系统自身写入失败/进程硬终止不能承诺恢复所有内存中间量。输入和计数检查不用依赖可被-O移除的assert；CLI/verify应有明确非assert guard或普通异常。

验证入口仅使用标准库，读取源码/fixture字节核身份和已保存结果关系，明确**0F/0B、不重放候选或参照、不导入报告目录源码/Torch**。它不是数学重新执行，独立结果审读也按保存数组算术关系报告。可在另一cwd进行一次只读验证，预算与实际调用另记；不重复优化（本设计本就0update），不加故障矩阵。

尚无结果包、可运行CLI或实际误差。设计获批后再实现，若机制检查暴露真实错误，保留首次失败并解释修补，不换seed/数据/目标追求通过。

## 五、交给课程的范围

这些结果将来可以支持“布局与目标/梯度在固定小例中对应”，不能证明性能、通信重叠、内存峰值、混合精度、任意shape/任意mask、TE/Megatron兼容或分布式容错。真实GPU/多进程若确有必要，另选一种明确框架和一份配置、补版本与全局目标合同；本轮不授权实际执行，也不平行设计多个框架benchmark。
