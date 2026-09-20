# Model soups 原文阅读记录

资料：arXiv 2203.05482v3，2022-07-01，34 页。PDF SHA256 `226ac91243bdf4ebe79652991f59fa1c0c84d5d624a50b88210bf7e9316869e3`。快照与逐页校验值见 `research/manifests/merging-primary-model-soups-v3.json`。

2026-09-20，root 实际读完 TXT 第 1–9 页，并查看完整 PNG 第 1、3、4、5、6、7、8 页。第 10–34 页及源码尚未读；此记录不是全文完成记录。提取器报告旋转文字可能缺失，因此图表不能只凭 TXT 判断。没有运行作者训练或下载权重。另一个 Task arithmetic 快照目前只有摘要/元数据入口阅读，不计正文通读。

## 逐页观察

- p1：平均同一个预训练起点的多份微调权重，推理使用一份网络。多次微调与候选评估的成本仍存在。Figure 1 中 CLIP greedy 的域内 81.03 高于 uniform 79.97，但 OOD 50.75 低于 uniform 51.45；验证选择的优势不能自动外推到所有分布。Table 1 的 ViT-G 单模型 90.78 与 p7 的 oracle 行对应，不等于按验证集选出的 90.72。论文当年的成绩不能写成今天的最优。
- p2：共享初始化后的低损失区域是实验动机，不是任意模型可以平均的证明。SWA 在同一轨迹采样，这里从多次微调取候选。learned soup 还要训练混合系数；模型推理规模不变与制作成本为零是两件事。与 CoAtNet 的 FLOPs 比较跨架构，不能当成合并操作的加速比。
- p3：`f(x, average(theta))` 和 `average(f(x, theta))` 对非线性网络一般不同。greedy 按保留验证集排序，伪代码接受条件为不下降（≥），文字使用 improve；需要检查官方实现。初始空集合的平均没有定义，实际实现应明确从第一份模型开始。logit ensemble 是平均 logits，不是平均 softmax 概率。learned soup 需要额外优化与多份模型参数存储。
- p4：Figure 2 是通过三个点选出的二维切面，不是完整高维损失地形。训练损失与测试错误率的最优位置不同。Figure 3 的角度在两份更新向量之间，不是原始权重；纵轴是平均权重准确率减两端准确率平均，不能读成超过最佳端点的幅度。ImageNet 训练集约 2% 留作选择，公开 validation 用作论文 test。
- p5：Figure 4 的低学习率模型接近但可能都欠佳，高学习率离群点会使合并变差，中间学习率在特定扫描中较好。这不是 ensemble 与 soup 恒等的证据。Figure 5 的 ALIGN 结论限于所列扫描；一维插值多数情况有收益，仍需附录核查反例和选择条件。
- p6：Table 3 CLIP 共 72 份候选、ALIGN 12 份，greedy 各选 5 份。CLIP best 80.38/OOD 47.83；uniform 79.97/51.45；greedy 81.03/50.75；random-order greedy 80.79±0.05/51.30±0.16（3 次顺序）；learned 80.89/51.07；layer-wise learned 81.37/50.87；ensemble 81.19/50.77；greedy ensemble 81.90/49.44。uniform 不是必然优于最佳候选；域内最优也不等于 OOD 最优。ViT-G 用 58 次微调，含 4 次 SAM，每次记录两种 EMA；具体选择条件见下一页。
- p7：ViT-G 单模型可选两种 EMA，greedy/ensemble 只用验证选择的低 EMA 0.999，每 1000 步评估选择 checkpoint，greedy 取 14/58。验证选中单模型 ImageNet 90.72，oracle 每个测试分别选最佳为 90.78，greedy soup 90.94；对应平均 OOD 84.38、84.68、85.02。soup 没有胜过 oracle 的每一列。粗体代表与最佳统计上不可区分，不能只按粗体数胜场。Table 5 是 BERT/T5 初步 NLP 实验，指标包括准确率/F1 平均和 Matthews 相关，不能全称为准确率。T5 CoLA best 58.8、soup 60.2，括号印为 +0.4；PNG 确认差值印刷与 1.4 的算术不符，目前不能确定哪一项是作者原意。GLUE 使用 public validation 报告，需读 J.4 才确定选择拆分。
- p8：Equation 1 是经过校准的交叉熵近似，差值涉及插值损失曲率和输出差值在 softmax 下的方差；不是参数平均总优于 ensemble 的定理。校准 β 是 logits 的逆温度，不能与 DPO 的 KL 系数混用。近似排除过大学习率 1e-4，需要读 K.3/K.4 的假设与余项。错误率凸也不意味着内部点优于两个端点。正文指出相同设置不同种子的 20 份微调中 soup 没有像 ensemble 一样改善校准，需读 B.2。
- p9：相关工作区分从零训练、共享部分训练、单轨迹平均和预训练微调；被引用的研究不能因此标成已读。结论的适用对象仍是所测的共享预训练初始化与微调条件。

