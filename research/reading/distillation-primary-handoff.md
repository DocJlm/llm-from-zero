# 1008 蒸馏一手研究交接

状态：作者研究完成并冻结，待 root 接收。**没有写 1008 正式章节、没有新增 Lab、没有运行真实模型。** 本包用于之后的原创教学，不能将研究检查通过当成课程或网站验收完成。版本核实与实际阅读日期为 2026-09-20。

## 已完成的阅读

| 来源 | 固定版本与页数 | 本轮实际范围 |
|---|---|---|
| [Distilling the Knowledge in a Neural Network](https://arxiv.org/abs/1503.02531v1) | Hinton / Vinyals / Dean，1503.02531v1，2015-03-09，9 页；入口只列 v1 | 9 页 TXT 全文，含书目；PNG p3/5/6/7/8，全部 5 表。逐页记录 `distillation-primary-hinton.md`。 |
| [Sequence-Level Knowledge Distillation](https://aclanthology.org/D16-1139/) | Kim / Rush，EMNLP 2016 正式 PDF，1317—1327，11 页 | 修复后的 11 个 plain TXT 全文，含注脚/书目；PNG p1/3/4/5/6/7/8，全部 2 图 3 表。记录 `distillation-primary-sequence-level.md`。 |
| [On-Policy Distillation of Language Models](https://arxiv.org/abs/2306.13649v3) | GKD，2306.13649v3；本轮核最新为 2024-01-17 v3，18 页 | 18 页 TXT 全文，含附录、4-shot 示例与书目；PNG p1/3/4/5/6/7/8/9/14/15/16/17/18，全部 16 图、4 表与算法 1。记录 `distillation-primary-gkd.md`。 |
| [TRL GKDTrainer 固定实现](https://github.com/huggingface/trl/blob/9000c02b494388d9028bfcc94f1aa7962803a104/trl/trainer/gkd_trainer.py) | v0.24.0，提交 `9000c02b494388d9028bfcc94f1aa7962803a104` | 四个所选文件共 805 行全文；utils.py 仅 78—174 行完整 collator，共 97 行；总计 902 行。记录 `distillation-primary-implementation.md`，没有全文阅读其余继承栈/内核。 |

合计 **38 页全文、25 个物理页 PNG、18 个编号图、12 张表**。逐页条目区分作者实验、教学推导、图表条件和保留疑点。下载过但没有看的其他 PNG，不计作已读图页；正文书目中的参考资料也不计全文。三篇论文没有额外漏读附录，GKD 为正确 ID 2306.13649，未采用无关的 2310.13382。

三个 PDF SHA256：

- Hinton：`74e6689115c539db499f9d6153edecb364059926fd45402454f8210442444c5a`。
- Kim/Rush：`026fe1dfd254388a4fcf8113a5c0c15ff58bdaa0b0507c55184877fdd33226a8`。
- GKD：`a81c71fa0cd15506642092790d854347f030c29ee1d6aa643b55aa51348e6869`。

## 影响正文的结论与边界

**从同一句话的三个训练信号讲起。** 教师给出一句示范文字，可以成为学生的硬标签；给出同一前缀下整个词表的概率，是逐 token 分布监督；在学生自己已经生成的前缀上再询问教师，会改变训练遇到的状态。三个轴是监督内容、前缀来源、散度目标，不能只分“离线/在线”，也不能把用了教师就一律叫同一种训练。词表和 tokenizer 不同的师生，生成文本可以重新分词；直接做 KL 还必须对齐事件、位置和上下文，维度相同不足以证明对齐。

**温度的 T² 是带条件的梯度量级补偿。** 固定教师 p=softmax(v/T)、学生 q=softmax(z/T)，软 CE 对 z 的精确梯度为 (q−p)/T，乘 T² 后为 T(q−p)。高温且分别逐样本去 logit 均值时，趋近中心化 logit 差除以词表数。温度改变目标分布，T² 不让所有温度下的梯度恒定；Hinton 的 T=20 是 MNIST 特定实验，语音最佳 T=2，Kim/Rush Word-KD 最佳 T=1。GKD XSum 的 teacher T=1/.1 又与 greedy/采样评测配方相连，不能把这些温度直接合成一个推荐值。

**Kim/Rush 有两层近似。** 将完整教师联合分布换成众数上的点质量，再用 beam 近似寻找众数。确定性 beam 结果不是联合分布的无偏样本；beam=1 也可能错过全局最大概率序列。Seq-Inter 还用 gold 的句级相似度在 beam 中选候选，未必选择教师概率最高者。固定一句话的序列 NLL 等于各 token NLL 之和，但完整教师序列 CE 的前缀期望不同于固定 gold 前缀下的 Word-KD。

**GKD 明确停止采样分布的梯度。** 完整 J(θ)=E_{y~Qθ}[dθ(y)] 的导数包含固定轨迹内的 ∇d，以及 d∇logQ 的分布变化项；论文的更新只保留前一项。即使枚举所有轨迹消除抽样噪声，这两个导数仍不相同。reverse token KL 也不自动等于完整 reverse sequence KL 的精确优化。GKD 式 2 按每条序列长度平均，TRL 普通实现有 labels 时按全批有效 token 平均，变长批权重不同。

**JSD 的一阶特例要保留。** m=βP+(1−β)Q，真实概率坐标导数为 (1−β)log(Q/m)。将 m detach 后多一个各坐标相同的 (1−β)，在完整 softmax 后被消去，所以完整两项 KL 下学生一阶 logit 梯度相同；概率坐标导数与二阶导数并不相同。初稿曾笼统提醒“不能 detach m”，终检已收窄，不能继续引用旧概括。原始 JSD 在 β 两端都趋零；除 β 或 1−β 后才有非零的 forward/reverse KL 极限。

**资源与错误都要算进去。** 教师即使不反传，也要存权重并执行前向；on-policy 还需要学生自回归生成，随后学生带图前向/反向。离线硬序列可以重复利用和重新分词，存全词表软目标则可能比存文本贵得多。B=8、L=1024、V=32768、BF16 时仅一个完整 logits 张量为 0.5 GiB，师生两份 1 GiB，尚不含权重、激活、FP32 中间值和优化器。算例不是实际峰值显存。教师判断错误、给偏好而非真值、在错误前缀上不可靠，都可能传给学生；同大小蒸馏或学生超过某个教师评测分数也不与数学矛盾。

## 实验数字不可脱离的条件

- Hinton 去掉数字 3 后的 bias 修正按测试集优化，不作为独立测试的“无样本学会类别”证据；JFT specialist → 单模型蒸馏在结尾明确尚未完成。语音 3% 是学生迁移输入份额，教师使用完整数据。
- Kim/Rush 的约 10× 是 GTX Titan X 上小学生 greedy 与大教师 beam=5 的 source words/s 比，不是普适 LLM 解码加速；13× 参数压缩含 80% pruning 与重训。部分显示比例/方向文字存在冲突，主笔记保留精确页码，正文可避用这些非必要数字。
- GKD 从已预训练且任务 SFT 的学生出发。GSM8K 还包括教师 CoT SFT、4-shot 和外部计算器；部分跨论文参考线没有同一计算器。1.8—2.2× 采样成本只属于论文该任务相对固定输出训练的条件。Fig10 与 FigA14 的学生型号 caption/图题冲突保留未知，不据此推导型号特定复现条件。

## 公开实现有界核查

TRL 是社区公开实现，本包不称其为 GKD 原始闭源训练系统。原文使用 T5 encoder-decoder；所选 TRL 面向 causal LM。固定版本普通 compute_loss 不传 helper temperature，因此 helper 使用 T=1；配置 temperature 用于生成，融合分支构造时又传给 Liger。这两条路径不能无条件视为等价。所选 helper 无 T²；seq_kd=True 调教师随机生成，随后仍做 token 散度，不是 Kim/Rush beam 硬 NLL。

另外实际定位了三类标签风险：分别左补齐的离线变长 prompt 用批宽 crop 会丢回答 token；generated labels 只遮 PAD，普通分支靠 crop 排 prompt，融合调用可把 prompt 目标带入；PAD=EOS 时按 ID 一概屏蔽会误遮真实 EOS。还有全 −100 的 0/0、token 均值与序列均值不同，以及两个独立生成 if 的成本。来源页/行和具体反例都在实现笔记，不扩张为最新 TRL 全库审计。未执行上游代码，未检验 Liger 内核或端到端 Trainer。

## 已执行检查

固定机制设计 `distillation-primary-mechanism-design.json` 先于实现保存，SHA256 `d21e73d98a6886c765a9e576dc7c75eed06c3d40ce40282386180b59e2e57741`，全部例子确定性枚举，无随机抽样，所以不编造 seed。现有 21 项 fixture 未按结果调整。

| 记录 | 实际检查 |
|---|---|
| `distillation-primary-arithmetic.py` / 对应 reading JSON | 21 项通过。温度梯度 12 坐标独立 Decimal 50 位 CE 有限差分最大误差 1.0242e−11；KL/JSD 15 坐标差分最大误差 1.6203e−10；完整期望与固定采样测度两个标量梯度分别差分。另核常数平移、词表排列、众数/beam、序列 KL 链式、logits 存储量。 |
| `distillation-primary-source-probe.py` / 对应 JSON | 13 项通过。5 个源文件 Git blob SHA-1 与 SHA256；AST 提取真实调用参数；原创列表核 mask、全局 crop、分母与两条 if。没有导入 TRL/Torch。 |
| `distillation-primary-jsd-detach.py` / 对应 JSON | 终检新增 4 项通过，不改既有 fixture。完整 softmax 一阶梯度相同；独立有限差分的 9 个 Hessian 差异元素与 −(1−β)² J_softmaxᵀ diag(1/m) J_softmax 一致，最大误差 3.0145e−11。不声称运行过自动求导框架。 |

关键原创序列例：教师联合 AA=.33、AB=.27、BA=.02、BB=.38；greedy 选 AA，beam2 找 BB。完整序列 CE=1.2874214867、mode 硬 NLL=.7985076962、固定 gold 前缀 Word-CE=1.5401231944，各自目标不同。

关键原创 on-policy 例：θ=log(.25/.75)，两步有效目标均值；半梯度 −.175，分布变化项 −.1039720771，完整梯度 −.2789720771。两者都经单独差分，不是把同一结果换个标签。后续若设计 Lab，可用此类小分布从能手算的两步树开始，再扩到同词表小预测器；本包不预留 Lab 编号，也不声称完成训练设计。

## 入口、失败与未完成边界

`distillation-primary-engineering-entries.md` 如实记录 Thinking Machines 2025 博文、Tinker distillation/SDFT 和 HuggingFaceH4 Space 的 2025/2026 入口。只有部分正文/搜索片段读过，**均不计全文，不把搜索到的速度/成本数字作为已核结论**。Thinking Machines HTML 已保存身份但未逐图通读，其余仅 URL/入口记录。采用现代工程配方前仍需全文与固定源码研究。

首次本地 .venv PDF 获取因缺 pypdf 在写入前失败，随后使用既有 bundled Python 的 pypdf/pdfium，未安装包。ACL layout 提取因旋转正文只留页脚，未计已读，改用 plain 导出并用 PNG 核表与公式。固定 commit raw URL 返回 404 后改 Git blob API，验证 Git blob 身份；没有因此切换来源版本。获取清单保留 acquisition-time 的 acquired-only 状态，后续真实已读状态在本笔记、逐页笔记和 freeze 中，未倒改最初获取事件。

冻结文件 `research/reading/distillation-primary-freeze.json` 保存全部产物、来源身份与实际范围。校验命令：`.venv/Scripts/python.exe -B -X utf8 research/distillation-primary-freeze.py --verify`。root 后续负责独立审读、1008 正文/实验设计、并站验收及私有备份。本文作者未改 docs/labs、其他冻结包，未 commit/push。
