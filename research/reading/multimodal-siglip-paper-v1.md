# 1603：SigLIP原文v4阅读

2026-10-13。采用作者[arXiv:2303.15343v4](https://arxiv.org/abs/2303.15343v4)，2023-09-27，17页，614,960 B，SHA `2efade8de3baeffe9eba759aab9f510ea8f8ac3c365f02f0da75d9baf9ffa2db`。版本元数据说明v2修伪代码、v3澄清t/t′、v4新增公开模型结果；本次不把多个版本混为同一份。CVF正式PDF在web返回403（turn669view0），没有取得或与预印本作字节比较；改用可访问的作者预印本，未尝试绕过限制。

## 实际阅读范围

1–17页全文和150dpi页图均实际读过：正文1–10、参考条目11–13、附录A–F在14–17，Fig1–8、Table1–9、Algorithm1。文本块2a0252（1–4）、be589b（5–8）、6331c4（9–12）、4cef9a（13–17）。第9页初次页图路径误写page-9.png，调用失败后用page-09.png重新查看，未遗漏该页。

采集工具`research/acquire-siglip-primary-v1.py`、清单`research/manifests/multimodal-siglip-primary-v1.json`；快照在`.references/multimodal-siglip/primary-v1/`，不上Git。引用条目读过不等于逐篇读被引论文。没有模型运行、训练、计时或GPU，唯一Datawhale全文新增0。

## 1–4页：目标函数和分块

- SigLiT冻结预训练视觉塔（可先算特征），SigLIP两塔联合学习；从随机初始化和从预训练视觉塔微调又是两种条件。Table1的4芯片两天84.5属于SigLiT，不是从头训练两塔的全生命周期成本。本书不换算成今日GPU费用。
- 单项softmax loss需在候选轴归一化，CLIP对两个方向取平均。Sigmoid将每个图文对作为二分类，但仍以批内对角作为匹配、其他作为不匹配。第2页明确这个标签假设带噪声；换成sigmoid没有自动解决重复描述或多正对。
- Algorithm1明确`logits = cosine * exp(t_prime) + b`、标签对角+1其余−1、`-sum(log_sigmoid(labels*logits))/N`。分母是N，不是N²；若调用默认BCE mean会差N倍。转置图/文后全对求和相同，不用再为两个softmax方向各加一次。
- 初始化t′=log10，使倍率t=10；偏置b=−10。这不是t′=10，也不是温度τ=10。本书继续用α=exp(s)=1/τ来免除跨论文符号混淆。
- **原文内部疑点**：第3页显示公式指数为`z_ij(-t*x_i·y_j+b)`，而Algorithm1按logit加b意味着指数应为`-z_ij(t*x_i·y_j+b)`，偏置符号相反。实际页图和抽取均如此。采用前核官方实现；不能无说明照抄公式，更不能声称论文整体无误。
- 第3页分块公式把b又用作每设备batch，且设备下标从1开始、样本和上下界写法可能造成首块偏移和端点重计。原创合同改用每设备数量m、0基半开区间`[d*m,(d+1)*m)`，显式标记这是本书清晰化记号。
- Fig1三设备各4对，先算本地块，再交换文本表示，最后归约；图行是文本、列是图像，与Algorithm1矩阵转置，但逐对和相同。没有all-gather不等于没有通信、梯度归约或远端表示梯度。
- 分块减的是当下相似度块的存储N²→m²，并不抹去全部N²配对计算。正文把典型softmax实现描述为需要整个矩阵，不能升级为所有softmax算法都绝不可能分块；本书讲全候选log-sum-exp依赖与逐对可加性的区别。
- Fig2左SigLiT18B见过样本、中SigLIP9B、右mSigLIP30B，横轴batch不是累计数据或优化步数。约32k收益趋缓只针对所测条件，不能写为任何模型的最优定律；1M实验属于SigLiT。

## 5–8页：训练预算和比较口径

- Fig3固定examples seen时大batch意味着更少更新，短程大batch尚未起效。学习率日程、样本预算、更新数三者都应记录，不能只比较batch数字。
- §4.2研究版SigLIP B/16输入224²、英语C4训练的32k SentencePiece、最多16文本token；CLIP(WebLI)是作者同数据基线，不是OpenAI已发布checkpoint。4 TPUv4上4096对2048是所测实现可容纳量，非任意实现的恒定2倍。
- §4.3多语词表250k相对32k，瓶颈N×K+K×W（K96/W768）节省词嵌入参数，代价是所测约0.5百分点下降。它与视觉分块省显存是不同机制。
- Table2多语言均分会掩盖差异；中文T→I的32k32.5与240k23.7、英语基本平坦，不能将全语言平均说成每种语言都同幅下降。Fig2标245k而表2/9写240k，保留标注差异，不拼接成精确统一batch记录。
- §4.4小资源SigLiT用LION，默认其他实验用ScalingViT-Adafactor。预计算的视觉表示仍有获得成本；Table1 caption/正文79.7与表格79.8不一致，不择一个假装全文一致。
- Fig4/§4.5在预训练图像塔用0.1学习率倍率且关闭其weight decay，文本随机塔保留weight decay；“关闭所有权重衰减”不是该实验。10-shot视觉质量与0-shot匹配质量分别画，改善基于具体设置。
- §4.6发布模型用40B seen、32k batch、256视觉patch、64文本token；目标分辨率再5B、100倍更低学习率、无weight decay。不能把研究版16token和发布版64token混用。So400M具体patch/分辨率仍须对应模型配置，不能把B/16的算式套给所有型号。
- Table3是公开模型整体比较，训练数据/样本预算/架构/分辨率不完全一致。它不能单独证明所有增益只来自sigmoid。§4.6 text-to-image括号误写I→T，采用表头的T→I区分。
- Fig5针对梯度尖峰与参数更新，β2从.999降.95改善所测大batch稳定性；不是一条无需条件的优化器最优建议。
- §4.8/Fig6去掉随机/困难/容易负对并比较匹配总配对预算；每批N个正对与N(N−1)负对。更久训练补足配对的设定改变总训练过程，不能声称免费提升。正文写“900M steps”，与同文普遍examples seen单位可能冲突，采用前需核配置，不能按900M优化步执行。

## 9–13页：偏置、噪声与修订痕迹

- Table4在8k/900M seen下比较无偏置、b−10/b0、t′log10/log1。负bias使初期预测更接近稀少正对比例，但−10不是所有N的精确先验解。若全部cosine为0、正比例1/N，常数logit最优为−log(N−1)（N>1）；本书拟用原创推导解释其近似性，不标成论文给出的定理。
- Fig6随负对数减少，学习偏置和logits变化；推理sigmoid单对得分不需要其他候选作分母，但不能因此当作不同数据先验下已校准的事实概率。
- Fig7噪声是随机像素、随机token、批内打乱及其组合；M模型、batch16384、3.6B seen。这是合成训练噪声控制，不能概括所有真实噪声、OOD或数据安全表现；对照在p=0也有差别。
- 第10页致谢明确伪代码与t/t′历史修错，支持钉住版本。11–13页60个参考条目已读，其中数据/模型/系统脉络供后续实际选材；未由书目阅读推导被引全文已读。

## 14–17页：附录、误差与模型卡

- A/SigLiT用固定288²视觉特征、16文本token，warmup200M examples、LR.001/WD.0001、β1.9/β2.95；LION短程方案另有6500warmup+58500cosine步，二者不混。
- B/Table5在3B和9B预算下展开结果，98k/307k softmax有时高于sigmoid。不能以“SigLIP所有batch总是胜出”覆盖反例。
- C/Table6的三batch默认70.1/70.0/68.2，与Table5对应8k68.6/16k缺失/32k69.9并不一一对上；未说明足够实验身份前不合并。Table7五次重复mean±std不同于单次表，std不是置信区间，不能用一个很小std给所有图都画误差条。学习率/WD扫描只是有限网格，不能说超参从此不需要调。
- D/Fig8与Table9完整36语言、两个检索方向已读。*32k是§4.6更久训练等设置，不是同30B仅换batch；中文I→T53.9/T→I46.8与整体平均54.1/42.6分开。mi/quz等非常低的结果不能被均值藏掉。
- E再次确认噪声研究M/16+M、随机初始、3.6B seen、16384batch、10%warmup与.001peak。
- F模型卡对应发布的B/L/So400M，两塔输出维度768/1024/1152、64token、英语与多语数据范围，不能把“same size”套到SigLiT冻g塔配B文本的研究设置。声明的输入列表/实际checkpoint参数须再核，卡片不替代processor代码。

## 当前实现调查及待接续

以2023-09-28前最后官方提交`0b73d7b02f47d030d61362ef920fed15f36e7bba`核目录，未见siglip trainer；image_text README全文读（f42751）只有LiT。该次另采的contrastive.py和two_towers.py只做关键词搜索，**未全文读**，不能算成SigLIP实现通读。记录在`multimodal-siglip-historical-code-intake-v1.json`。

随后官方main固定为`0127fb6b337ee2a27bf4e54dea79cff176527356`，目录可见siglip.py；该路径历史仅2个提交，首次`3b8e5ab6ad4f96e32b32826f9e1b8fd277914f9c`（2023-11-13），随后2024-03-18更新。准备采用首个公开trainer版本进行机制核查，明确它晚于论文，不能伪装精确训练提交。源码尚未读完前，不关闭偏置疑点或冻结Lab99公式。

续读结果：首个公开trainer及双塔/文本模块、示例配置、README/许可6文件现已全文读，详见`multimodal-siglip-code-v1.md`。trainer与Algorithm1共同支持logit加偏置；trainer顶部仍标chunked实现TODO。偏置采用决定已有交叉证据，但不修改原文或声称公开代码实现全部论文加速。完整checkpoint/processor协议仍待后续。
