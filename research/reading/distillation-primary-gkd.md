# GKD：On-Policy Distillation of Language Models 全文研究

正确ID为 `2306.13649`，本轮实际核arXiv提交历史，最新为v3（2024-01-17），不是2310.13382。固定 `2306.13649v3`，18页，SHA256 `a81c71fa0cd15506642092790d854347f030c29ee1d6aa643b55aa51348e6869`。已读全部18页TXT（正文、附录、4-shot示例、书目），完整看PNG p1/3/4/5/6/7/8/9/14/15/16/17/18。覆盖全部16个编号图、4张表、算法1与关键公式。没有原始模型运行。

## 逐页台账

| 页 | 实际范围与观察 |
|---|---|
| 1 | TXT全文+PNG。图1三任务、三学生规模；XSum/GSM8K用greedy，WMT用beam，GKD的divergence也按任务不同。相对gain倍率不是相对teacher能力或原分数倍率。 |
| 2 | TXT全文。固定数据前缀与学生生成前缀的分布差异，容量有限时散度选择影响分配。2.1×/1.7×/1.9×是相对学生初始点的提升与基线KD提升之比，并非原指标翻倍。 |
| 3 | TXT全文+PNG。词表V、token条件概率、学生训练温度1；式1广义JSD，端点需除β或1−β才趋近KL。式2每序列先除L_y，式3固定数据教师分布KD。前向/反向方向按明确KL参数定义，不能只凭名称。 |
| 4 | TXT全文+PNG。算法1按每batch抽一次u与λ选择学生生成或固定样本；式4及boxed混合目标明确不反传采样分布。学生从能生成合适内容的SFT初始化开始，不是随机初始化语言模型直接用on-policy。 |
| 5 | TXT全文+PNG。reverse KL趋向高教师概率模式可能减少多样性，这是容量限制下的取舍，不是可靠性保证。式5 reward策略梯度支路与停梯度distillation支路不同。实验T5 small77M/base250M/large800M、XL约3B；这是相应T5变体计数，非全部同名T5的唯一参数表。 |
| 6 | TXT全文+PNG，图2/3/4。XSum用validation ROUGE-2；学生温度采样与greedy应分开。图3 1k/10k/50k/all只改变后续蒸馏数据，老师与初始学生的SFT并非因此只见5%。Self-BLEU越高越相似，不要把高Self-BLEU解释为多样性更高。 |
| 7 | TXT全文+PNG，图5/6。RLAIF用T5-XXL NLI分类器的蕴含分数作reward；纵轴“事实一致性”是该代理评测而非人工真值率。增大α提高ROUGE但该奖励改善减少。WMT图6以各原student BLEU为基准的差值、3种seed平均。 |
| 8 | TXT全文+PNG，图7/8/9。GSM8K四个CoT示例，外部计算器处理最终答案；PaLM参考线注明无计算器，不应写成完全相同协议排名。先在约5.3k教师CoT上SFT10k步，再做KD；不是仅靠无标签prompt学会推理。 |
| 9 | TXT全文+PNG，图10。FLAN2021 5.36m/62任务，50k步；MMLU57任务、BBH23任务逐任务等权均值，评测任务从蒸馏数据留出。caption写T5-large，但图标题/主文setup/eval写Base，不能不加说明把caption的初始数值绑定到确定型号。 |
| 10 | TXT全文。相关工作明确区别MiniLLM的sequence-level reverse KL策略梯度和GKD固定轨迹token散度梯度；不是所有on-policy蒸馏同一个目标。推测解码应用只读到引用，不记所引论文全文。 |
| 11 | TXT参考文献全文；包括Hinton、MiniLLM等入口，未据此扩大已读范围。 |
| 12 | TXT参考文献全文；KL原创笔记入口、Kim/Rush、DAgger等书目记录，未计作全文阅读。 |
| 13 | TXT参考文献全文；DistillSpec、online speculative decoding等为后续入口，未通读。 |
| 14 | TXT全文+PNG，图A.11。self-distillation的同大小不等于同检查点：老师是GSM8K-SFT FLAN-T5-large，学生未做该SFT；原起点14.4、老师20.5，图中学生可超老师。A.2列LM-adapted T5v1.1先额外100k LM步，再各任务SFT；Adafactor。GSM8K学生采样相对固定输出的开销1.8/2/2.2倍，不是总体训练速度固定比。 |
| 15 | TXT全文+PNG，表A1/A2。XSum lr sweep、teacher温度按评测条件不同；GSM8K固定teacherT0.1，40k步、batch32、dropout.05、输出320，3seed末检查点平均。 |
| 16 | TXT全文+PNG，图A.12/A.13。所有3×5热图格与标题已看；A.12是采样评测且teacherT.1，A.13 greedy且师生T1。A.12细格显示最优散度并非每种大小都reverse/.9，不能照caption概括为无例外规律。底部4-shot第一题开始。 |
| 17 | TXT全文+PNG，图A.14/A.15、4-shot剩余题全文。A.14右图标题Large、caption写Base且起点20.5；保留该冲突，避免给具体学生类型的复现保证。A.15的53%/162%是BLEU改善量的相对比较，不是绝对BLEU增幅。 |
| 18 | TXT全文+PNG，表A3/A4、图A.16。WMT100k步、80/80长度、teacherT1；FLAN50k步、batch128、2048/256长度。A.16三组混合分布对受限单高斯，说明容量不匹配下mode-covering与mode-seeking；不表示KL在任意模型空间有两种不同全局最优。 |

