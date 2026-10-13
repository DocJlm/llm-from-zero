# Lab99数学输入与处理合同 v1

本合同规定原创小向量实验，不运行预训练塔、不训练、不读图像文件、不调用tokenizer/API/GPU。输入向量是作者给定的投影后未归一化表示；它们没有模型输出来源和识别准确率含义。完整真实模型协议另行制作。

## 输入边界和阶段

输入由`cases.json`中病例参数和`fixtures/`中的文档构成。case_id、description只作审计身份，计算函数不能按case_id分支取答案。病例只允许既有冻结输入文件，禁止URL/任意路径。输入/病例/参考/合同身份由input-freeze.json核验，运行前允许读答案字节核SHA，但处理器不得解析或导入参考答案。驱动须在全部所选计算完成后才首次解析答案作比较。

文档严格UTF8 JSON，顶层只允许schema_version、images、texts、positives、ignored_pairs五键且全部必需。schema_version是整数1（bool不算整数）。JSON重复键、NaN/Infinity、无法表示成有限float64的1e309分别拒绝；不静默保留最后键，不把字符串当数值。向量float64，原始分量绝对值≤1e300。每塔1–16行，每向量1–16维，两塔维数相同，矩阵不得空/不规则。每个元素对象只有id/vector；id为非空字符串，每塔内唯一，两塔可使用相同字符串而仍属不同命名空间。ID不转换为浮点。

positives/ignored_pairs是[image_id,text_id]列表。每条必须指向存在对象，不得重复，同一个pair不得既正又忽略。未列出的pair是负对。拒绝无有效候选的任一行/列，避免生成不可用的row/column概率。positives可空，但clip类目标另有要求。所有对象额外键、缺键、向量bool、形状/类型/数值/ID/关系错误都在validate阶段拒绝；严格解析错误在decode。normalize阶段拒绝范数<1e−12（包含零），先缩放后求范数防平方溢出：m=max(abs(v))，norm=m*sqrt(sum((v/m)^2))，u=v/norm。

病例数值参数：objective只允许retrieval、clip_single、clip_mass、clip_mean、sigmoid；scale必须是非bool有限实数，0<scale≤1000；bias必须非bool有限实数且abs(bias)≤1000；block_shape为两个1–16整数（不接受bool），允许大于矩阵边长形成单块。这些参数错误在validate阶段拒绝。输入通过后依次normalize→score→objective→block→complete，保存实际stage/history，预期拒绝必须匹配阶段与稳定错误码。未预见的程序异常标error，不当作正确拒绝。

## 矩阵、mask和相对得分

U是M×D图向量、V是N×D文向量，C=UVᵀ，S=αC+β，α=scale=exp(s)。保存原始范数、U/V/C/S，不存会溢出的未归一化点积。三种mask分别为positive、ignored、valid=not ignored；所有都是M×N。

行softmax在每图的有效文本上归一化，列softmax在每文本的有效图上归一化。用稳定log-sum-exp，忽略pair概率严格0；logdenom包含稳定偏移恢复后的完整值。S始终保存有限值，mask另存，不把−∞放进JSON。逐对sigmoid也用稳定分支计算，保存每个pair的值（即使该pair不参加loss）；不要把它称脱离训练分布的事实概率。

retrieval只输出上述数值和块内身份检查，loss/gradient为null；不借一个缺真值的候选表虚构检索指标。其余目标输出完整loss和全部解析梯度。矩形批次用于检索及明确的目标扩展，不能笼统声称复现方阵单正例的原论文。

## 对比目标：三个不同合同

令A_i为图i的有效候选文本集合，P_i为其中正对集合；反向集合按列定义。LSE表示log-sum-exp。每个clip类目标要求每行/列至少一个正对；clip_single还要求M=N且各行/列恰好一个正对，**不要求正对在当前数组对角线**。

- clip_single：每行`LSE(S_i,A_i)−S_i,positive`，每列同理。
- clip_mass：每行`LSE(S_i,A_i)−LSE(S_i,P_i)`，即要求总正对概率高；每列同理。
- clip_mean：每行`LSE(S_i,A_i)−mean(S_i,P_i)`，即平均各正对交叉熵；每列同理。不是对正对概率先求和再取log。

L=0.5*(行loss均值+列loss均值)，两个分母分别M和N。单正对时三式相同；多正对时mass和mean通常不同。全部候选均为正时mass为0，但mean未必0；不得用“都是对的”抹掉目标差别。

logit梯度G=0.5*((P_row−Q_row)/M+(P_col−Q_col)/N)。single的Q为唯一正对one-hot；mass的Q为只在正对中softmax；mean的Q为正对中均匀分布。ignored处G=0。保存每个方向的逐行/逐列loss和Q，不只比最终标量。

## Sigmoid目标与梯度

