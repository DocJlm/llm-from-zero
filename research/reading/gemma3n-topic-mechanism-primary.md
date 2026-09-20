# Gemma 3n 专题补充原文阅读

维护记录，2026-09-20。本记录不修改既有 Gemma 3n 冻结研究，不把原机制论文的实验当作 Gemma 3n 消融。源 PDF 版本和 SHA 见 `gemma3n-topic-acquisition.json`；逐页文本与图存独占缓存。正文引用将从具体机制与问题出发，以下疑点仅用于防止错误，不作为教学目录。

## MatFormer：2310.07707v2

实际全文读取物理 p1–30，包括正文、附录 A–G、全部表、参考文献和 checklist。实际看 PNG p2、3、4、6、7、8、9、15、17、18、20、21、22、23、24、25、26、27、28，覆盖 Figures 1–11、Tables 1–14 和主要公式。未阅读其全部链接/源码，不冒记为代码复现。

- p1–3：弹性推理希望一份权重供多个预算使用。Figure 1 中 FFN 神经元前缀共享；Mix'n'Match 组合各层宽度。名义 g^L 配置数不等于全部组合都经过评测。文中“最优”来自启发式实验，不是所有任务的最优定理。
- p4：式 1 是普通非门控 FFN，作者把 W1、W2 都存为 [M,D]，所以输出侧仍切行；按 PyTorch 的 down weight [D,M] 则要切列。Gemma 3n 是 gate/up/down 三矩阵，不能原样只取两个矩阵。固定主实验 m=M/8、M/4、M/2、M。
- p5：v2 每个训练步随机选一个全模型宽度 i∼p，同步用于各层；默认均匀。可写期望目标 sum p_i L_i，但不能写每步计算四份 loss 再平均。深层更宽的 Mix'n'Match 是启发式，不能保证独立切出任何宽度都有质量。
- p6：baseline 是四份独立模型，各花 X tokens；DynaBERT 实验省去其原蒸馏，四个 batch 的 loss 合到一步，所以相同步数和 token 预算不是一回事。图 2 横轴 non-embedding params，不能把 850M 总参数混进去。
- p7：Table 2 的 speculative drafter S=393M 与 Table 4 的 850M 系列 S=582M 不一致，暂不采用该 drafter 参数量。表里速度是该实验而非 Gemma 3n；1.14× 等不是普遍收益。
- p8：拟合 Loss(N,D)=a(ND)^b+c，只在研究规模与 token 区间成立；baseline/MatFormer 拟合系数不同，不能说数学上相同。ViT B/16 与 L/16 对应不同预训练集。
- p9–10：检索实验固定大模型数据库 encoder，改变 query encoder；独立训练小模型表示不对齐，是其低分的重要条件。不能推广为所有小 ViT 检索无效。讨论与结论是经验结果。
- p10–14：参考文献逐项读过；有年份/编号疑点（例如 FLEXTRON 所指条目），正式稿引用准确原论文链接，不沿用不一致条目。
- p15：Table 4 把 total/non-embedding/FFN 分开；850M 的非 embedding 453M，FFN 302M，最小子模型 total582M，而非850/8。小模型的大词表占比大。Appendix A 的256 TPUv4 cores 与 B.1 的256 TPUv3 chips 不统一，不整理成单一硬件实测成本。
- p15–16：MatFormer 总计处理4X token 次数，均匀抽样时每个粒度约X；对照四份模型各X。共享前缀获得不同粒度梯度，尾部只在大粒度训练步更新。这里的“家族训练预算相同”不能写成与一份 XL 训练预算相同。
- p17：Figure 6 比较 NAS 与启发式。C.1 共享 speculative cache 的操作是 XL 验证后覆盖缓存，不说明 S 与 XL 隐状态天然相同。与 Gemma 3n 明确跨层共享 K/V 是不同机制。56:44 attention/FFN 延迟比有特定模型、序列与硬件条件。
- p18：Table 5 标头称 FFN params budget，但226M对 `[M]*16` 更接近 Table4 non-embedding227M，非FFN约75.5M；377M等也类似。不要拿该表作精确 FFN 参数核算。
- p19：NAS 的16K架构、各约200M held-out tokens、256TPUv4约2天有搜索成本。2.58×FLOPs描述是在四种粒度训练整体/单XL预算分母下，不是每个实际抽样步都消耗2.58×XL。
- p20：Table6 改抽样概率改变小/大模型取舍。偏小 p=(.44,.31,.15,.10) S损失2.963、XL2.877；均匀2.970/2.846；偏大(.17,.20,.22,.41)3.010/2.829。不能说加大最大模型概率使所有子模型更好。
- p21：Figure7 KL 较低但不为零。头嵌套图 non-embedding 横轴与 Table4计数有疑点，不采用其绝对数。Table7普通ViT预训练后才Mat微调，小模型不及Mat预训练+微调，支持“切片能力依赖训练”的解释。
- p22：Table8 同一个 encoder 同时编码 query 与库时，Mat并非各项更优，如B/16小模型77.38 vs77.46；此前固定大encoder检索条件不能省略。
- p22–24：Figures9–11 拆开粒度的缩放图。图11a/b/c标题全部L、纵轴7500–9000，而d为70–90；PNG确认，未公开原因，避免读作规范百分比。
- p25–28：Tables9–14逐项读文字并看图。有平均分不如baseline的情况，不能把“loss更低”改写成“所有任务更强”。Table13p27实体图确有重复ANLI-R3和两行Average，且loss数字与Table6略异；保留疑点，不自行选更漂亮的一行。
- p28–30：checklist明确语言模型用私有数据，视觉代码开放；没有理论证明和误差条。原文自述完整复现不代表本研究可取得全部训练配方。

