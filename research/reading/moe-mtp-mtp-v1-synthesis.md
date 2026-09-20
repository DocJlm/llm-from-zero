# MTP v1：公式、实现边界和实验设计依据

阅读者为协作代理 `/root/read_foundations/review_lab48`，完成日期2026-09-20。此文依据对 [arXiv:2404.19737v1](https://arxiv.org/pdf/2404.19737v1) 全29页的逐文阅读与逐页原图检查；不是父代理/根代理亲自通读的记录。逐页证据见 `moe-mtp-mtp-v1-pages.md`，文件身份见 `research/manifests/moe-mtp-mtp-v1.json`。未实施本节建议的实验，未运行上游代码或模型。

## 论文说清了什么

给定“我把钥匙放在……”这样的同一前缀，第一head学习下一个token，第二head学习相隔两位的token，直到第K个head。后几个head没有先拿到真实的第一个未来token再做预测。这种额外监督鼓励共享表示包含更远处会用的信息，但不保证每种任务都受益。

默认架构（p2、图1）是共享的因果transformer trunk、K个并列transformer层head、各head共用同一unembedding矩阵。这里的“独立”是head之间不串接；它们共享trunk和输出矩阵，训练参数与梯度并非完全互不相干。附录B的causal/anticausal串接是另做消融的变体。附录M另注明byte模型复制输出矩阵，不能把默认结构无条件推广到全部实验。

论文的公平比较通常增加K−1个head层同时从trunk删除K−1层，以保持总参数量。相同模型参数预算不等于推理时只用第一head时的有效计算量相同，也不等于“在完整原模型上免费加K−1层”。

## 主公式及明确标作教学约定的shape

论文式(1)/(2)及p2实现映射可写成：

\[
h_{b,t}=f_s(x_{b,\leq t}),\quad
z^{(k)}_{b,t}=f_{h_k}(h_{b,\leq t}),\quad
\ell^{(k)}_{b,t}=z^{(k)}_{b,t}W_U,
\]
\[
q_k(\cdot\mid x_{b,\leq t})=\operatorname{softmax}(\ell^{(k)}_{b,t}),\qquad
\mathcal L_{\rm sum}=-\sum_{b,t}\sum_{k=1}^{K}\log q_k(x_{b,t+k}\mid x_{b,\leq t}).
\]

使用完整前缀序列作为head的输入写法，是为了表明head是一个带因果attention的transformer层，不是只对单个h_t做线性变换。h_t仍可简写为含前缀信息的表示。

|对象|教学实现shape|说明|
|---|---|---|
|token序列X|[B,L]|L包含真实token和padding位置；索引从0开始|
|trunk输出H|[B,L,d]|attention只读取同一序列/文档的过去和当前位置|
|head k输出Z_k|[B,L,d]|K是预测偏移个数，与attention-head数不同|
|共享W_U|[d,V]|实际代码可能存转置矩阵；数学映射等价|
|所有logits|[B,L,K,V]|这是方便解释的完整shape；内存优化不必同时materialize|
|监督标签Y[b,t,k−1]|[B,L,K]|其值应为X[b,t+k]，不是X[b,t+k−1]|
|有效pair mask M|[B,L,K]|越界、padding或跨文档的监督项不能进入目标|

这些批量维度、padding和跨文档规则是本书拟采用的显式设计，不是声称从论文训练源码核到的细节。公开模型卡也说明可返回[B,L,K,V]，但未据此核验源码。全文未给训练切片/文档边界/损失reduction的完整代码。

### 不要给论文补上没有写的分母

p2印的是总和。实际优化时可以取总和、所有有效pair平均，或逐head平均后求和；有边界mask时它们未必只差固定常数。设计原创CPU实验时必须先确定一种主目标，再把其他reduction作为对照。例如：

\[
D=\sum_{b,t,k}M_{b,t,k},\qquad
\mathcal L_{\rm pair}=\frac{\sum_{b,t,k}M_{b,t,k}\operatorname{CE}(\ell^{(k)}_{b,t},X_{b,t+k})}{D}.
\]

若两序列真实长度6、4，K=3，允许各head使用它仍有标签的全部位置，则各head有效标签数为8、6、4，总D=18。它与每head都裁到共同长度L−K不同。`mean(各head的有效位置mean)`会给稀少远期目标更大单项权重；忽略padding之后仍用B×L×K作分母则会稀释梯度。微批量应累计numerator与有效pair count，或按各微批量count/D加权。全无有效pair的批次须明确跳过或报错，不能0/0。

EOS、文档拼接和SFT prompt mask都需要另外声明规则；本文没有足够证据规定这些官方训练细节。论文不支持把后续真实token喂给并列head当输入；整段张量可以含未来位置，但causal mask必须保证当前位置不能看见它们。

### 概率解释的边界

p2先写联合目标，然后按共享表示上的独立head拆成边缘CE之和。实际网络是确定性映射，式中P(z|x)不能照搬为要另算/采样的潜变量模型。并列预测的乘积近似不等于真实未来token在给定前缀下彼此独立，也不等于经典自回归链式分解 `q(x1|prefix)q(x2|prefix,x1)…`。

## 顺序反传可以检验什么

图2的核心是保留一次trunk forward的图，在其输出处建立可求导detach副本d；每次只计算一个head的前向/反向，累积d.grad；全部head结束后把累积梯度一次传回原trunk输出。head与共享unembedding参数的梯度也须跨head累积。

在同一输入、同一参数、同一mask、同一分母且随机操作完全一致的条件下，该方式应与一次构建所有head总loss的梯度一致。每head之间不能清共享参数梯度，也不能optimizer.step；不能把共享unembedding误改成各head独立矩阵。若使用dropout，比较时要控制或关闭随机性，否则不同抽样会混入差异。

论文O(KV+d)→O(V+d)讨论的是单位置主要logit/梯度量级；批量化为O(BLKV+BLd)→O(BLV+BLd)只是同一部分的维度展开，不是整个训练进程峰值显存公式。trunk/head激活、attention、权重/梯度、优化器、通信与实现中临时缓冲仍存在。表S5实际时间有2%–22%开销，作者解释为FSDP通信与计算重叠不佳并提出可修正；未展示修正后的零开销数字。

## 推理与加速条件

普通生成只使用第一head，按真实已生成前缀一步一步续写。K个head给出的独立未来预测可作草稿，但直接一次输出它们会改变正常自回归模型行为；精确greedy生成需要第一head在候选前缀上验证，发生分歧时舍弃分歧之后的草稿并继续。论文实现称greedy self-speculative/blockwise decoding；没有在这29页中给完整验证、cache截断或随机采样拒绝规则。

表S2的3.05×：7B code模型训练1T tokens，在4200条测试序列上以512-token前缀生成512 tokens，greedy、batch42、4head，相对同一MTP模型同batch仅使用第一head的基线。表中的3.50 tokens/forward包含verification和prediction，不能直接当成3.50/3的接受率。Wikipedia/books模型训练500B，得到2.74×/2.67×。图S10显示被测batch1–42上的相对吞吐/延迟，不包含足以还原绝对吞吐的硬件与时间记录。

表S3另测byte模型：4096条1024-byte前缀、生成1024 bytes、batch16；n=8并使用8head为6.39×。n=32可以达到10.84×，但表1质量变差，因此不能只展示速度。此加速不是CPU小实验的预期数值，也不是任意上下文/批量/设备上的保证。

## 证据与负结果应一起带入讲解

|来源|可以支持的结论|应保留的条件或反例|
|---|---|---|
|图1/3、表S7|所测较大code模型的MTP收益增加|小尺度有下降；跨尺度训练token预算也不同；bootstrap测试题区间不是训练随机种子置信区间|
|表1|7B、200B code时n=4在MBPP/HE较强|APPS最优n不同；1T下APPS各项下降，HE@1/10略降；各项用了测试温度oracle|
|图4、附录F|MTP预训练表示可供后续NTP微调获益|CodeContests是带correct/incorrect标注的Python子集，评估条件correct，并在每k上选温度oracle|
|图5/S12|标准自然语言选择题不保证改善|n=4整体退；六/七/八项数量在正文、面板、caption间不一致，图5平均具体构成未能核实|
|图6、表S8–S10|八项摘要的平均ROUGE-L上升|逐数据集微调和验证选checkpoint；WikiSummary等有下降；不是全部语种或人工质量均改善|
|图S13|200B的n=2在GSM8K部分指标更好|500B相对顺序反转、n=4持续差；8-shot、top-p0.95、温度扫描|
|图7/S14|小模型的归纳任务可受益|测试指标早停oracle；换9:1高质量数据后除极小模型外优势消失；准确率不是直接电路观测|
|图8/S15/S16|合成多项式上MTP改善同分布及部分OOD|仅F7[X]/(X^5)指定运算；OOD绝对准确率低；pause实验无法证实computation-sharing|
|表S6/S11|后加MTP及“多些空白”不是稳定捷径|Llama2继续MTP总体无稳定改善；空白字符均值效应很小且有负数|

## 理论附录实际证明到哪里

附录L.2先给真实分布的熵恒等式，再定义相对互信息：

\[
I_{p\Vert q}(X;Y)=D(p\Vert q_X\otimes q_Y)-D(p\Vert q).
\]
\[
H(p_X,q_X)+H(p_Y,q_Y)
=H(p_{X|Y},q_{X|Y})+2I_{p\Vert q}(X;Y)+H(p_{Y|X},q_{Y|X}).
\]

证明是交叉熵/对数比代数；所有量条件于同一个被省略的前缀C。q的联合、边缘与条件分布必须一致；为避免无穷减无穷，需要在p支撑上取相应q>0且量有限。相对互信息不必非负。p25证明中一处`qY|y`下标应按上下文为`qX|y`，不要让此笔误进入教学公式。

**教学判断而非论文声称的已证结论：** 两个head分别提供边缘分布，不自动提供一个与正常自回归条件都一致的联合q。若直接定义q为它们的乘积，上述相对互信息恒为0。故这个分解可解释一种直觉，不能单独证明真实head训练一定提升互信息、规划或泛化；更不能把右侧某项脱离另外两项单独看作被优化的奖励。

附录L.3的选择点计数还假定孤立的关键转移、其前后窗口均是无关紧要转移，错误分支在后续持续不同；于是n步监督有1+…+n项关联关键转移，普通转移有n项，相对项数比(n+1)/2。这个结果不等于CE值或梯度也按该比例缩放。RL价值及其方差只是定义“后果重要”的示意；没有MTP训练时外部奖励算法。把无限奖励和用于教学时应明确有限episode或可积性。L.4德语词形依赖是潜在构造顺序的例子，不是网络电路实验证据。

## 官方代码入口、版本与实际未读范围

- 官方发布入口：[facebook/multi-token-prediction](https://huggingface.co/facebook/multi-token-prediction)。公开README明确关联本论文，列4个7B code模型及Llama2 tokenizer。
- 此次公开README页显示其最近修改commit为 `6580f46982ea783120bfe10796717e5c139144b3`（短号6580f46）；[对应commit入口](https://huggingface.co/facebook/multi-token-prediction/commit/6580f46982ea783120bfe10796717e5c139144b3) 返回401。此值只标识README页显示的版本证据，不冒称整个仓库HEAD或模型代码已固定核验。
- 已实际读的技术范围：公开README的模型清单、quickstart、format段；公开llama目录的文件清单。模型卡说明`return_all_heads`决定返回[B,L,K,V]或[B,L,1,V]。
- [官方源码目录](https://huggingface.co/facebook/multi-token-prediction/tree/main/llama)公开列出`model.py`、`generation.py`、`tokenizer.py`、`__init__.py`，但页面声明文件访问需gated授权。本次没有登录、提交个人信息、接受条款或读取这些源码，没有找镜像绕过访问控制。
- 因此`Transformer.forward`、KV-cache、训练loss、self-speculative验证循环均**未读/未核**，更未运行。README形状说明不等于训练源码审计完成。
- 保存了公开arXiv版本页、公开README页、公开目录页HTML及请求URL/校验值；只保留在`.references`作证据，不放入书的实现或代码许可声明。源码/权重没有保存。

## CPU原创实验建议（尚未实施，也不是Lab49定稿）

1. **监督位置与边界。** 用完全人工token序列，真实长度6、4、K=3，列出每个(t,k)与目标t+k，共18个有效pair；包含padding、第二文档边界和短于K的序列。设计独立枚举oracle，错误对照为未平移、偏移差1、roll把末尾绕回开头和跨文档标签。目标是教索引，不报告语言能力。
2. **三种reduction的区别。** 固定小logits，比较总和、有效pair平均、逐head平均；与每head标签数8/6/4对应。可用“各有效pair的CE都相同”的手算例分离数值尺度，再用不同CE揭示head权重。微批量不等长时按有效pair数合并，不能直接平均微批量均值。
3. **共享参数与顺序反传。** 在原创小型因果trunk+并列head+共享unembedding上，用CPU float64和关闭随机操作，对比一次sum backward与图2式逐head累积：loss、trunk梯度、每head梯度、共享输出梯度均应一致。每head清梯度/只回传最后head/误复制输出矩阵作为明确错误对照。为可手算可先用线性toy head，但必须标成机制代理，与论文默认transformer head区分；不能把这种微小代理的内存计数当GPU实测曲线。
4. **同一前缀与互不一致草稿。** 设计有限词表的两步分布，展示两个边缘argmax可组合成正常自回归模型不会选的序列。若增加greedy验证演示，使用完全给定的查表模型与明确tie-break，分别覆盖首处分歧、中途分歧、全匹配及EOS；比较最终token序列与逐步greedy完全一致。只记表查询/接受数量，不声称墙钟加速，更不扩写未核的随机采样无偏性或真实cache算法。
5. **条件成立才做的计数/理论小题。** 对孤立选择点枚举n=1/2/3的关联loss项；再给相邻选择点/路径汇合的反例说明前提。相对互信息可用有理联合分布讲解边缘一致性和乘积分布时I=0；这只是数学教学，不拿它验证大模型能力。

实验范围不包含训练论文模型、复制数据、下载tokenizer/权重、请求推理API或预订GPU。先由设计审定选择其中有教学价值的部分，再创建实验；本次未创建任何lab文件或伪造运行结果。