## 图表和协议核对

| 图/表 | 核实的比较与使用边界 |
|---|---|
| Fig1 | XSum/WMT/GSM8K三个任务三学生；teacher水平线；γ/beam与D按任务切换，不能算一个统一模型通用能力表。 |
| Fig2 | XL→large XSum，采样与greedy两栏，JSD(.9)与forward等基线；同图两栏有不同teacher温度条件（回A.3）。 |
| Fig3 | XL→small、采样γ1，数据分数0.5/5/25/100%；10k on-policy可高于某些full-data基线，是这套预训练/SFT之后的蒸馏数据对照。 |
| Fig4 | x为Self-BLEU，y为ROUGE-2，颜色γ=.1/.3/.5/1，标记散度；取样温度本身影响质量/多样性。 |
| Fig5 | α=.05/.1/.25/.5，trade-off相对初始T5-base；RL-only近似RLEF*与teacher星形。不得将NLI蕴含分数称作验证器确认的客观事实正确率。 |
| Fig6 | WMT small/base三种λ、五种D热图，格子是BLEU绝对增量。例如smallλ1：.55/.85/.77/.79/.46；baseλ1：.55/.71/.58/.58/.47。teacher28、起点25.58/26.98，3seed平均。 |
| Fig7 | GSM8K XL→base，λ1的五散度提升8.8/7.6/7/6.7/8；这些是准确率点数，不是倍率。caption起点10.16、teacher27.9。 |
| Fig8 | small，λ0/.125/.25/.5/.75/.875/1；曲线并非从0开始处处单调，作者说超过25%以后改善。 |
| Fig9 | 三学生大小，greedy+calculator；参考davinci002与PaLM条件不同，不做等条件胜负判断。 |
| Fig10 | Base标题对MMLU/BBH，unweighted任务均值；reverse on-policy改善约2/1百分点；caption Large与main Base冲突已记录。SeqKD因代价未跑，不填不存在的结果。 |
| FigA11 | 同架构同大小但不同SFT阶段的teacher/student；self-distillation也可提高学生，非自己输出任意训练必定更好。 |
| FigA12/A13 | 3大小各3λ×5D，采样/greedy不同条件；报告具体格或有条件趋势，不复述绝对“最优”口号。 |
| FigA14 | small/右图Large标题，caption Base冲突；4shot、calculator、3seed；只把它用于λ与D机制对照，不据冲突标签推导硬件需求。 |
| FigA15 | small/base WMT，GKD λ1/JSD.1对ImitKD与f-distill，增益柱状图。 |
| FigA16 | P混合、Q受限单高斯；reverse集中某一mode、forward覆盖，两者若Q能表示P全局最优都可为P。 |
| TableA1 | XSum40k步、batch32、dropout0、默认lr3e-4、2k warmup、30k—40k linear cooldown、input1024/output64、validation；small通常lr1e-3，reverse用3e-4。 |
| TableA2 | GSM8K40k、batch32、dropout.05、lr3e-4、2k warmup/末10k cooldown、512/320、teacherT.1、greedy、test。 |
| TableA3 | WMT100k、batch32、dropout0、5k warmup、lr3e-4、80/80、teacherT1、beam、validation；task`wmt_t2t_ende_v003`。 |
| TableA4 | FLAN2021 50k、batch128、dropout0、无warmup、lr1e-4、2048/256、teacherT1、greedy。 |

