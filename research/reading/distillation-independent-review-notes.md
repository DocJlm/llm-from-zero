# 1008 蒸馏研究包：独立公式与代码审校

审校者 /root/read_foundations，2026-09-20。作者研究包保持冻结，本轮没有写课程或 Lab，没有执行上游 Trainer、模型下载、训练、API 或 GPU。采用现有 PyTorch 2.8.0+cpu / Python 3.12.10，CPU float64、单线程。

## 结论

没有发现需要推翻原温度、散度、JSD 停止梯度补充或前缀半梯度算例的错误。作者22个产物、101个获取对象的 SHA256 全部核验通过。这里只把它们记为身份核验，不据此增加内容阅读数。

后续1008设计应明确三点。它们是原研究结论的补充条件，不是要求把课程写成上游勘误清单。

1. **CE 与 forward KL 的梯度等价需要固定前缀测度。** 冻结教师参数还不够：教师在不同前缀上可以有不同熵，学生参数又改变遇到这些前缀的概率。若保留这项分布梯度，完整期望下 CE 和 KL 的梯度会不同。原 fixture 的两个后继教师分布 .9/.1 与 .1/.9 恰好熵相等，不能单凭它检查这一边界。
2. **JSD 的一阶相同不等于停止梯度没有作用。** 完整两项、完整 softmax、固定教师及正确权重下，混合分布 detach 的一阶 logits 梯度相同。但计算图的二次自动微分不同。“每次扰动都重新计算然后 detach 混合分布”与“在同一个基点固定混合分布再扰动”是不同差分问题。
3. **TRL 的 β 端点是显式分支。** 源码 β=0/1 返回非零的 forward/reverse KL；内部 0<β<1 返回未重新缩放的 JSD，靠近端点趋于0。它不是损失数值随 β 连续地插值到两个 KL。论文p3给的是除以 β 后的极限，不能把原始 JSD 极限与源码端点混成同一数值函数。

另需保留原笔记已经准确指出的温度调用、变长分母与标签边界。这里没有据这些历史调用差异判断最新 TRL 或未读 Liger 内核。

## 实际阅读身份

完整读了作者的三个论文笔记、实现笔记、交接，以及 distillation-primary-arithmetic.py、distillation-primary-jsd-detach.py、distillation-primary-source-probe.py。这些是协作研究的审读，不能算本轮又全文阅读了38页论文。首次过长的合并输出截断了 Kim/Rush 笔记，随后单独完整读取；未将被截断输出记作全文。

直接回到原始来源的范围如下。页码均指 PDF 物理页；所有 TXT 条目为该页完整文本，PNG 条目为完整页图。

| 原始材料 | 本轮直接读取 | 用途 |
|---|---|---|
| Hinton 1503.02531v1，9页 | TXT p2、p3；PNG p3 | 式1—4、同温度、软/硬目标、T² 与去均值高温条件。其余页及实验表本轮不重复阅读全文。 |
| Kim/Rush ACL D16-1139，11页 | plain.txt p3、p4；PNG p3、p4 | 印刷1319—1320，图1、固定前缀 Word-KD、完整序列 CE、众数替代与 beam 第二层近似，脚注5真采样备选。 |
| GKD 2306.13649v3，18页 | TXT p3、p4、p5；PNG p3、p4 | 式1—5、算法1、每序列长度平均、明确停止采样分布梯度、SFT 起点和奖励梯度支路；本轮不重复其余图表实验。 |
| TRL gkd_trainer.py | 71—439行 | 初始化/温度传递、普通与融合 loss、生成标签与两段 if；1—70行本轮未读。 |
| TRL gkd_config.py | 1—112行全文 | 默认 temperature=.9、λ=.5、β=.5、seq_kd 与取值检查。 |
| TRL utils.py | 78—174行 | 完整 DataCollatorForChatML；不把1992行其余部分记作已读。 |

代码固定提交为 9000c02b494388d9028bfcc94f1aa7962803a104（作者锁定的 TRL v0.24.0）。没有导入这些源文件或执行其方法；新 PyTorch 脚本独立按公式表达。未重新核查远端最新版本，也没有扩展现代博客来源。冻结 JSON 给出本轮实际采用文件的 SHA 与行/页范围。

