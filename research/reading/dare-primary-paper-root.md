# DARE 原论文：实际阅读与证据边界

2026-09-20，root。用于1009模型合并；本记录不表示章节或教学实验已经完成。

原文为 ICML 2024 / PMLR 235:57755–57775 的 *Language Models are Super Mario: Absorbing Abilities from Homologous Models as a Free Lunch*，21物理页。正式PDF SHA256 `0a2c1e2c245ee548fdf421df2615c613e962e864074e37ccd748d5c5d15f2d8c`，6,553,079 bytes。入口 [PMLR](https://proceedings.mlr.press/v235/yu24p.html)；下载 [出版社PDF资产](https://raw.githubusercontent.com/mlresearch/v235/main/assets/yu24p/yu24p.pdf)。另核 arXiv 元数据2311.03099v3（2024-06-13），没有下载另一份PDF或假定两者字节相同。

实际完整读取21页TXT。p21默认layout只提取页眉，随后补读完整plain提取，不能将第一次空正文算作阅读。实际查看整页PNG：p1、3—9、14—21，共16个不同物理页；p21另看旋转90度的清晰渲染。全部21幅编号图、6张编号表已按相应页阅读；参考文献逐项阅读仅是书目信息，不算阅读其引用论文。p2、10—13没有另看PNG。获取时manifest的`acquired_not_read`保留历史，后续阅读以本记录为准。表6补充身份见 `research/manifests/dare-primary-table6-supplement.json`。

## 最先要讲清楚的三件事

DARE先求微调增量 `delta = theta_finetuned - theta_base`，随机删部分增量，再把保留部分放大。最终仍把增量加回完整基座。删掉90%增量不等于把完整模型缩小90%，也不能直接推导出推理快十倍。

“同源模型”在此需要能逐坐标相减、相加的共同基座与权重约定。模型都叫7B、张量形状相同，不能代替这个条件。附录表3中 WizardLM-7B 用LLaMA1，而 WizardMath-7B用Llama2；不能只按尺寸凑成合并组。

论文对固定输入的线性层给出的是随机掩码下的期望关系。一次实际抽到的掩码不保证输出相同；多层网络、非线性和已经随机变化的中间输入也不能只靠这一行期望证明整个模型等价。

## 按物理页记录

|页|实际知识要点、图表及待核条件|
|---|---|
|1|摘要与图1：GSM8K中70B可承受99%增量丢弃，7B/13B并非如此。右图展示13B三个能力方向。一个任务的一张图不能外推所有能力或所有尺寸。标题和游戏插图属于作者的表达，课程不复用角色美术。|
|2|正文明确要求相同backbone。作者把SFT解释为释放预训练已有能力，这不是掩码实验直接证明“没有学到新知识”。3.10%、3.18%、19.57%为相对提升：69.28−67.20=2.08个百分点，66.26−64.22=2.04个百分点，33−27.6=5.4个百分点。GPU-free指合并步骤，不能延伸到产生这些模型或评测全过程。|
|3|定义delta及独立Bernoulli掩码m，保留增量为(1−m)delta/(1−p)，要求p<1。线性层固定x后E输出保留；不是逐次相等或非线性整网等价。论文没有提供所有任务通用的高概率性能界。自己的方差推导要标成推导，不能说是原文定理。|
|4|图2示意保留与缩放。DARE是预处理，可接平均/任务增量等方法。它与训练期间反复采样的activation dropout不同。任务增量公式含lambda，不能把任意lambda合并都叫算术平均。|
|5|GLUE原train再90/10选参，原validation作test；任务用MCC/准确率/F1/相关系数不同指标。解码temperature0；GSM最大1024，其余2048。BERT/RoBERTa训练10epoch，基础lr1e−5/5e−5、weight decay .01。图3 drop率0,.1… .9,.99；WizardMath7/13在99%失效，70表现不同。文中实际使用V100/A100，不能把合并无训练费用写成整项实验没有GPU。|
|6|表1所有格和图4已看。DARE不是每个单项都涨：TaskArithmetic LM+Math 的GSM66.34→66.26、MATH13.40→12.86、HumanEval28.66→26.83；三模型GSM58.45→56.48，Alpaca69.03→69.28，代码18.29→23.17。TIES三模型Alpaca65.91→72.50同时GSM62.55→58.00。原WizardLM HumanEval36.59超过两个三模型合并23.17/29.27，不支持“所有能力超过每个来源”。Decoder lambda候选.5/1，TIES保留.5/.7/.9；来源均以Llama2-13B为基座，排除CodeLlama基座的WizardCoder13B。选择这些超参用哪个split正文未明确，需代码核对，不能补写“独立验证集”。图4 CoLA在99%崩溃等，任务依赖明显。|
|7|表2为2024-01-28历史榜单，非今天排行，六任务平均高不代表每列最好。图5编码器合并不少单项低于单任务/联合训练；RegMean平均DARE−.03。图6层余弦相似度高不等于函数一致。图7是跨token分布，不只是均值，尾部仍需看。把TIES预trim解释成可删信息较少只是作者解释，不是各任务必然结论。|
|8|图8 DARE vs仅丢弃，图9 vs增量MagnitudePruning。此处MP没有重训练，不代表所有剪枝方法。选择最大幅值再缩放不是相同Bernoulli无偏性。WizardCoder13B错误地减Llama2而非CodeLlama，10%丢弃HumanEval63.41→0、MBPP55.4→0；跨过500B代码继续预训练的基座差不能解释成“任何领域适配都不能用DARE”。.002是作者观察范围，不是坐标重参数化不变的通用阈值。|
|9|图10错误基座delta幅值大很多。图11丢完整微调权重而非delta时，p=.1下WizardLM67.2→8.56，Math64.22/14.02→.38/.16，Coder63.41/55.4→0/.2。这说明当前删法对象重要，不证明SFT没有新增知识。结论的CPU合并不包括教师生成/原始FT等成本。|
|10—13|参考文献全文逐条读完，只登记书目阅读；未阅读这些被引全文。Harness条目固定到2023-12语境，不等于今天默认评测代码。|
|14|表3模型与基座逐行核对。WizardLM7B=LLaMA1，WizardMath7B=Llama2；LM13B v1.2/70B v1.0=Llama2；WizardCoder7/13/34=CodeLlamaPython；code-alpaca13=Llama2。表4学习率：BERT CoLA/MRPC/STS为5e−5，其余1e−5；RoBERTa MRPC5e−5其余1e−5。这些模型卡链接只读表内身份，没有下载模型。|
|15|表5：encoder lambda六档.1/.3/.5/.7/.9/1；Fisher/RegMean还选256/512/1024/2048样本，不能把DARE无训练数据推广成所有后续合并无数据。Encoder TIES保留.1/.2/.3，与decoder不同。DARE九档drop率.1… .9，选择最佳会消耗评测预算。A5 v1 NeuralBeagle14+Turdus，以Beagle14基座，drop .3/lambda .8；v2两来源以Mistral7B v0.1基座，drop .5/lambda .5。Turdus公开分数缺失，用Beagle14替代，因此表2不能证明超过实际两个父模型。|
|16|图12是“大模型一定更耐删”关键反例：WizardLM70B在Alpaca p=.9近乎崩溃，7/13保持更多；p=.99的70B还有部分反弹，非单调。作者用任务困难/参数相关解释，没有控制变量证明因果。图13八项GLUE各方法曲线与基线，轴范围不同，不能按视觉高度跨任务比较。|
|17|图14四个decoder与图15八个encoder比较DropOnly/DARE；图16 MP比较只在0/.1/.4/.7/.9若干点，不伪造为11点完整网格。DARE不严格处处高于MP；CodeAlpaca低drop部分差异很小。未见这些图误差棒和足够独立seed报告，不能据小差值判断统计显著。|
|18|图17八GLUE MP比较，DARE在极高drop也会下降。B5：decoder直方图随机取10%delta元素，encoder使用全部；表6写sort entire range，是否仍指decoder抽样后集合没有明确，暂不称全参数精确分位数。|
|19|图18有符号delta直方图，不能当绝对值图。错误基座WizardCoder跨度约±1.5，正确约±.0015。图19各BERT任务范围不一样。粗图柱或零中位数不能推出严格稀疏比例，也不构成所有坐标单位的通用阈值。|
|20|图20 RoBERTa八任务直方图。图21在完整微调权重上DARE/MP都普遍破坏能力，与delta策略不同；某些RTE曲线接近二分类低基线，不是成功保留复杂能力。|
|21|旋转表6完整核21行×11数字=231格。WizardLM13B中间10—90%约±.0016，极值−.0393/.0481；Math13B约±.0006，极值−.0069/.0074；CodeAlpaca20—80%显示0，10/90为±3.05e−5，但打印0不等于逐元素严格0。正确WizardCoder10/90±1.81e−4、极值−.00186/.00182；错基座10/90±.0381、极值±2.4。Encoder QQP/MNLI的90%约.0032/.00354，已经超过.002，不能把作者局部观察变硬阈值。|

## 下一步与未做范围

已获取官方 [MergeLM](https://github.com/yule-BUAA/MergeLM) 代码快照，HEAD `6d49ad96fd69c92013654b837041b868aa806564`，2024-05-05，早于上述arXiv v3元数据。此记录建立时尚未阅读代码正文，未执行上游训练、合并或评测。后续另记源码实际范围、参数选择和掩码随机性；源码没有已见LICENSE时，不复制实现到课程。

将按预先固定的小例子检查无偏性、方差、非线性边界与稠密基座。这些是原创标量机制检查，不是原论文性能复现，不生成任何训练成绩。