对本书采用：前缀切片的形状与梯度覆盖；期望训练目标与每步实际计算区别；总参数/FFN/核心常驻口径。实验不验证训练后质量或速度。

## AltUp：2301.13310v2

实际全文读取物理 p1–19，包括正文、参考文献和补充 A–G。看 PNG p2、5、6、7、8、9、15、16、17、18、19，覆盖 Figures1–6、Tables1–8、Algorithm1/2。未运行 T5X 或读取其外链全库。

- p1–3：将表示宽度与昂贵层宽度分离，扩为K路D维，而非把每个 FFN 扩为KD。可以和MoE叠加，但本身不等同MoE。
- p4–5：Algorithm1先用固定可学习标量 p_ij 预测各路，昂贵 L 作用于原输入 active 路 x_old[j*]，然后 innovation=L(x_old[j*])-x_hat[j*]，各路加 g_i innovation。公式只在 g_active=1 时令输出 active 精确等于昂贵输出。p和g不要求非负，也不要求和为1，所以不是概率。
- p5：每层新增 K²+K 标量，但整模型还增宽 embedding；“几乎零参数”只适用于这些系数/后续 Recycled 变体。原算法默认 active 层号 mod K，另测SameUp。内存<10%只是其激活公式假设下K2结果，不是所有推理峰值保证。
- p6：Recycled 复制同一embedding K份，尾部相加回D维；与 Gemma3n 的 learned projection / RMS配幅 / mean 不同。Sequence-AltUp缩减计算的token位置，不是扩大序列，也不是Gemma3n采用的已知机制。
- p7–8：C4 span-corruption，T5 v1.1，预训500k步、微调50k步、batch256，TPUv3 8cores。87%是等质量插值/外推比较下 (dense latency−AltUp latency)/AltUp latency，不能说延迟下降87%，更不能引用作Gemma3n手机速度。
- p8：Table1 K4预训accuracy更高但微调不全更好。文字称Base K4在GLUE更好，与表84.95<85.32相反；PNG确认。结论应是超参有取舍。
- p9：Recycled速度/预训tradeoff。Table2列头写Finetune GLUE/SG，但数值59.52、76.44/84.97与Table1 SG、SQuAD相应，实体图也如此，不自行改名后混入正式指标表。可只引用pretrain与speed有明确条件的部分。
- p10：作者明确理论解释不充分，未来研究大K；并非保证宽表示有等效全宽模型表达力。
- p10–14：参考文献全文阅读，外链不记已读。
- p15–16：补充T5-small是4encoder/decoder层而非原T5的8层；Adafactor，PT无dropout，FT0.1。Table3原S训练166.1→119.4、B52.4→42.3、L17.1→14.4，并非同窄baseline零变慢。Table4是250k步、Table5是400k，不能与500k合并。
- p16–17：partial MoE有128个小专家，hidden16，top1，无load-balancing/z-loss；Table6在100k步，组合确有增益，但不是全规格MoE通用结论。
- p17–18：Table7 small的SameUp多任务优于alternating，大模型结果也非处处一致。Table7 L SQuAD87.58/94.27与Table1/8的87.81/94.29略异，勿合并。与同参数T5L+4比较，AltUp SG82.75 vs82.57、约10%更快，不是同一87%比较。
- p18：Algorithm2按stride k以floor(i/k)k的计算结果修正附近未计算token，原式向量枚举x0,x2…有笔误；仅记录，不纳入本轮实现。
- p19：Recycled依任务/模型不全更高，如small SG59.12<59.52。优势是可选效率取舍，不是免费普遍提升。