三个 PDF 身份分别为：Hinton 74e6689115c539db499f9d6153edecb364059926fd45402454f8210442444c5a；Kim/Rush 026fe1dfd254388a4fcf8113a5c0c15ff58bdaa0b0507c55184877fdd33226a8；GKD a81c71fa0cd15506642092790d854347f030c29ee1d6aa643b55aa51348e6869。本轮使用既有渲染，没有重写来源。

## T² 软交叉熵：精确梯度与高温近似

在一个固定前缀上，教师 logits 为 \(v\)，学生为 \(z\)，温度 \(T>0\)：

\[
p=\operatorname{softmax}(v/T),\qquad q=\operatorname{softmax}(z/T).
\]

教师固定时，

\[
\nabla_z\left[-T^2\sum_i p_i\log q_i\right]=T(q-p).
\]

Hinton p3式2给出未乘T²的精确梯度 \((q-p)/T\)；式3—4才引入高温和逐样本师生 logits 分别去均值。其极限是

\[
\frac{(z-\overline z)-(v-\overline v)}{V},
\]

不是无条件的 \((z-v)/V\)，也不是所有温度下梯度保持完全相同。该页另明确硬标签支路 T=1。

本轮直接从 torch 的 CE 标量求导，复核原三类四温度共12个坐标；另选四类两温度8个坐标。全部20坐标与精确公式吻合。对 T≤2.5 的14个坐标另做中心差分；最大误差2.2921309295e−10，低于预先规定的2e−8。

每个温度也分别构造 forward KL 标量求导：固定前缀下两梯度相同，数值差恰为 \(T^2H(p)\)。CE 用 log-softmax 加权，KL 另构造教师 logp 与学生 logq 之差，没有只调用作者的解析梯度 helper。

## JSD：哪一阶相同，哪种差分不同

GKD p3式1定义

\[
m=\beta p+(1-\beta)q,\quad
D=\beta\operatorname{KL}(p\|m)+(1-\beta)\operatorname{KL}(q\|m).
\]

在正概率下把 \(q\) 的各坐标暂当独立变量，完整微分给出

\[
\frac{\partial D}{\partial q_i}=(1-\beta)\log(q_i/m_i).
\]

若在计算图中把 \(m\) 停梯度，这个坐标导数增加同一常数 \(1-\beta\)。设 \(J=\partial q/\partial z\)，完整 softmax 满足 \(J^\top{\bf1}=0\)，所以 logits 一阶梯度相同。若词表被截掉、权重不完整、只保留一项或归一化改变，不能照搬这个抵消结论。

用 PyTorch 直接对两个完整标量图求一阶导数及 Hessian，本轮核了原三类 β=.5/T=1 和新四类 β=.3/T=1.7。温度已经进入 \(J\)。二阶自动微分结果满足

\[
H_{\rm full}-H_{\rm stop}
=-(1-\beta)^2J^\top\operatorname{diag}(1/m)J.
\]

原三类例的一阶梯度均约为 [−.09588534519,.00515974817,.09072559702]；二阶差的最后一个对角元素是−.08013888889。这不是舍入误差。与作者已有9格 Hessian 差分表相比，最大差3.8658e−11；新旧两例的公式与自动微分差在机器精度范围。

这里有一个容易出现“看起来矛盾”的地方：detach 不改前向值，而且重新计算每个 z 点时，一阶 logits 梯度也处处与完整图相同。因此，**每次扰动 z 都重新计算 m 然后 detach，对得到的一阶梯度数值做差分，会得到完整图的 Hessian**。相反，若固定基点 \(m_0\)，对局部代理标量

\[
\beta\operatorname{KL}(p\|m_0)+(1-\beta)\operatorname{KL}(q(z)\|m_0)
\]

差分，才得到本步 stopped 图的二阶自动微分结果。本轮分别实现了两种差分，均吻合相应结果。不能说同一个普通数值函数有两个数学 Hessian；差别来自计算图中指定的停止求导规则。