## 第二批：p10–18

实际完整读 TXT p10–18，查看 PNG p15–18；目前正文/附录 TXT 读至 p18，p19–34 尚未读。p10–14 是参考文献与致谢尾部，读了这些条目不等于读完被引论文。

- p15：附录 A 给出 B–L 分工。Figure B.1 横轴是随机搜索考虑的候选数，三次随机顺序淡线与平均不是三个新数据集；最佳单模型按 ImageNet 留出集选，OOD 最佳可能不同。曲线仍有小幅波动，不能把文字的 essentially any 改成严格任意候选数的定理。
- p16：B.2 用相同超参不同 seed 的 20 个 CLIP ViT-B/32，ECE 用等质量分箱；温度校准后的 ensemble ECE 随数量更明显下降，uniform soup 并未获得同样校准收益。BASIC-L 实验 batch64（内存限制）、500×500、8 epochs、Adafactor、20 个候选，两种 EMA 改为原 decay 的 1/8 次方；不能直接抄为 0.999/8。每 5000 步按留出集选 checkpoint。C.1 soup 90.98/平均 shift 86.40，验证选单模型 90.83/85.63；逐测试 oracle 一些列更高，不能从测试列选优后当独立泛化结果。CoCa 仅一位小数，91.0 与 90.98 不能据此判断精确大小。
- p17：D.1 的 WiSE-FT 是微调权重与其初始化之间插值。soup 可超出某些单模型插值曲线，随后与初始化再插值仍可改善所测 shift，不构成全参数空间 Pareto 最优证明。跨数据集实验只平均 backbone：各任务分类头类别不同，微调时冻结头，测试用 CLIP 文本塔与 CIFAR-100 类名重建头。不能平均异构分类头。6 个任务加零样本起点，在 CIFAR-100 报告平均 +6.4 个百分点，待 J.3 核完整选择程序。
- p18：E.1 不同加入顺序曲线有负值，DTD/Cars 平均加入效应为负，CIFAR-10 为正；补充家族/任务不等于合并一定进步。F.1 对照是端点平均与区间内最佳候选，而非只比两端平均准确率；AdamW 学习率 1e-4 对应端点有 -1.1 至 -3.3 点下降。SGD 使用 0.1、其他优化器 3e-5，所以比较优化器时不是相同数值学习率。G 开始介绍 FMoW/iWildCam/CIFAR-10.1 与 ImageNet-22k 预训练，图与后文尚待下一批。

## 第三批：p19–34，正文与附录完成

root 实际完整读 TXT p19–34，查看全部 PNG p19–34。至此 34 页 TXT 全文（含参考文献）与含图表/公式的 PNG p1、3–8、15–34 均实际阅读；共27个PNG。p2、9–14没有另看PNG，不把纯文字页也报作图像检查。论文全文完成不等于下列源码或引用论文已读。