## 必须从头解释的数学

教师P固定、学生Qθ、同一前缀s、同一词表事件i。forward KL为ΣP_i log(P_i/Q_i)，对学生logit梯度Q−P；reverse为ΣQ_i log(Q_i/P_i)，梯度第i项Q_i[log(Q_i/P_i)−KL(Q||P)]（温度1）。不能拿库函数形参名推断数学方向。

设m=βP+(1−β)Q，JSDβ=βKL(P||m)+(1−β)KL(Q||m)。原始JSD在β→0、1时都趋零；JSDβ/β→forward、JSDβ/(1−β)→reverse才是相应非零极限。对学生概率的导数是(1−β)log(Q_i/m_i)，再经softmaxJacobian。m依赖Q，推导不能直接漏掉它；但完整化简后有一个容易忽略的特例：若两项KL与权重完整保留，Q由完整softmax产生，则把m停梯度会给概率坐标导数多加同一常数(1−β)，经过softmax Jacobian恰好消去，所以学生一阶logit梯度仍相同。不能将这点推广为概率坐标导数或二阶导数也相同；改变目标、只保留部分词表或改变归一化，也需重新推导。所选TRL实现保留m的梯度；研究补充算例独立核对上述一阶相同与二阶不同。

固定输入x，轨迹y来自学生，单条散度dθ(y)按有效生成长度平均。完整数学目标J(θ)=Σ_y Qθ(y|x)dθ(y)的梯度为E_Q[∇dθ(y)]+E_Q[dθ(y)∇logQθ(y|x)]。GKD算法保留第一项，明确不传采样分布；它是固定本批轨迹时的半梯度更新，不是让离散采样神奇可微。即使本步枚举全部轨迹、没有抽样噪声，两种导数也仍不同。研究小算例已独立核完整期望与冻结采样权重两种有限差分。

完整forward **序列**KL的链式展开在教师前缀分布下求token forward KL；完整reverse序列KL在学生前缀分布下求token reverse KL。前缀加权和反向传播都要匹配，不能只因选了reverse token KL就声称程序正在对完整序列KL求导。可变长度时GKD每条除L_y，还额外改变了长度权重。

教师在学生前缀上提供的是下一token分布；已经走错的字符串不会倒流改写。教师也可能在离分布前缀上表现不可靠，学生自己的错误会改变后续监督所在的状态。on-policy能减小某类train/inference错配，不等于纠正所有事实错误或保证老师更强。

## 不应照抄的概括

- p3某句把reverse/forward与mean/mode顺序写混；p5及FigA.16明确reverse mode-seeking、forward mode-covering，本笔记以公式/原图为准。
- Fig10与FigA14型号标注冲突保留，未靠猜测“修复”。
- “小学生优于超大模型”的跨论文参考线受few-shot、calculator、SFT数据等条件影响，不能变成参数少就必然更强。
- 采样成本1.8—2.2倍仅为GSM8K相对固定输出的该实验；teacher forward、学生生成、学生带梯度前向/反向均需要资源。论文“Serving通常占主要代价”是应用规模判断，不是任何个人实验的总成本定律。

## 源码关系

本轮选择公开TRL固定v0.24.0作实现对照，不声称它是作者原始训练代码；论文用T5 encoder-decoder任务配方，所选TRL GKDTrainer面向causal LM。原始SFT、data pipeline、Adafactor/TPU系统没有由这个公共实现完整复刻。单独源码笔记列温度、分母、mask、seq_kd等确切边界。
