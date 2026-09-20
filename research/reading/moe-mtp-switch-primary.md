# Switch Transformers v3：逐页原文阅读

2026-09-20，阅读者 /root/read_foundations。固定arXiv2101.03961v3，2022-06-16，JMLR版40页；PDF SHA `f340f6ace31abf7d0730ef461404279f40d3c890e9cc2daeb7068b3304afdbd6`。获取和40页渲染不等于已读，manifest保持获取状态；实际范围在本文及逐页ledger更新。

## p1–8：Top1、容量、门权、辅助项

p1元信息/摘要/许可和两个官方代码入口；p2完整目录已读。主实验是T5式encoder-decoder/span corruption，不是现代decoder-only聊天预训练。p3图1两子图已看，左Test Loss与右negative log perplexity单位/方向不同，不合并成一条loss；p4构造目标是近似固定每token计算而增加稀疏参数，设备/通信成本不能消失。

p5图2与式1/2实际看。router softmax覆盖全部N专家，TopK后使用原始p_i，不是默认重新归一化。Switch k=1保留p_i，所以连续门权路径可导；argmax本身不可导，若把唯一门权变成1则不同。p6图3容量1与1.5，红虚线溢出与白色padding槽均已看。p7式3容量是tokens/experts乘capacityfactor，整数取整细节应由实现约定；overflow跳过专家计算但经残差继续，不删除token或目标。

p7–8式4–6 auxiliary=alpha*N*sum(f_i*P_i)，f是argmax指示的batch比例，P是softmax概率的batch均值；只有P提供此项普通梯度。f写在容量前argmax定义，不能暗中换成接收成功后比例。alpha=.01，曾扫.1到1e-5。均匀f/P时loss=alpha，但原文“minimized under uniform”不能在课程升级成对所有相互依赖f/P的严格全局最小证明。已用原创有理数复算反例：两行概率分别为[.260,.222,.259,.259]、[.222,.260,.259,.259]，严格最大专家分别0/1，f=[.5,.5,0,0]，P=[.241,.241,.259,.259]，EΣfP=.964<1；均匀f/P为1。这不否定该辅助项的实用作用，只反驳用此单一标量严格排序所有失衡程度。程序和真实输出为 research/moe-mtp-source-probe.py 与 research/reading/moe-mtp-source-probe.json。p8先corrupt15%tokens并以sentinel替span，score=-lnPPL（nats），与课程正NLL方向相反。

## p9–12：可复核的效率与稳定性条件

表1全部行实际读图：32 TPUv3 cores、128专家、隔一FFN换专家；Switch FLOP匹配T5Base，Top2 MoE有更多计算；capacity2时Switchquality−1.554并非优于MoE−1.547，速度/质量折衷不能逐列宣称全胜。负lnPPL门槛−1.50需超过100kstep，与固定100kquality列分开。容量缩小速度不总增（MoE2→1.25由840降790），作者明确实现影响速度。

p9–10选择性router float32，dispatch/combine转回BF16，不把FP32路由中间张量跨设备alltoall；表2 32expert早期固定step、纯BF16发散−3.780而局部FP32−1.716，1390examples/s，不是任何MoE都需要全部FP32。表3 s从1降.1，sigma=sqrt(s/fanin)，不是sigma直接除10；3seeds/3.5kstep质量均值−2.72 vs−3.60，std.01 vs.68。

p11表4全部数据读图：fine-tune expert dropout.4/其他.1，来源预训34B；GLUE85.2更好，但SuperGLUE73.0与普通dropout.1相同，不能说每列严格改善。预训练参数多可能更易在小下游过拟合。p12图4与图1重复但仍核图；223M到14.7B，2至256expert，固定近似FLOPs/step而参数增加。文中60k/450k表达顺序易混，图支持Switch约60k对T5约450k的同分数位置，7.5是步数比例不直接wall-clock倍率。

## p13–20：时间、下游、蒸馏与并行

p13图5横轴TrainingTime、32TPUv3条件，7×为到达特定质量时间，不是每步吞吐提升7×。p14图6SwitchBase对T5Large，Large3.5×每tokenFLOPs，2.5×特定同质量时间。C4已去intra-example重复，与原T5数据有变，本文各对照共享修订版本。

p15全段任务/指标/协议：预训2^20 token/batch×550k约576B；微调1Mbatch/16kstep，每200step评，报告validation峰值。GLUE与SuperGLUE按各任务token混合；ROUGE2 vsexactmatch vsaccuracy不能混为同分。p16表5实际看全部行，SwitchBase ARCchallenge32.8低于T535.5，SwitchLarge ARCeasy66低于68.8；其他显著不表示带统计检验CI。蒸馏0.25教师/0.75硬标签且非专家权重初始化，带成本条件。

p17表6读图，3.8B/223M不是表caption说的100倍；文字概括不能代替该表参数比。gain定义为学生相对dense基线弥补teacher差距比例，不是学生只保留teacher绝对成绩30%。初始化alone−1.639低于baseline−1.636。p18表7/8全部值，超大teacher进一步变好而同223Mstudent约−1.58饱和；表8 (76.6−74.6)/(81.3−74.6)≈30%。p17–19多语101语言、脚本变体107tasks，1Mstep；图7逐语言对照和图8直方均实际看，所报告5×均值/91%≥4×是同质量step比例，不是逐语言延迟。没有原图数据则不抄图读精确每语言值。