q为正对0/1，y=2q−1；对valid pair计算softplus(−yS)，忽略pair损失为0。L=sum(pair_losses)/M。方阵原始一对一时M=N，是论文的sum/N；矩形/多正/ignored是本书显式扩展，分母仍M，不因忽略若干pair自动改为有效pair数。默认BCE mean的MN分母不是这里的合同。

G=(sigmoid(S)−q)/M，仅valid处保留，ignored为0。不再添加第二个转置方向loss。偏置是S里的加数；与SigLIP算法1和公开trainer一致，论文显示式的符号疑点另见来源记录。

每个非retrieval目标均保存G、dL/dα=sum(G*C)、dL/ds=α*dL/dα、dL/dβ=sum(G)，及原始向量梯度。dU=αGV，dV=αGᵀU；对每行原向量v、单位u和上游g，dv=(g−u*(u·g))/norm。三种clip目标的公共β会被softmax抵消，梯度应接近0；Sigmoid的β一般不抵消。

## 分块计算合同

按照图像行块外循环、文本列块内循环、0基半开区间遍历全矩阵；尾块保留。保存每块row_range/col_range、原始行列ID、pair数、正/忽略数、对总loss与梯度的贡献；全局coverage必须每pair恰好1次。块内局部对角不定义标签，标签来自全局ID关系。

Sigmoid每块直接累计pair loss/M和对应G，scatter-add到原矩阵再走共同梯度链。不把每块均值相加或再平均。clip目标采用正确两遍方案：第一遍为每行/列累计所有valid的LSE状态（max与偏移后的exp和），mass另累计positive的LSE，mean累计positive sum/count；第二遍重访每块，利用全候选分母得到完整P/Q和G，再累计损失及链式梯度。不能只在每块内部softmax。

参考保存全矩阵目标与各块应贡献的G/sigmoid损失、有效性和覆盖。独立块处理器必须真实分块完成，不只把已有全矩阵结果切片冒充分块算法。教学小例可同时保留完整trace供核查，所以这里验证计算等价，不宣称降低了本程序实际峰值内存。多卡环形通信与反向自动微分属于未来真实模型协议，CPU块遍历不等同多GPU实测。

块贡献中clip的loss用精确可加分解：single/mean每个正对分得该方向LSE/正对数减S/正对数；mass每个正对按Q权重分得`LSE_all−LSE_positive`。最终各方向再乘1/(2M)和1/(2N)。这只是为审计分配总loss，不改变目标，也不把每块loss当新的局部训练目标。ignored没有贡献。

## 参考、验证和运行产物

参考由独立标准库Decimal标量程序计算，固定精度80，输入数值按JSON保存的十进制值解释；输出期望转float64保存，闭式ln3等与保存近似数值的差别明示。它不使用NumPy、处理器或模型。作者另用闭式、有限差分、置换/缩放/平移/重复候选/多正关系检查，不能称独立代理审阅。

比较所有数值数组/形状/ID/mask/计数/阶段，不只最终loss。普通参考容差atol=1e−10、rtol=1e−9；概率/标量/梯度均以同一合同，离散数据精确等于。有限差分只用于中等尺度非退化案例，绝对误差≤1e−7；极大/极小输入验证稳定性和规定拒绝，不声称所有尺度都能用固定差分步长检验梯度。

未来CLI：`python run.py --output results/<new-name> [--case ID]`。输出目录必须不存在且位于本Lab/results下；拒绝已有目录、未知ID、绝对/越界输出路径，不覆盖任何旧证据。只跑一个或子集须full_matrix=false。创建时间、Python/NumPy版本、环境、输入/源码身份保存，所有原始失败留存。

每次输出含input-copy/（冻结输入及input-freeze）、source-copy/（实际处理器/驱动）、每例cases/<ID>/trace.json、report.json、supplementary.json和manifest.json。trace保存参数/输入SHA、status/stage/history、所有计算中间值与块trace或稳定拒绝码；意外error保留异常文字。所有JSON禁止非有限数。report汇总全部所选路线、逐项比较与通过/失败数、执行范围；manifest记录除自身外所有文件SHA/字节。预期不交给计算函数，只有父驱动在计算后核对。

input-freeze中的路径统一相对项目根，每个条目记录字节数与SHA256；input-copy保留相同相对目录，避免research下生成脚本与Lab文件同名冲突。只接受freeze内明确列出的路径，全部resolve后必须留在项目根内。冻结清单不包含自身；运行产物另保存实际input-freeze字节身份。`sources.json`保存采用阅读记录及原文身份；这些是制作来源，不是数值函数的输入参数。

冻结对象包括fixtures、cases、schema、参考答案、来源及合同、输入生成与参考生成脚本身份声明。README、未来实现源码/结果、REAL_MODEL_PROTOCOL不冻结，后续独立记录其身份。若冻结后发现输入/答案错误，保留原版并另做有根据的修订，不调答案迎合实现。
