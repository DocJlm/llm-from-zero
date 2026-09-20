# Lab49 与907/908独立审校

2026-09-20，审校者 `/root/olmo_lab_review`。本记录覆盖未修改的v1冻结包。结论：固定配置的算法、保存结果、标签与梯度证据成立；发现一处配置传播错误需要有界修补、一句链式法则变量需要修订，并建议明确容量的物理槽位口径。没有发现需推翻实验设计或重新训练的错误。

root随后已明确授权单独修补任务。修补状态、归档、v2运行另写 `moe-mtp-repair-*`，不回改本审校所针对的v1冻结记录。

## 冻结身份与实际阅读范围

首先完整阅读 `moe-mtp-lab-handoff.md`、`moe-mtp-lab-freeze.json`、`moe-mtp-lab-author-review.md`、`moe-mtp-lab-predeclared.md`。逐项核19个文件的字节数与SHA256全部匹配；独立机制检查前后再核19项，均未变化。完整逐项结果在 `moe-mtp-independent-results-v1.json`，不能把哈希匹配本身称为阅读或数学证明。

两篇审校原稿：

| 稿件 | SHA256 |
|---|---|
| `moe-mtp-drafts/mixture-of-experts.md` | `e570a2dd436b4b920e96697837f705b5fb61f927c7af62d9b1e1acd327ca98cf` |
| `moe-mtp-drafts/multi-token-prediction.md` | `40ed0d907e5bc8d8782bbace971891671e856955f4d7210b3f111503ab48cee6` |

两稿全文及12道答案、额外辅助损失反例均读完，手核推导、数表和解释。全文阅读Lab49：`common.py`50行、`moe.py`87行、`mtp.py`257行、`scalar_oracle.py`211行、`run.py`210行、`check_examples.py`125行、`verify_saved.py`98行；以及完整config、requirements、README。完整阅读作者两份正文验证程序、`moe-mtp-lab-validation.json`，并读研究交接与source-reuse说明。保存report的379484字节由SHA锁定；没有声称逐个手读其中所有浮点梯度值，相关数值由本次新条件实验与已读的验证代码评估。

### 固定原始资料的实际有界回读

本审校不是Switch40页或MTP29页全文重读，不将已有研究者的阅读身份改成自己。

| 资料 | 本次真正读取 | 用途 |
|---|---|---|
| Switch v3 | 物理p5、6、7、8、29全部TXT | Top1原softmax门、容量/残差、辅助式与f/P、T5片段破坏目标、重派无收益的原条件。 |
| 固定Mesh TensorFlow `e6798a2610a2c2f4c4cd236d8214422cb1ecc00a` | `moe.py`380—423、1303—1442 | group_size容量、训练/测试因子、Top1门、group负载、容量前统计、exclusive cumsum与合并。没有运行上游TensorFlow。 |
| MTP v1 | 物理p2、3、4、5、13、15、28全部TXT；p3和p15完整PNG | 并列trunk/head/shared unembedding；图2detach梯度桥；削减trunk等参数对照；小模型/选择题负结果；表S2约3倍code greedy条件；表S5训练开销1.02—1.22；表S6继续训练；字节模型复制输出层例外。 |
| DeepSeek-V3 v2 | p9、11全部TXT | 偏置只改选择、原sigmoid affinity门、额外序列辅助项；递归教师输入、共享embedding/output、固定T分母和辅助深度平均。 |
| MiMo-7B v2 | p6全部TXT与PNG图2 | 预训练单MTP，后续新增并列head，均用基础h而非DeepSeek深度递归。 |
| Qwen3 v1 | p3全部TXT；另读p6但不据其榜单扩展结论 | 首发128专家/8激活/无共享专家的实际架构声明。 |

没有读取受限MTP训练/推测源码，没有运行正式模型，没有把原文参考文献等同全部被引论文已读。未重新取得当前外部网页，核查依据为已有固定版本。

## 必须处理的发现

### R1：分组辅助项没有使用配置中的alpha

位置：`labs/49-moe-mtp/run.py:56`。整组辅助项与解析梯度传入 `config["moe"]["auxiliary_alpha"]`，两组分别算再平均却使用 `moe.auxiliary` 默认 `.01`。

固定config确为`.01`，所以v1正式report和正文实际数值**没有算错**。但改配置后，report仍标注新alpha，分组值却不随之改变，会形成不一致的比较。README第28行谈到修改config后另存结果，第117行还谈及调整形状后设计合法输入；它没有专门教读者改alpha，却也不足以解释这个无声失效。

按root指出的疑点，本审校只提取并执行原 `run.py` 第56行的真实AST表达式，没有重跑整套报告。仅在内存把alpha改为`.03`，保持其他原数据：

| 量 | 实际值 |
|---|---:|
| 整组，按配置`.03` | 0.042529283908921536 |
| 原run分组表达式，仍默认`.01` | 0.02347010222693848 |
| 两组都显式用`.03`的正确值 | 0.07041030668081544 |

错误值小了3倍，还会改变读者看到的整组/分组大小关系。证据 `moe-mtp-independent-alpha-v1.json`，程序 `research/moe-mtp-independent-alpha.py`。建议分组两次调用显式传相同alpha，增加`.03`和`0`针对性对照；以新来源身份保存v2，不覆盖v1。这是root已授权的下一修补任务，本独立审校没有修改被冻结Lab。

### R2：最终辅助logit梯度正确，中间一句求导变量错了

位置：907草稿第305行。原句“对$P_e$先得到$\alpha E f_e/S$”。按上一式：