p19–20并行记号全读：本节B是batchtoken数而非序列条数；x/y[B,d],h[B,m]，两矩阵d×m/m×d，ReLU。设备数N=n*m，n数据切分/m模型切分；FFN中间维分片要求第二乘法归约，而纯DP主要梯度聚合。不要混淆专家数E与总设备数N。

上述是读到p20的检查点，后续完成范围如下。

## p21–28：设备分布与规模边界

p21图9的5种分片、上下两行已看：同色表示同权重/同数据，矩阵面积与复制不能混；专家并行和模型并行能组合。p22派发tensor[n,B/n,E,C]、input[n,B/n,d]先收成[n,E,C,d]再跨设备改分片；C在这段与附录按每组/每core解释，不能不看group就用全局B算本地容量。专家并行需要alltoall，专家内部切分还需allreduce；算量、通信、设备内存同时约束。

p23表9全读图：SwitchBase7B/124B FLOPs每seq、SwitchLarge26B/425B、XXL395B/6.3T、C1571B/890B，FFNGEGLU不包括C。C d2080与32×64=2048不等，不能按d/heads猜维度。XXL64专家/隔层，C2048专家/每层。两个大模型250k差值文字说超过.061，但C按表−1.096−(−1.147)=.051；若需要引用用表格原值，不把概述当精确算术。T5XXL较旧C4含重复，是公开对照限制。C无观察不稳而XXL仍偶发不稳，参数最多不意味着必最不稳。

p24完整下游与relatedwork：XXL仅503B训练、SQuAD89.7低于91.3、SuperGLUE87.5低于T5的89.3，知识QA改善；作者承认上游未全转成下游。p25–27 discussion/futurework/conclusion/acknowledgments完整，历史“稀疏”是权重激活，不是注意力窗口稀疏。结论稳定措辞必须连同XXL仍未解决不稳定看；新模态/异构专家为未来，不是已验证。

p27–28附录A图10与表10实际看：把Q/K/V投影也设专家时，float32固定step可能更好但速度下降，BF16发散，因此未放最终配置。表10专家FF与attention/两者的100kstep和16h两列不同，不宣称两种预算均最优。不能据此推广现代attention-MoE都发散。

## p29–35：负结果、探索和真实伪代码边界

p29–30附录B NoTokenLeftBehind重派到次高专家，图11两轮与仍可能溢出已看；作者没有得到实证收益，不能凭更少丢弃就预言质量改进。附录C四策略，表11 jitter−1.468、argmax−1.471、dropout−1.480、softmaxsample−1.570；caption写lowerbetter与箭头/全文negative-log方向相反，采用定义方向，避免照抄。

p30–31附录D两、四、八专家曲线图12已看，2expert末段仅小差距；这是该T5任务/预算证据，不是CPU tiny例能证明稀疏普遍优胜。p32附录E图13两个任务散点全部看；同上游PPL时large dense在SuperGLUE更好，TriviaQA方向可能不同；作者要求更多统计，不能一根PPL量所有能力。

p33–35附录F完整伪代码逐行读，并实际看图14/15/16：loadloss按每core组先mean token，再全mean乘E²，等于组平均的EΣfP。需要区分全局合并统计和每group统计。图15加uniform到router_logits与正文乘input jitter不同；其cumsum未写exclusive=True但比较position<C，需核实际实现。图16末einsum把tokens_per_core列为reduce_dims，而数学回收应对experts/capacity求和，不可直接复制当程序。纸面代码还有router(capacity_factor)与调用传expert_capacity的命名不齐，作为示意而非经运行验收代码。

p36–40全部参考文献条目完整读完。参考目录只用于追来源，未把T5/GShard/OutrageouslyLarge原论文或任何其他条目计作这轮阅读全文。没有读取/运行参考文献链接脚本。

## 必要官方代码核查

由论文脚注链接固定tensorflow/mesh提交 `e6798a2610a2c2f4c4cd236d8214422cb1ecc00a`，文件获取清单 `research/manifests/moe-mtp-switch-code.json`。直接阅读moe.py的380–423、476–561、1303–1442（完整_switch_gating），ops.py2767–2788完整cumsum与相邻声明；不是完整moe.py或ops.py通读。LICENSE仅获取、未采用复制内容；未运行上游。

核得：实际_switch_gating先cast input FP32，训练input_jitter调用multiplicative_jitter；softmax覆盖E，Top1后保留原概率。辅助项在容量过滤前，按group统计；num_microbatches时另缩放，不可当任意全批次统计等价。该固定版本另有可选router-zloss/其他策略，不能当2021论文必用。源码显式cumsum(exclusive=True)，而ops默认False，证实纸面漏项会导致简单照搬offbyone。容量为min(group_size,int(group_size*factor/E))再max(min_expert_capacity)，不是普适ceil。真实输出einsum显式指定返回shape[...group,d]，自然归约E与C，核实原伪代码注释不能当可执行合同。

原始importance/padding分支按其实现保留，但本轮未做该训练系统完整shape运行；Lab49自定有效token选择后分母与容量，明确不称复现整个Mesh训练器。源码时间晚于论文，不将后来加入分支追溯成原实验条件。

## 完成范围

40页全部文本含附录A–F、参考条目实际读完；原图1–16（含3份伪代码图）和表1–11均实际查看对应110dpi渲染。实际图片页为3、5、6、9、10、11、12、13、14、16、17、18、19、21、23、28、30、31、32、33、34、35，其余为纯文字页的完整提取阅读。40渲染文件全有SHA，但只把上述22图页记作已查看，不把另18纯文字渲染生成等同已看。