原研究补充脚本正是固定基点混合分布做第二种差分，结果没有错。1008若只教一阶训练，可以把这一项作为深入说明；不要简单写成“detach m 一定使一阶梯度错误”。

## 学生前缀：半梯度与完整期望梯度

GKD p4式4后明确不反传学生采样分布。算法1第10行只对已取得的样本内散度求导；p3式2还先除每条序列长度。若数学上写

\[
J(\theta)=\sum_y Q_\theta(y)d_\theta(y),
\]

完整导数是

\[
\nabla J=
\underbrace{\sum_y Q_\theta(y)\nabla d_\theta(y)}_{\text{固定采样测度的半梯度}}
+\underbrace{\sum_y Q_\theta(y)d_\theta(y)\nabla\log Q_\theta(y)}_{\text{分布变化项}}.
\]

教师不反传、学生的离散样本不反传，与对 \(Q_\theta\) 的完整期望求导是不同陈述。枚举所有轨迹能消除采样噪声，但不能自动把省略的第二项变回来。

原两步树复算：学生根 A 概率 .25、两个后继 A 概率 .8；教师分别 .6/.9/.1。仅看原设计的根 logit，KL 半梯度−.175、分布项−.103972077084、完整梯度−.278972077084，与作者纯标准库结果一致。

本轮还让两个后继 logits 成为独立诊断变量，检查整个三参数梯度；这不修改原设计只训练根 logit 的含义。四条轨迹完整枚举、每条两目标均值，没有 EOS/PAD、变长长度或模型质量含义。

### 为什么本例还需要一棵教师熵不等的树

固定前缀 s 上

\[
\mathrm{CE}(p_s,q_{\theta,s})
=\operatorname{KL}(p_s\|q_{\theta,s})+H(p_s).
\]

教师熵不依赖学生参数，但前缀的出现频率可能依赖。因此，在学生轨迹期望下，完整 CE 与 KL 的差为

\[
\nabla_\theta\mathbb E_{y\sim Q_\theta}[\overline H_T(y)]
=\mathbb E_{Q_\theta}[\overline H_T(y)\nabla_\theta\log Q_\theta(y)],
\]

其中 \(\overline H_T(y)\) 是该轨迹上教师各条件熵的平均。固定测度的半梯度仍相同。

新树学生三个 A 概率为 [.35,.65,.45]，教师为 [.55,.8,.3]。后继教师熵分别为 .50040242354 与 .61086430205，不再相等。四条轨迹质量为 [.2275,.1225,.2925,.3575]：

| 量 | 根 logit 分量 | A 后分量 | B 后分量 |
|---|---:|---:|---:|
| KL 半梯度 | −.10000000000 | −.02625 | .04875 |
| CE 半梯度 | −.10000000000 | −.02625 | .04875 |
| KL 完整梯度 | −.09920210894 | −.02625 | .04875 |
| CE 完整梯度 | −.11176714762 | −.02625 | .04875 |
| 两完整梯度的差 | −.01256503868 | 0 | 0 |

差额也可直接手算：若根概率为 \(a=.35\)，则根分量为

\[
\tfrac12a(1-a)[H(.8,.2)-H(.3,.7)]
=-.01256503868.
\]

本轮分别从完整 torch 标量、固定质量的代理标量、逐轨迹 score-function 求和和中心差分核对。旧例的 .9/.1 与 .1/.9 后继熵相同，恰好让这个差额为0；这不是“on-policy 下教师熵总能丢”的证据。

## TRL 对照：哪些调用事实已经确认