对本书采用：先两路二维手算预测/创新/校正，再讲 Gemma3n 的输入相关系数、固定active与预测active作为主干输入；保持区别明确。

## LAuReL：2411.07501v4

实际全文读取物理 p1–11，正文全部、Tables1–7、Figures1–3和全部参考文献。本版本无单独附录，p10–11为参考文献；不虚构“附录已读”。看 PNG p2–9，覆盖全部图表与关键公式。

- p1–2：一般式 αf(x_i)+g(x_i,…,x_0)，g在论文框架是可学习线性残差处理。RW给主路/残差可学习标量，实际要sigmoid/softmax等限制幅度，不应默认任意无界优化稳定。
- p2–3：LR增加低秩线性残差，2rD参数。文字写A与B^T为[D,r]且W=AB+I，但式3却BAx，维度不一致，PNG确认。教学另定义down U[r,D]、up V[D,r]，写x+V(Ux)，不照抄错序。PA可共享一个h处理前k个激活，也可式6用各自低秩对；参数2rD+k与2rkD+k对应不同分享方案。
- p3–4：ResNet ImageNet报告“一epoch”及五次trial的bestaccuracy平均，74.95→75.20只是该协议。2.6倍是新增参数4.37%/1.68%，不是全模型缩小2.6倍。无法借此说Gemma3n总参数/端侧效果。
- p4–5：1B与4B各约0.5T token，1B文本混合，4B多模态多语言。1B rank4，256TPUv5e约两周；4B rank64，1024TPUv4略超两天。论文没给足重建两模型细节，也未确认这些匿名LLM等同Gemma3n。原文说RW+LR却指式6（含PA），后又明确未给大LLM跑PA；按明示RW+LR讲。
- p5：Table2 MMLU25.72→25.89的相对提升约0.66%，印作0.06%；HellaSwag64.84→65.06约0.339%，印作0.03%。不用这些派生百分比。BookQA表引用指OpenBookQA但50.36数字/任务名不充分说明具体协议，保留原标签，不自行更名。WMT23略降、DocVQA基本中性。没有所有模型所有指标正增益。
- p6：rank16/32的ResNet结果最好，64/128稍回落，不能“rank越大必更好”。作者把原因归于优化/初始化是推测。某矩阵零初始化保证初始低秩增量零；梯度传入两个因子有先后，实验可验证。所谓column-orthogonal结构不等同列范数1；附脚注元素1/sqrt(rD)。
- p7：Table4把LR latency写O(rD²)，是非常松的上界；按两次向量矩阵乘直接计算需O(rD)，不应先显式构造D×D乘积。RW在实际处理D个数也非零操作，表O(1)含编译融合假设。把参数字节/激活/运行耗时分开。Table5小LLM C4约10Btokens、16TPUv6e，rank32、k3；各变体testloss更低，但这些单次数据不足普遍统计保证。
- p8–9：40层4.400B、41层4.560B、LAuReL40层4.404B；平均步耗1.65/1.68/1.69秒，LAuReL参数少却略慢，适合解释参数量不等于时延。表7误差条意义未清楚交代，不能补充成多种子标准误；所列显著标签是作者结论。这里4B配置有改动，与Table3不混为同一次实验。
- p9：LoRA是冻结基座微调权重增量；LAuReL在残差路径、预训练一起学，即使都有低秩矩阵也不是同一方法。PA以深度上的前激活为对象，不是token attention。
- p10–11：参考文献全文读完，USM不在本轮全文范围。未进一步扩大其他方法源码调查。

对本书采用：低秩分解的参数/计算与梯度；Gemma3n实际还对低秩输出做RMSNorm并与attention路径按sqrt2混合，与论文裸线性LR需分开。