- p19：G.1 两个任务纵轴不同，FMoW 是 OOD 最差区域准确率，iWildCam 是 OOD macro F1；不能统一叫平均准确率。共享同架构但预训练来源不同时，合并收益不同；五个seed实验是对固定超参的补充，不能代表跨来源权重直接混合。
- p20：G.2 CIFAR-10.1 对照表明特定迁移收益；G.3 ImageNet-22k 的 greedy 域内最高，OOD 却低于 uniform 和一些单模型。G.4 CLIP 多seed平均收益明显，ImageNet-22k 小得多；不能据此断言预训练数据量是唯一因果因素。H 开始对比 LP/zero-shot 头初始化与 standard/extreme 扫描。
- p21：H.1 standard 的 uniform/greedy曲线接近；H.2 extreme 的 uniform 可跌到约68–70域内和35–38 OOD，greedy约80/51。不是算法在候选库不变时凭空提分，重要差别在候选库纳入有害离群点。
- p22：H.3/H.4 在zero-shot初始化重复上述效应；宽超参库内所有权重平均的性能明显低于单独优秀候选。图上“更多候选”与“更多被接受的ingredient”不能互换。
- p23：I节开头说只需一次验证集遍历，随后具体实现写3 epochs、AdamW、常数lr0.1；正文叙述存在不一致，教材按明确实现条件讲并查代码。softmax系数正且和1；逐层系数增加自由度，全部模型需CPU同时容纳后每batch搬合并参数到GPU。这是额外训练/验证开销。J.1角度只用主要重复权重、排除部分gain；不是把所有state_dict展平的角度。J.2统一ImageNet保留训练集2%；standard为4lr×3aug×2mixup×2seed，extreme包含初始化和过大/过小lr。
- p24：随机lr为log-space均匀，WD亦对数分布，label smoothing和mixup均有点质量在0，不能改成简单全区间均匀。WILDS batch128，不是通用512。ALIGN实际考虑12微调模型加LP初始化；289训练、360评价，与原报告600评价不同。J.1过大学习率图显示权重路径错误率屏障，主文好切面不覆盖该情况。
- p25：ViT-G手工以单模型成绩调参，确定Adafactor后把后续候选都纳入；并非完全预注册随机搜索。共享backbone可配不同LP头初始化，synced SAM可纳入、unsynced候选因留出集降分被greedy跳过。J.3跨数据集只有lr3e-5/10epoch/batch512/minimal细节，未另说明独立CIFAR100选择集。J.4列GLUE train/validation规模；J.5每模型每任务32次，lr1e-6–1e-3对数采样，batch8/16/32/64，epoch2/3/5，训练末评一次，长度128。文中并未清楚给文本greedy额外heldout拆分，不能套用ImageNet2%假设。
- p26：J.1完整20组合只有10组greedy严格优于最佳，余下持平（按表中精度）。uniform在BERT-large MRPC 15.8、CoLA1.90，BERT-base CoLA0，T5-large CoLA0，有严重退化。文字称uniform所有实验更差，但T5-base SST2两者都94.6，表中舍入精度下不能写严格所有。T5-base CoLA再次印58.8→60.2，支持p7括号+0.4疑为差值误印，仍如实注明。BERT用masked LM、T5用seq2seq，不增新分类头；输出Embedding绑定的in-place平均须避免对同一存储重复修改。
- p27：K.1 CE Hessian `diag(p)-ppᵀ` 的二次型是输出方向的softmax方差。K.2用微积分得到ensemble logits减soup logits的精确积分，权重为三角形核w，并未假定全局线性；实际展开核对了积分上下限与交换次序。
- p28：K.3 w积分为α(1−α)/2。将参数路径上二阶导近似常数、输出差近似一阶方向导，才到正文Eq1。首个CE一阶式把梯度写在ensemble点，却称lower bound；对凸函数按该印刷位置应为upper bound（由切线不等式直接推得），若梯度改在soup点才给lower bound。这不推翻后续标为近似的式子，但教材不能照抄“严格下界”。PNG也印“too far from linear”，与小曲率近似的要求不一致，应以不远离线性为近似条件。后续需原创算术检查，不能悄改原文截图。
- p29：K.4 21对端点×11α，在ImageNet及5shift评价。每模型对/α/测试集分别以该测试标签校准β，是解释性事后分析；不能把这视为无需测试标签的部署选择程序。Figure K.1图注说纵轴真实差/横轴近似，实际轴标签相反：横轴difference，纵轴predicted by approximation，PNG确认。高lr离群点更差；右下β1预测错误率差不佳。区分符号定义、轴标签和图注，不凭回归线宣称因果。
- p30：L的蒸馏对照来自三个数据增强模型的ensemble。在线随机增强不能直接复用固定输入的缓存预测，教师多次前向需计成本；这是所用方案的限制，不是任何蒸馏都不能缓存。SWA/EMA单轨迹平均与多微调合并可叠加；lr1e-5/3e-5三种schedule，不保证恒定百分点增益。
- p31：L.1相同输出网络的soup与蒸馏/ensemble具体比较：lr3e-5 soup80.24/47.97、增强蒸馏79.79/45.63、ensemble80.19/46.33；lr1e-5 soup80.08/49.75而ensemble80.17/49.36，域内外优势再次不同。L.2加入fix-aug可提高域内但OOD49.75→49.71略降。L.3 mixed vanilla+SAM80.04高于两vanilla79.78，OOD45.38低于46.46；“更高”需指清列。
- p32：L.1六面板，横轴无EMA、五个EMA decay、SWA、SWA70%；SWA每epoch保存后平均，70%只后段。蓝色soup多高于三种aug单模型，仍有不同schedule/EMA的差异，不把图上点当新测量数据。
- p33：L.2换ImageNet-21k来源重复轨迹平均，收益大小与CLIP不同；本文前面有22k称谓，按原段落保留，不据此擅造两个不同数据集实验。
- p34：L.3把Table3追加到Figure1，greedy ensemble域内最高而uniform OOD更高；是已有结果再画图，不计新的独立实验。

## 尚需核实

正文附录已读完。固定并阅读官方 `mlfoundations/model-soups` 实现，核对greedy接受比较、参数/缓冲区与系数处理，以及附录学得系数和文本拆分是否有对应源码。随后做原创的小规模机制/算术实验，区分可合并坐标对齐、同任务平均、多任务向量和推理集成；核对K.3印刷不等式和别名更新风险。未用外链替代未来正式章节解释。