原始链接均固定到同一提交，例如 [gkd_trainer.py](https://github.com/huggingface/trl/blob/9000c02b494388d9028bfcc94f1aa7962803a104/trl/trainer/gkd_trainer.py)、[gkd_config.py](https://github.com/huggingface/trl/blob/9000c02b494388d9028bfcc94f1aa7962803a104/trl/trainer/gkd_config.py)、[utils.py](https://github.com/huggingface/trl/blob/9000c02b494388d9028bfcc94f1aa7962803a104/trl/trainer/utils.py)。只记录所读历史源码，不称为原论文完整复现。

| 对应行 | 本轮核对及设计影响 |
|---|---|
| trainer224—277 | 两份 logits 除 temperature，log-softmax；0/1为 forward/reverse KL，内部 β 为完整两项 JSD；mixture 未 detach，没有 T²。PyTorch KL 形参顺序与数学方向相反的解释正确。 |
| trainer279—292 | labels 只提供不等于−100的位置掩码，不读其实际类别值。有 labels 的 batchmean 除有效 token 总数；空目标会0/0。源码 mean 还平均词表元素。 |
| trainer368—380；config32—39、57—75 | 普通 compute_loss 使用全局 prompt 宽度裁剪，只传 beta，helper默认T=1；temperature配置文档写采样温度。 |
| trainer148—156、205—212 | 融合构造传 args.temperature，采样也传它；不能据两条调用断言两分支目标等价，更不能猜未读内核如何反传教师 head。 |
| utils104—153、155—166 | 每行先确定回答标签，再分别左补齐完整序列和prompt；两种宽度不是每行同一个回答起点。原 prompt4+answer4、prompt7+answer1 例的全局 crop 确实会从[4,1]剩[1,1]，是具体可实现形状。 |
| trainer329—349、399—407 | 生成 labels 克隆整个序列，只按PAD ID遮罩；普通分支再crop，融合调用传全局shift后的mask。原提示目标进入融合调用的反例正确，但没有核其内核。PAD=EOS会遮掉真实EOS这一风险也成立。 |
| trainer421—436 | seq_kd 与学生采样是两个独立 if；seq_kd 调教师采样后仍进入 token 散度，并非 Kim/Rush 的 beam众数硬NLL。 |

原 source-probe 中 AST“不存在 Pow 节点”单独不足以证明任意实现无T²（乘法也能写平方），但本轮直接读完整 helper 的算式，确认这里确实没有该乘子；这不构成原结论错误。

本轮新增 B2×L3×V4 的有效目标矩阵：长度1/3，token均值 .64879941353，逐序列均值 .79875012490。前者 logits 梯度为有效位置的 (q−p)/4，忽略位置为0。GKD论文式2加算法1的平均对应后者口径，TRL helper对应前者；采用哪一种都必须写进1008的目标与微批累计分母。原创包装显式拒绝空目标，不能从该包装通过推断历史 helper 也处理了空批。

## 检查结果与机械修补

新脚本为 research/distillation-independent-review-check.py，没有导入作者函数。当前结果 research/reading/distillation-independent-review-results-final.json：

- 89个有命名的分项断言全部通过，不把断言数说成训练实验数。
- 温度20个解析坐标，其中14个另做差分；原五种散度共15个 logits 梯度核对。
- 两个 JSD 例共25个 Hessian 元素，分别比较完整图、stopped图、公式及两种差分语义。
- 两棵两步树的 KL/CE、完整/半梯度均核三个坐标；与原 fixture 只比较其原先规定的根分量。
- 最大记录误差为2.2921309295e−10，来自新增T=2.5的CE标量中心差分。其他误差逐项保留。

首次运行同样89项通过，但把带梯度的误差张量直接转浮点数触发 PyTorch 警告。只在诊断输出处补了显式 detach；旧源码 distillation-independent-review-check-initial.py 和旧结果保留。去除脚本身份后新旧完整 JSON 完全相同，不存在参数/样本调优。

distillation-independent-review-protocol.py/json 另确认：默认不写文件；从不同工作目录运行得到完全相同 JSON；已有输出拒绝覆盖且SHA不变。所有临时路径局限本审校前缀目录；作者来源、产物与其他包未改。

复核命令：.venv/Scripts/python.exe -B -X utf8 research/distillation-independent-review-check.py。需要另存结果时给尚不存在的 --output。旧协议 JSON 和 freeze 也拒绝覆盖，不能将重复运行覆盖成新的历史。没有新增网页验收、训练轨迹、教师能力评测或模型效率结论。
