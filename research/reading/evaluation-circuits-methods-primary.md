# 1412 来源 B：Circuit Tracing 方法文完整阅读

## 1. 固定身份、实际范围与限制

官方来源：[Circuit Tracing: Revealing Computational Graphs in Language Models](https://transformer-circuits.pub/2025/attribution-graphs/methods.html)，页面标注 2025-03-27，Ameisen、Lindsey 等，Anthropic。

本次 HTML 快照取得时间为 2026-09-21T03:51:24.4938506Z，276,666 B，SHA256：a70ce88c09533238154875dbb1320fd2d2aebedfd5fc7e782518385b3d597673。这是有身份的可变网页快照，不宣称是不可变提交或发布当天字节。原件只缓存在 .references/evaluation-circuits-methods/，不提交上游正文。

**已实际读完主文及本页全部附录**：770 个提取文本块，含公式、脚注、表格、相关工作、作者贡献、引用信息和末尾提示表。文本位置以下记作 L1–L770，指 methods-text.txt 的固定提取块号，不是官方页码。最初 L158–160 输出截断，已另行补读。47 处静态 SVG 放置对应 46 个独立文件，均实际打开纠正后的静态渲染；全部 SVG 文字标签另提取并补读。每幅具体观察见第 10 节与 ledger。

边界如下：

- 没有执行网页或上游 JavaScript；没有启动动态 graph、hover gallery，也没有读完其所有特征实例。HTML 中三处 cg-div 的图数据未展开，末尾各图链接也未逐一进入。
- 本页 Biology 节的概述已读；未扩读 Biology companion、引用论文、关联代码库、动态加载的独立 bibliography 文件。
- SVG 内 171 处图片引用对应 156 个独立 PNG，取得 155 个；overview-ui-svg 的一个素材 img_839284736f9b28bb.png 返回 HTTP 403，未绕过或以另一链接重取。现有界面截图主体与标注可见，但不能声称取得该失败素材。
- 初次 SVG 渲染漏了相对路径 PNG 且字体回退，保留了初始结果。随后在派生 SVG 内嵌已缓存 PNG，并用现有 Sharp 重新渲染。字体回退仍造成部分标题/标签重叠或裁切，因此结合原 SVG 文字补读；不声称截图与官方浏览器像素一致。
- BeautifulSoup 不可用后改用标准库 HTMLParser，没有安装。仅文字读取页面声明的 init-supernode-figma.js 全部、util.js 的 getFile 必要范围以定位资源，未执行它们。字体下载来自本页声明的 Google Fonts CSS，仅用于派生渲染，没有安装系统字体。
- 没有模型下载、训练、CLT 拟合、patching、统计、Lab、生成或复现实验。图中数字均是作者报告，本文没有重新测量。

读入前置为已封版 1412 设计的来源 B 范围；本笔记是本代理亲读官方 HTML/静态图所得，不沿用他人“全文已读”作为自己的阅读记录。

## 2. CLT 到底在重建什么

出处：#building-architecture、#building-replacement，L40–70；#appendix-ml-details，L457–525。

CLT 从第 ℓ 层 MLP 输入处的残差流 x^ℓ 读出稀疏特征 a^ℓ；一个特征不只往一个层写，而是有同层及后续各层的解码向量。各层的 MLP 输出 y^ℓ 由当前层及更早层的特征共同重建：

\[
a^\ell=\operatorname{JumpReLU}(W^\ell_{\rm enc}x^\ell),
\qquad
\widehat y^\ell
=\sum_{\ell'\leq\ell}
W_{\rm dec}^{\ell'\to\ell}a^{\ell'}.
\]

这是主文省略偏置的结构式，不能据此宣称完整实现没有偏置。训练目标按各层 MLP 输出误差求和，不是让普通 SAE 直接重建同一个残差输入。所有层一起训练，因此可以把层间重复放大的信号压入一个跨层特征。

主文稀疏惩罚采用 tanh 饱和项，含特征激活与该特征跨层解码向量拼接后的范数，不是本书手写 ReLU+L1 的同一目标。附录另说明：

1. 各层残差输入与 MLP 目标分别归一化；JumpReLU 使用直通估计，带宽 1.0、门槛初值 0.03，梯度处理涉及全部参数。
2. 稀疏系数在整个训练期间线性增长。Haiku 另有只惩罚负 preactivation 的项；不能把主文两项损失当作各模型完全相同的配方。
3. 18L 没有第 0 层 MLP，所以 CLT 为 17 层；18L 是研究用预训练模型，不能等同公开 Claude 产品。
4. 字典增大时训练步数、学习率与部分稀疏设置也变；Haiku 还有不同训练数据。图中的规模走势不是只改变特征数的严格单因素实验。
5. 附录 FLOPs/H100 小时是特定假设下的训练估算，不是本书实测，也不是读者可按比例直接预算的报价。
6. CLT 可比同特征数 PLT 贵；等总成本的比较中，CLT 3M 与 PLT 10M 的 SortEval 相近，但 ContrastiveEval 较差。不能概括成任意公平成本条件下 CLT 都胜出。
7. 稀疏训练内核、部分通信优化写作潜在方向，作者并未实现所有这些优化。

## 3. 全替代、局部替代、误差项

出处：#building-replacement、#building-local-replacement，L61–80。

| 对象 | 计算方式 | 可以说什么 |
|---|---|---|
| 全替代模型 | 每层用 CLT 重建覆盖原 MLP 输出，Attention 正常重算 | 是一个可运行的近似模型；会收到自身产生的中间状态，可能偏离 CLT 训练时的输入分布 |
| 固定 prompt 的局部替代模型 | 固定原 Attention 模式、归一化分母，并加入原 MLP 输出减 CLT 重建的误差常量 | 在参考 prompt 的基线处可恢复原模型对应状态和 logits |
| 局部替代模型受扰动后的响应 | 特征可能重新过门槛，误差项等仍按参考值固定 | 不保证与原模型相同，必须另做响应验证 |

设参考 prompt 的某位置、某层误差为 e=y−ŷ。加入 e 能把基线补齐，却没有解释 e 内的算法，也没有证明 e 在反事实输入中仍应相同。error 不是“已发现的新语义特征”，而是保留的未解释量。作者明确承认基线相同不保证机制相同；Taylor 类比不能延伸为所有邻域导数、任意大扰动或不同 prompt 的一致性证明。

全替代的 top-1/KL 图与局部模型的精确基线一致性是两类不同结果。约半数 top-1 agreement 的说法来自筛选过的预训练目标，不是所有语言任务成功率。正文“置信度低于 80%”的概述与附录 loss>0.2 的阈值不完全同值，见第 9 节。

## 4. 节点、边与“这张图解释了什么”

出处：#graphs-constructing，L81–105；#appendix-attribution-graph-computation，L526–575。

四类节点：

- 原输入 token 的 embedding。
- 某层、某 token 位置的活跃 CLT 特征。因此“同一特征在不同位置”是不同图节点。
- 对每层每位置保留的 MLP 重建 error；没有入边。
- 候选输出。作者选累计 95% 概率质量所需的候选，但最多 10 个；达到上限不保证仍覆盖 95%。

对特征 s→t，原文定义有符号直接贡献 A(s→t)=a_s w(s→t)。虚拟权重 w 由源特征在不同层的解码向量，经残差和固定 Attention 的 OV 路径，到目标 encoder 的线性路径加总。源特征的所有写出层都需计入；不是只拿单个 decoder 与 encoder 点积，也不是把任意两节点的统计相关当边。

附录通过反向 Jacobian 计算：停止 MLP 输出、Attention 模式、归一化分母的梯度，保留线性传播。embedding/error 作为向量源直接与反向梯度点积；特征源再乘其激活。输出目标的附录定义是该 token logit 减去全词表平均 logit，不能混成概率或未中心化的原始 logit。

这张图解释了冻结 Attention 后**信息怎么通过 OV 运过来**，不解释 QK 为何选择那个位置。源与目标之间跨其他非线性特征的作用通过多条图边表示，而不是混入该“直接边”。

主文把入边和写成 Σw，与前面 A=a_s w 的定义不一致，见第 9 节。教学应自己定义好“权重”和“贡献”两个量；带偏置或 error 的合计也应说明其归属，不能丢掉后直接宣称相加等于全部 preactivation。

## 5. 剪枝、图分数与全局连接

出处：#evaluating-graphs-influence、#evaluating-graphs-comparing、#appendix-graph-pruning；全局连接见 #global-weights、#appendix-interference-weights。

### 5.1 无符号影响不是带符号干预效应

用于排名的邻接矩阵按（target, source）索引，对边取绝对值，再按目标入边归一化。主文也提到可将负边截成零，附录伪码实际选绝对值；教学必须选定一个版本。

间接影响 B=A+A²+…，在这里的前向有向无环图上是有限路径和。不能拿公式 (I−A)⁻¹−I 去保证任意带环图都可逆。节点对输出的影响是 B 的输出行按候选概率加权；按列向量记法对应 Bᵀq，附录伪码方向却不同。

取绝对值后，抵消与促进/抑制的符号信息都丢失。大的 unsigned influence 可以用于寻找值得检查的节点，不能自动读成“提升了答案概率多少”，也不是 p 值、正确率或因果占比。

### 5.2 两个分数有不同分母

- Graph completeness：按目标的 logit influence 加权，计算入边中来自特征或 embedding、而非 error 的份额，允许局部解释获得部分分数。
- Graph replacement：按路径强度，计算 embedding 经特征到 logit 的完整非 error 路径份额，更偏好端到端链路。
- 剪去的节点在这些评估中计入误差，所以剪得更小会损失解释覆盖。

它们测量的是指定图表示内的覆盖，不是“真实计算被正确解释了 70%”。手工显示的精选子图往往还省去被认为不有趣的节点；作者没有对所有展示子图单独报告充分性。

默认节点累计阈值为 0.8，边累计阈值 0.98，embedding/error 不剪。正文说保留累积超过阈值的最小前缀，伪码却用 <= 掩码，另有排序索引映射和零总量问题未写全。不是可直接复制的可靠参考实现。

### 5.3 全局权重只是部分连接

同位置残差直接路径可由跨层 decoder 与目标 encoder 内积得到全局连接；Attention 路径还依赖 prompt，故这种“全局图”没有包含所有注意力影响。

大虚拟权重未必在实际数据上使用。作者用 ERA 及 TWERA 加入共激活权重：
TWERA(i→j)=E[a_j a_i]V_ij/E[a_j]。这还保留 V 的符号；不是“只有正的影响”。分母为零的处理未在该公式定义，不替作者补默认行为。

“从未共激活”也不能直接等于“无因果作用”：强负边本来可能让目标无法激活。1,000 个加法相关特征、约 150M token 的统计只能为干扰假说提供证据；有限样本未覆盖罕见共激活，不能证明连接永远未使用。

## 6. 干预到底固定了什么，验证强到哪里

出处：#graphs-interventions、#graphs-per-layer；#appendix-cross-layer-steering、#appendix-unexplained-var、#appendix-patching、#appendix-interventions。

跨层特征写多个层。如果在原模型每层都追加 decoder 方向，早层改变引起的后续响应和直接追加可能重复计数。作者先保存原 MLP 输出，在选定范围内用“保存值＋特征解码变化”钳住 MLP 输出，到范围末端以后才让后续原 MLP 自由响应，且固定 Attention 模式。这就是 constrained patching 的关键条件。

它避开一种重复计数，却有代价：范围内已经发生的连锁效应会被后面钳住的 MLP 部分甚至全部覆盖。若钳到最后一层，几乎没有留下原模型响应供检验；所以范围不是无关紧要的开关，也不是特征的完整总效应。

主案例把特征设为原激活的负倍数，不只是零消融。末层范围会按最大 logit 压制选择，强度也经验扫选。不能把这些探索性选择说成独立、预先固定的验证。特别大的负值或向原本不活跃方向注入超通常幅度，还可能超出自然激活分布。

**直接边验证存在“几乎被保证的效果”。** 在冻结 Attention 下，源 decoder 到目标 encoder 本来就是固定线性关系；把干预末层选在目标 encoder 层时，直接效应由构造保证。因此 A→B 的响应吻合不等于独立确认整体机制。更有信息的是后续 B→C→输出的连锁响应是否也符合预期。

Iterative patching 在范围内重算下游 CLT 特征，允许激活原先不活跃特征并传播连锁影响；但也可能累积替代模型误差，干预目标不如 constrained 方式精确。两者不是“旧版错误/新版正确”的关系。

Supernode 由人按此 prompt 的功能相似性分组，标签依据激活例子、直接输出与连接关系。图更容易读，分组也有主观性及遗漏。相同自然语言标签不保证相同计算；作者列出层差异、细粒度概念、非线性响应需多特征近似等可能解释，没有把这些假说当成已确定原因。

## 7. 哪些评估是解释性，哪些是保真

出处：#evaluating 及 #appendix-lrm-validation；数据筛选见 #appendix-eval-details，L737–743。

| 评估 | 实际比较 | 不支持的扩大结论 |
|---|---|---|
| MLP 重建误差、平均 L0 | 数值逼近与每 token 活跃特征数量 | 特征有统一语义、所有回路正确 |
| SortEval | Claude 根据高激活例子辨别新例子来自哪个特征 | 人类已逐个确认所有标签 |
| ContrastiveEval | Claude 产生改变关键属性的成对文本，再测特征差异 | 跨任务语义完整或因果保真 |
| 全替代 top-1/KL | 原模型与全替代输出分布 | 局部 error 已被解释 |
| 完整性/替代分数 | 既定无符号图的非 error 覆盖 | 干预能按该百分比恢复真实行为 |
| 扰动保真 | 局部替代与原模型受同类扰动后的净状态变化 | 任意自然反事实、任意幅度、任意层都一致 |

附录的图评测集合取自 Pile minus books 短序列，并筛选原模型 top-1 正确、token 密度低于 1e−4、上下文不曾出现该 token、loss>0.2 的目标。图生成成本使 n=260。不是随机全任务、全错题或所有常见 token 的代表性样本。

节点消融影响在 20 个 prompt 上比较 activation、direct edge 与 indirect influence；“正文 Pearson／图 Spearman”有冲突，不能据此给出唯一统计系数。特征对验证使用源层到源层+2 的受限 patching，把激活变化按基线归一化后取绝对值；20 个 prompt 平均 Spearman 0.72。它验证 unsigned 相关，不验证正负方向或全图普遍准确。

局部保真对照中，**原模型的 Attention 也冻结**。局部替代还固定误差和归一化分母；不能把此结果称为未冻结原模型的完整行为一致性。三种扰动是：

1. 沿随机选中的活跃特征 encoder 方向改残差，缩放到该特征激活增加 0.1。
2. 沿随机方向改残差，幅度与上一方案相同。
3. 在局部替代中把更早特征增加 0.1，跑到某干预层，把残差复制到原模型，然后两边继续。

比较的是各自扰动后状态减干净状态的净变化，指标含余弦相似度和归一化 MSE。作者认为第 3 种更接近分布内，不是已证明分布内。下一层方向常有较好吻合，但跨层累积明显变差；幅度误差可很严重，大字典也未消除这一点。归一化 MSE 依赖扰动尺度，附录的 CLT/PLT 比较另调整 Layer 5 上游扰动，使 Layer 6 的相对幅度固定；不能把不同图纵轴直接当同一实验数列。

精选案例与总体扰动不同：案例偏向重要特征、强写出层，常扫选范围/强度并使用 supernode，也可能包含直接边保证的效应。因此少数漂亮干预不能抵消系统评测显示的保真缺口。

## 8. 案例、局限与 1412 可采用范围

缩写例的 Digital、Analytics、Group 输入路径与 say D／A／G／DA／DAG 输出路径，并不包含 National 所有可能的 QK 作用。Jordan 例有“身份”和“需要体育项目”两条路径，也有对 football 的负边。加法例用 Haiku 3.5，比 18L 的模式更清楚：输入大小/个位数、add-function 的横竖条纹、lookup 的点阵、sum 的斜线分别呈现不同角色。只在 a,b∈[0,99] 的 10,000 输入上做 operand 分析，不是任意算术算法的完整证明。

加法中特征抑制后 _6→98、_9→91 等现象不是“删除数字后正常减法”的规则，作者提醒不要把所有图案都编成漂亮的算法故事。标签也可能误把“特定个位数组合”当成“和为某个位数”。

需要进入教材的局限：

- 图包含冻结 OV，不包含 QK 的选择原因；Aunt Sally 是假想归纳例，选择题的 correct-answer-head 图是作者假说，问号不可删。
- error 包含未解释计算；小重建误差也不自动保证关键任务回路完整。
- 只看活跃节点会漏掉抑制与“为什么某特征没有出现”；没有节点不是无机制。
- 字典扩大可能产生特征分裂和吸收。“during”在 12 个 prompt 上没有单个特征覆盖全部，不能把一个标签当成跨所有上下文固定的模块。
- CLT 压缩放大链可让图更短，也可能隐藏原模型多层相互强化的结构；更易读不等于机制更忠实。
- 作者没有以解释性、边稀疏、机制保真作为所有训练目标的直接优化项；重建好不能包办这些要求。
- 显示边汇总跨层、跨注意力线性路径，通常不指定唯一 head。尚未解释的局部不能用“所有推理过程已揭示”填补。

1412 可把它作为“从特征重建到有限归因图、再到条件化干预”的来源。书中若用小张量演示 SAE、稀疏重建或路径加权，须明确是原创缩小模型，不声称复现本页 CLT。现有资料已足够支持这些边界；不需要为了教材解释下载 Claude 权重或执行全库。

## 9. 原文内部不一致与使用办法

下列是本次固定快照的实际问题，非运行失败；没有通过猜测上游实现来替原文消歧。

| 位置 | 原文问题 | 本书处理 |
|---|---|---|
| L87–95，#graphs-constructing | 定义贡献 A=a_s w 后，入边相加却写 Σw | 自定义一致符号，贡献须包含源激活；不逐字抄错误和式 |
| L226–227 对 L594、611、630 | A[j,i] 明定 target/source，文字要求 B 的输出行加权，伪码却 Bq | 按该约定纸面应 Bᵀq；记录推导为本次核查，不冒充已核生产代码 |
| L579–589 对 L617–620 | 文字为累积超过阈值的最小前缀；伪码 cumulative<=threshold 会丢跨阈值那项 | 正文讲明确选择规则；不把伪码当完整实现；注意排序后索引还需映回原节点 |
| 剪枝正文与伪码 | embedding/error 保留例外、零总影响及返回有符号图等未在伪码完整交代 | 不推导默认错误/空图处理，不承诺逐字运行 |
| L646 与 node-influence-correlation-svg | 正文说 average log-log Pearson，图标题、纵轴、图注全说 mean Spearman ±SE | 可讲相对预测力与条件，不能给无歧义“论文 Pearson 值” |
| L696–701，supernode | 式子 A'[n_t,n_s] 按目标/源索引，随后文字反说 n_t→n_s | 按全文约定解释源→目标，保留文字冲突 |
| main top-1 数据概述与 L742 | “confidence<80%”与“loss>0.2”并非同阈值（自然对数下 exp(−0.2)≈0.819） | 不写成精确相等条件；以附录完整筛选列表描述评估，并注明概述差别 |
| L680–681 的图前/图后称呼 | “figure above”与实际 SVG 排列的附近指代容易混淆 | 靠各图名称、轴和 Layer 5→Layer 6 缩放文字定位，不按近邻猜实验 |
| full-pruning-metrics 图注 | 图注沿用 per-token L0，但图轴实际是节点数和每节点边数 | 按可见坐标说明，不当 L0 数据 |
| 所有 SVG “Figure 00” | 图号依赖网页脚本，离线 SVG 多为占位图号 | 精确出处用官方锚点＋slug，不把 Figure 00 当正式统一编号 |

## 10. 逐图实际观察

46 个独立图已全部实际打开，以下名称去掉共同的 -svg 后缀。图文本另见 svg-text.json。图中多数说明文字因字体回退需由 SVG 原文字补读；结构、轴、曲线、热图和内嵌截图均按实际可见内容检查，不声称执行了 hover。

| # | 静态图 | 实际观察 |
|---|---|---|
| 1 | methods-diagram | 橙色跨层写出与右侧分位置图；一特征多层写出，节点仅活跃部分着色 |
| 2 | methods-diagram-left-only | 特征从当前层读、向同层及后续写；不能误画成只重建本层 |
| 3 | overview-breakup-1 | 原神经元与稀疏特征对照；高激活例子用于猜 state-capital 标签 |
| 4 | replacement-model-metrics | 横轴 L0，纵轴 top-1 error/KL；低于神经元解释阈值的误差/稀疏性取舍 |
| 5 | overview-breakup-2 | 菱形 error、固定 Attention、剪枝垃圾桶；误差仍作为图中输入 |
| 6 | ndag-graph | Digital/Analytics/Group 到 D/A/G 再 DA/DAG 的精选路径；数据例截图属于说明 |
| 7 | overview-ui | 圆节点、菱形error、输出方块、带正负边表与手工子图；一个内嵌素材403未取 |
| 8 | ui-overview-breakdown | Hover/Click/Ctrl-click/g 分组的静态说明；并未实际操作交互 |
| 9 | crosscoder-patching-tutorial | baseline MLP 保存→范围内钳住并加 decoder→末端后恢复；CLT 早于读入层没有写出影响 |
| 10 | ndag-interventions | Group −1×后 _G 与 DAG 激活消失，DA路径仍在；输出概率与节点活动百分比分列 |
| 11 | patching-ndag | 行为被抑制组、列为目标，橙框标连接；非连接也有变化，say D 对输出只弱影响 |
| 12 | ablation-feature | 四个 Analytics 特征，负向10×，横轴结束层；早中层强影响、后层接近基线 |
| 13 | mj | 身份与sport两路径；basketball支路也抑制football，负边不能看作缺边 |
| 14 | patching-mj | 三行抑制对五目标；抑制basketball discussion后say sport可1.27倍但logit降至.11 |
| 15 | operand-plots-explainer | embedding/output 一维权重与二维 operand 激活图不是一个量；0–99有限域 |
| 16 | 36-59 | 数量级与个位数并行路径；sum约92、精确_95、模10_5共同出现 |
| 17 | small-feature-taxonomy | sum斜线、lookup点阵、add横竖纹，另有常活跃与未知，不能硬分所有特征 |
| 18 | patching-arithmetic | −2×而非−1×；粗大小与个位数组影响不同，非连接目标也可能改变 |
| 19 | arithmetic-logit-perturb | 横轴0–99输出logit热图；抑制_6/ _9后峰移98/91，非直观删数运算 |
| 20 | vw-only | 大虚拟权重连到base64/车/法律等异质标签；绿正紫负 |
| 21 | vw-twea | TWERA排序后集中于游戏词；小原权重也可有大共激活加权值 |
| 22 | global-circuit | 深色为36+59活跃、浅色为其他prompt可用；图未运行所有全局节点 |
| 23 | eval-18l-dictionaries | 重建误差对L0/Sort/Contrastive三轴；字典增大并非所有曲线单调同幅改善 |
| 24 | eval-18l-haiku | Haiku与18L各字典规模；原模型/训练设置不同，不能视作同模型规模控制 |
| 25 | path-length-plot | n=260、95% Gaussian CI，累计路径影响更早饱和；长度非时间延迟 |
| 26 | amplification | PLT中Copenhagen/Denmark多层链被CLT压短；图本身注明可能损失保真 |
| 27 | graph-metrics | completeness和replacement分开；横轴平均token L0，不是模型准确率 |
| 28 | pruning-plot | 节点数对完整性前沿、默认阈值圈；删节点有明确覆盖损失 |
| 29 | limitations-attention-1 | Aunt Sally是假想归纳示意；左图漏掉Aunt匹配的QK理由 |
| 30 | limitations-attention-2 | 选择B的OV路径与correct-answer-head假说并列，右侧有问号 |
| 31 | feature-overlap | 12prompt的during覆盖；没有单特征覆盖全部，较大字典许多只覆盖1题 |
| 32 | full-pruning-metrics | 4格节点数/每节点边数对两个覆盖指标；图注L0不对应实际横轴 |
| 33 | node-influence-correlation | 图标题/轴/注均Spearman±SE；间接影响柱高于直接边/激活，与正文Pearson冲突 |
| 34 | edge-influence-correlation | 3例对数散点，绝对相对激活变化对pairwise influence；不含符号验证 |
| 35 | faithfulness-perturbations-upstream | Layer5上游扰动，后续层越远cos下降、nMSE增加；10M幅度误差更大 |
| 36 | faithfulness-cosine-sim | 四类/起始位置热图，最近一层较高，远层衰减；不能把所有格说成80% |
| 37 | faithfulness-average-cosine | 第一后续层、18L/Haiku、四扰动设置；字典增大没有统一改善 |
| 38 | faithfulness-normalized | CLT/PLT缩放匹配的nMSE，跨层累积；与未匹配幅度图不可直接合并 |
| 39 | iterative-patching | 范围内重算CLT，新节点亮起；体现连锁作用而非一次保存值 |
| 40 | patching-ndag-full-1 | −1×完整矩阵；许多格≈1、say A/DA对logit弱，不能只挑强行 |
| 41 | patching-ndag-full-5 | −5×完整矩阵，更多强抑制且部分目标>1；强度变化不是新增独立数据集 |
| 42 | patching-arithmetic-full-1 | 实际标题−2×（文件名不是强度定义），补15行细组作用及交叉影响 |
| 43 | appendix-resid-norms | 18L残差L2范数，纵轴log，1/50/99分位随层增长；非所有架构必然规律 |
| 44 | virtual-weights-dist | 1000特征入/出边，原权重黑柱与共激活红线，计数log轴；负边零共激活不可等同无用 |
| 45 | not-easy-fourier-features | 0–999权重图，简单数/9开头/95开头；并非所有数字特征都是傅里叶周期 |
| 46 | feature-typology-comparison | Haiku较锐利、18L较模糊的sum/lookup图，部分label有问号；不是统一尺寸受控实验 |

## 11. 可直接给作者的精确入口

- CLT 对象与训练：[Architecture](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#building-architecture)，[CLT Implementation Details](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#appendix-ml-details)。
- 固定条件与误差：[Local Replacement Model](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#building-local-replacement)。
- 有符号贡献、输出节点及 Jacobian：[Graph Construction](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#graphs-constructing)，[Attribution Graph Computation](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#appendix-attribution-graph-computation)。
- 无符号路径与剪枝：[Node Influence](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#evaluating-graphs-influence)，[Graph Pruning](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#appendix-graph-pruning)。
- 干预限制：[Cross-Layer Steering](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#appendix-cross-layer-steering)，[Choice of Steering Factors](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#appendix-unexplained-var)。
- 响应验证：[Local Replacement Validation](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#appendix-lrm-validation-faithfulness)。
- 未解释 QK、error、inactive：[Limitations](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#limitations)。
- 样本边界：[Additional Evaluation Details](https://transformer-circuits.pub/2025/attribution-graphs/methods.html#appendix-eval-details)。

本次封版的是这一页的文本与静态技术图阅读；已清楚列出失取素材与动态交互边界。没有把下载、渲染、被引标题或本页 Biology 概述记成额外论文/实验/图库通读。