$$
\frac{\partial L}{\partial P_e}=\alpha E f_e,
\qquad
\frac{\partial L}{\partial p_{s,e}}=\frac{\alpha E f_e}{S}.
$$

因此建议改成“先对第s行的概率$p_{s,e}$求导，得到$\alpha E f_e/S$，再乘softmax导数并求和”。无需改最终公式、实现或实验数值。root已确认会在正式页采纳；本审校保留旧草稿原字节。

### R3：容量说明宜分清有效行数与物理group_size

位置：907第277行。目前将本地组容量讨论中的$S$称为“有效token数”，容易让读者以为固定Switch源码必然先数非PAD再分配容量。实际源码380—391行使用 `group_size_dim.size`，随后才处理nonpadding；这是路由组物理槽位数，未必等于过滤padding后的有效数。正文已经正确强调本地组、取整和最小值，可再加这一句限定。

这不影响Lab49：它先选valid行，再路由和分配固定容量，属于明确的原创教学实现。root已确认在正式页加口径说明。

## 新增的独立机制检查

程序：`research/moe-mtp-independent-check.py`。结果：`research/reading/moe-mtp-independent-results-v1.json`。Python3.12.10/PyTorch2.8.0+cpu，CPU float64，1线程；新案例seed14907写在程序中，未按输出选择seed。没有重跑原32项整套行为测试或原45312项Jacobian；也没有把作者已有检查改记为本代理新执行。

### MoE：换形状、初值与扰动方向

新建7行、d3、E5、m2的张量，参数和输入共96坐标。分别检查Top2原门、Top2重归一化、Top1容量1。与已全文审读的标准库逐专家oracle对照；该oracle由作者实现，本审校复用它，不能称为审校者新写的第二份oracle。

每种配置同时扰动全部96坐标，计算方向导数，并验证扰动前后TopK/ReLU区域不变：

| 配置 | 前向最大差 | 方向差分与梯度内积差 |
|---|---:|---:|
| Top2原门 | 2.22e-16 | 7.18e-12 |
| Top2重归一化 | 2.22e-16 | 9.00e-13 |
| Top1容量1 | 0 | 4.29e-13 |

另将原六行顺序置换为`[2,1,0,3,4,5]`，再恢复输出行号。容量2时，原行2原先溢出，置换后改为原行0溢出，输出变化仅在原行0/2。这直接支持正文“按输入顺序排队”的条件，也说明容量算子不自动保持任意行置换等价。

### MTP：新的文档打包和精确未来边界

新布局为3×7，包含前置PAD、文档间PAD、单token文档、跨batch重复使用文档号5。按连续文档逐格独立枚举得到偏移计数`[6,3,1]`，不是照抄原`[7,4,1]`。

两种结构也换用seed14907初值。标准库逐文档前向误差分别1.11e-16、3.33e-16；同时扰动并列544、顺序504个参数的方向差分误差分别3.11e-11、1.59e-11。

只改变一个anchor的$t+2$位置连续embedding：并列三个head的该anchor输出均不变；顺序主head和深度1不变，只有深度2变化，最大0.0997554619。另一行相同docID的输出不受影响。与原检查改$t+1$导致两个辅助深度都变化相比，这次把不同辅助深度的依赖界限分开检查。

单token文档的微批量没有任何目标；在完整批次有合法主目标并明确传全局分母时，该微批量贡献及全参数梯度为零。这与“整个批次没有主目标应拒绝”是不同条件，当前实现处理正确。

## 正文、资源与渲染审校

12道答案已逐项阅读并手算：MoE112/64/896、两种门权、slot和容量、Top1连续梯度、分组1对1.8、数学相同不等于时间相同；MTP7/4/1、1.7/5⁄3/8⁄3、每偏移微批系数、两种第三位置预测的条件信息、shared输出累加及lambda0、AA对AB。除R2中间变量外，未发现答案的实质算术错误。

资源说明正确区分局部参数集合、驻留权重、整个batch专家并集、logits字节、运行峰值和墙钟速度。544/504参数没有用来做等参质量排名；3072/1024字节只对应logits张量。论文表S5的2%—22%来自n2/n4与不同规模的真实表格，不是编造的训练测量。约3倍code greedy也与原表S2相符，正文没有称Lab49实现了推测cache或取得同样加速。

在作者KaTeX语法检查之外，新增 `research/moe-mtp-independent-render.mjs`，实际使用MarkdownIt、站点KaTeX插件及`checkMathOutput`渲染两篇：907为95式，908为102式，合计197式全部出现KaTeX输出；7+6个details对应12道答案和1个深入框。结果 `moe-mtp-independent-render-v1.json`。这不是VitePress全站构建或移动端验收。

审校渲染脚本第一次因Windows中文路径仍含URL百分号编码而报ENOENT；改用Node `fileURLToPath`后成功。该失败发生在本次审校工具，未读取到稿件前就停止，既不是正文渲染失败，也不是冻结文件变化。

## 交接与剩余范围

独立审校阶段仅新增本前缀脚本与记录，未改19个冻结文件、旧report、旧freeze、草稿或docs，未提交、部署。固定v1结果可继续作为真实历史保留；alpha传播应在随后明确授权的修补版本处理，R2/R3由root在正式页修订。

未做语言模型训练、optimizer更新、GPU测速/显存测量、完整推测验证、cache回退、多卡通信、gated上游源码核查或全站验收。不能用本次随机小张量通过检查宣称模型质量改善或速度提升。
