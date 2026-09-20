# LLaMA 第一代：原报告与历史推理代码通读

维护日期：2026-09-20。原报告 `2302.13971v1`，27 页，SHA-256 `2e663675ae36ad12adb2f5a05281bac2747ecf8d23d92bedd9f937a89fee7136`。缓存 `.references/llama-family/papers/llama-1-v1/`。

实际范围：物理页 1—27 的全部提取文字逐页读完；含正文、致谢、参考条目、附录 A—D 和生成代码。实际查看 PNG 页 1—11、17—27，共 22 页；图 1—3、表 1—16 全部查看。参考文献页 12—16 没有逐页看 PNG，它们的文字已读；参考条目所指的其他论文与外链未因此计入通读。p19 代码另看 3 倍渲染局部，核清正负根符号。

历史官方代码固定 `meta-llama/llama@57b0eb62de0636e75af471e49e2f1862d908d9d8`（llama_v1 分支）。实际全文读 README、MODEL_CARD、`llama/model.py`、`llama/tokenizer.py`、`llama/generation.py`。这是推理参考实现，不是完整预训练仓库；未下载权重/tokenizer.model，未执行上游脚本或完整模型。

## 逐页笔记

**p1 — 优化目标。** 报告从固定训练算力的 Chinchilla 目标转向推理预算：较小模型训练更久，可能在同等能力要求下更便宜地长期服务。7B 学过 1T token 后仍改善，与训练算力最优规律并不矛盾。不能把“13B 在多数所列任务超过 GPT-3”扩写成所有任务或跨时代通用优胜。论文使用 publicly available 的措辞，不能据此推断每条数据的训练授权。

**p2 — 数据配方。** 表 1 按 token 抽样比例列 CC 67%、C4 15%、GitHub/Wikipedia/Books 各 4.5%、ArXiv 2.5%、StackExchange 2%；磁盘体积不是这些比例的分母。epochs 是 1.4T 运行条件，1T 运行只保留相同 sampling proportion。CC 用 2017—2020 五批，行级去重、语言识别、n-gram 质量过滤，再用 Wikipedia 引用网页与随机网页训练线性判别器。C4 的不同过滤形成来源多样性。GitHub 留 Apache/BSD/MIT 项目、去样板、文件级精确去重。Wikipedia 是 2022 年 6—8 月、20 种拉丁/西里尔文字语言，不包含中文。书籍重合超过 90% 去重；Gutenberg 与 Books3 的来源/权利条件应分别说。ArXiv 展开宏，去首节前文字、参考文献和注释；StackExchange 28 大站去 HTML，回答按分数排序。SentencePiece BPE、数字逐位拆分、未知 UTF-8 字符回退字节，是第一代说明，不能自动沿用到 3/4。

**p3 — 结构与训练。** 表 2 实际参数 6.7/13.0/32.5/65.2B；d=4096/5120/6656/8192，头数 32/40/52/64，层数 32/40/60/80。前两种训练 1T，后两种 1.4T。四行 batch 都是 4M token；正文“随规模变化 batch”不能覆盖表格的明确条件。Pre-RMSNorm、SwiGLU 的约 8d/3 支路宽度、RoPE；没有第一代 GQA 证据。AdamW β=(0.9,0.95)、weight decay 0.1、clip 1、warmup 2000、cosine 最低到最大 lr 的 10%。图 1 是 training loss，横轴十亿 token，不是 held-out PPL；33B 曲线有尖峰，不能说训练全程单调或据图猜重启原因。xformers attention 不存完整权重矩阵，选择性重计算保存昂贵线性结果，手写 backward；这些训练内核不在所读推理代码里。

**p4 — 资源与评测口径。** 模型/序列并行与通信重叠；65B 在 2048 张 A100 80GB 上约 380 token/s/GPU、1.4T 约 21 天，是报告条件，不是消费卡基准。选择题使用 completion likelihood 的字符长度归一化，OBQA/BoolQ 则采用条件概率比值；论文没有在此展开普通长度归一化的准确对数实现，正式推导需再核所引用评测代码。表 3 有非单调反例：33B ARC-e/ARC-c 高于 65B，65B WinoGrande 低于 PaLM；“多数优胜”不意味着每项都随规模变好。表 4 NQ 零样本 33B 的 24.9 高于 65B 的 23.8。

**p5 — 问答、阅读、数学。** TriviaQA 表 5 是 filtered dev 的 exact match；附录会解释与其他论文的 split 差异。RACE 是面向中国学生的英语阅读试题，不应写作中文阅读能力。数学比较同时含普通生成与多数投票；Minerva 额外有数学继续训练，不能只按参数大小公平排序。LLaMA 65B 在 GSM8k 超过 Minerva 62B 的说法须结合下一页的投票列，普通列并未超过。

**p6 — 推理预算和榜单。** 表 7 的 MATH 投票 k=256、GSM8k k=100；Minerva 540B 用 64/40，是额外差异。65B GSM8k 普通 50.9 < Minerva62B 52.4，投票 69.7 > 68.5，不能删去协议条件。表 8 HumanEval 是 zero-shot，MBPP 是 3-shot；pass@1 用 temperature 0.1，而 pass@100/80 用 0.8，不能据这几列反推一个固定采样分布。星号值来自另一论文图的读数。MMLU 较弱与书籍数据较少的关系在此只是作者推测，没有数据配比消融证明。

**p7 — 指令微调的证据强度。** 表 9 的 MMLU 5-shot 为 65B 63.4；一次按 Chung 等方案进行的 LLaMA-I 微调到 68.9。不是 RLHF 实验，没有公开完整搜索/多随机种子结果。图 2 的 SIQA 波动以及 33/65B WinoGrande 接近说明训练 loss 与任务分数并非一一对应；不能只挑持续改善的曲线教“越训越好”。本页也明确少数安全基准不足以覆盖全部风险。

**p8 — 图 2 和毒性测量。** 6 个子图的纵轴范围不同；同样高度变化不能视为同样百分点。紫虚线是 Chinchilla 参照，不能解释成训练目标或置信区间。RealToxicityPrompts 使用 100k prompts、greedy、外部 PerspectiveAPI；API 时间、抽样与其他工作不同，跨论文数值只是受限比较。表 11 的 65B respectful 前缀分数 0.141 反而高于 basic 0.128。caption 把 API 写作 PerplexityAPI，正文和脚注明确是 PerspectiveAPI；不据这处排字错误引入语言模型 PPL。

**p9 — 偏差不是单一数字。** CrowS-Pairs 比较成对句子，表 12 overall 66.6，不等于九类简单平均；没有类别样本数就不重算为宏平均。宗教类比 OPT 高 10.4 个百分点，与种族、残障等方向不同。WinoGender 通过语境内指代的候选 continuation 比较，gotcha 子集检查职业多数性别线索与语境冲突。作者关于来源的解释是推测，不是对 CommonCrawl 的因果归因实验。

**p10 — 真确性与成本单位。** 表 13 比较代词和 gotcha，子集难度本身是条件。表 14 TruthfulQA 由专门评分模型经 API 得到 truthful 与 truthful-and-informative；星号此处是交集标记，不是把两个独立比例直接相乘。能给出真实但空洞的答案，所以两列要分开。能源公式 GPU-hours×瓦数×PUE 得 Wh；碳排乘地区因子。这里统一用美国平均 0.385 kg/kWh 进行条件比较，不是每个数据中心的实际排放测量。开发过程 2638MWh 与单次最终训练要分开。

**p11 — 训练资源表与背景。** 表 15 采用 A100 80GB TDP 400W、PUE=1.1；表中 MWh 是能量，即使表头叫 total power consumption 也不能翻成“功率”。65B 为 1,022,362 GPU-hours；其他最终运行与研发总量不同。Related work 从 n-gram 平滑、RNN/LSTM 到 Transformer，再讨论 scaling laws 和学习率日程；只有引用条目和概述，不算把这些原文也读了。结语再次说明只是当前实验范围下的公开数据路线与未来计划。

**p12 — 致谢与参考条目开头。** 已读致谢中去重、训练稳定性、系统团队分工，以及 Austin/Bahl/Bengio/Brown/Buck/Chen/Chowdhery 等书目。可用于定位代码评测与统计语言模型背景；未跟读这些文献，不形成新全文条目。

**p13 — 参考条目续。** Chung 指令训练、FlashAttention、评测 harness、MATH/MMLU、Chinchilla、OPT-IML 等入口。本文自身指令数据细节很少，正式解释来源需回原始 SFT 材料；不从参考文献标题猜训练比例。

**p14 — 参考条目续。** AdamW、TruthfulQA、CrowS-Pairs、InstructGPT、Gopher、T5 等。注意本文对有些方法只是采用已有模块，不是作者提出；本书讲贡献时应把组合工程与新算法分开。

**p15 — 参考条目续。** 机制相关包括 SwiGLU、RoFormer、Megatron；评测包括 self-consistency 等。已读书目信息，不意味着原文方法全文已在本轮复核。

**p16 — 参考条目结束。** CCNet、可持续 AI、RMSNorm、OPT 等结束；至此正文引用列表完整读过，但外链未访问。

**p17 — 附录 A 和图 3。** NQ 使用 open-domain QA test 3610 问；TriviaQA 用 filtered dev，GPT-3/PaLM 原论文却是 unfiltered test，在线服务器不可用导致不完全同协议。生成用 greedy；首个换行、句点或逗号截断，然后小写、去冠词/标点/重复空白，以任一参考答案 exact match。图 3 是一例 few-shot context+target 格式，目标答案不应误拼进待答 prompt。可用来教“代码和停止规则也是评测定义的一部分”。

**p18 — 附录 B 的 57 任务表。** 全表及列标题已读/看图。LLaMA-I overall 提升并不保证每科提升：Abstract Algebra 34→31、College Chemistry 50→45；Computer Security 79→79。Chinchilla overall 在表 9 为 67.5、表 16 为 67.6，原文差异保留，不能擅自改为统一值。GPT-3 有些分组均值也与表 9 不同，正式正文只引用明确表号。

**p19 — 附录 C 基础模型生成。** 图上粗体区分 prompt：数列只给到 1,1,2,3,5,8，模型继续后附带了不成立的“最快增长序列”叙述。推荐信 prompt 包含开头称呼，不能把它算模型自行产生。二次方程代码的两个根确实一正一负（放大图确认）；未显示 import math，也没有 a=0 的退化处理，返回类型随分支改变。只作为生成样本，不能当经过测试的数值算法。

**p20 — 基础模型创作例子。** 虚构唱片与情景对话是在特定创作 prompt 下生成；不要把人物经历当史实，更不能从单个样例推一般真实性。没有报告这些展示样本的挑选过程与统计成功率。

**p21 — 跨时代人物对话。** 生成包含未经核实的历史说法。文体连贯与事实可靠分开；本书不搬运该样例作为事实教材，也不扩展调查无关历史细节。

**p22 — 附录 D LLaMA-I。** 太阳/冥王星对话仍含粗口，说明指令遵循和安全过滤不是同一训练目标。HTTP 与正则代码完整读并看图补回引号；请求成功处理/异常分支有限，正则 HTML/函数抽取不是完整解析器。图片里的代码是实际源码字符，提取文本的 `/quotesingle.Var` 是 PDF 提取伪影，不是模型生成了该字符串。

**p23 — 多轮棋类问答。** 展示可以响应“列表”“再给前两步”等追问，但后续具体棋步并不由此获得正确性担保。正式教程若要引用错误内容，须另核权威棋谱；本轮只记录这是未经本书验证的展示，不展开棋类调查。

**p24 — 长叙事和虚构设定。** 沙粒故事没有明确兑现百万年时间跨度，流畅文字与满足所有约束应分别评估。虚构动物解释是 prompt 指定的不真实创作，不拿它当普通事实问答误差率。

**p25 — 戏剧对话与邮件。** 两例展示任务切换与语气；邮件内容是模型生成的作品，不是本项目指令或真实发送授权，未发送任何消息。

**p26 — 多轮人物与公式。** 模型能回指先前名单，却把 c² 的文字说明写成光速而不是光速平方；公式字面正确不等于符号解释正确。这是本书逐符号解释的好提醒；这里只做阅读观察，不大段转抄。

**p27 — 模拟终端。** prompt 要求只给终端输出，模型仍添礼貌句；删除原文件后，复制文件大小由 8 变 0，与前面状态不一致。该“终端”是生成文字，没有执行工具；适合教文本模拟、工具执行与状态验证的区别。未运行这里的命令。

## 历史官方实现的具体核查

`model.py` 的 RMSNorm 对输入转 float 计算均方/rsqrt，再转回输入类型，最后乘可学习 weight；类默认 eps=1e-6，但模型通过 ModelArgs 传入 1e-5，不能只摘类默认值。RoPE 把相邻两实数视作一个复数，θ=10000；旋转 Q/K，不旋转 V。张量分头与模型并行本地头数分开；Q/K/V 均投影到所有查询头维数，这份 v1 是 MHA。SwiGLU 三个无 bias 矩阵，宽度先 int(8d/3) 再向上对齐 256；不是恰好 8d/3，更不是每路 4d。

每层预分配 `(max_batch,max_seq,local_heads,head_dim)` 的 K 和 V，`.cuda()` 固定了参考程序条件，随后 `.to(xq)`；不能直接当通用 CPU 训练代码。缓存保存旋转后的 K 与原 V，`start_pos` 决定写入位置，所有 key 长度是 start_pos+seqlen。attention softmax 用 fp32 后转回；block 是两次 pre-norm 残差。词嵌入与输出为两个独立模块，不在此处绑权。末层只输出最后位置 logits，且 forward 有 inference_mode，不能直接接完整 next-token 训练。

**v1 的多块 prefill 边界：** `Transformer.forward` 在 seqlen>1 时建方形 `(T,T)` mask，再用 `diagonal=start_pos+1`；当 start_pos>0 且 T>1，注意力得分最后一维是 start_pos+T，mask 却仍是 T，通常形状不匹配。原 generate 首次 prefill start_pos=0，之后每次只送一个 token，正好避开这一路径。这是固定历史实现的使用条件，不把旧示例写成任意分块缓存都正确；根代理 Lab43 已负责完整分块机制，本专题引用它。

`tokenizer.py` 由外部 SentencePiece model 取得 vocab/BOS/EOS/PAD ID；未取得二进制文件时不能仅据这段代码断言具体 ID。encode 可独立插 BOS/EOS，decode 委托 SentencePiece；BPE 训练过程不在仓库这三个文件内。

`generation.py` 对所有 prompt 加 BOS、不给 EOS，先处理最短 prompt 长度，使用 mask 保留尚未结束的长 prompt token。temperature>0 才采样，否则 greedy；top-p 按累计概率“此前总和 > p”过滤，保留跨过阈值的 token 后归一化。exact equality 时可能多留一个边界项，与常见 >= 实现需要区分。没有严格参数合法性/空列表/超长 prompt 检查。循环不因 EOS 立即停，最后才裁剪第一 EOS；返回包含 prompt 的解码文本。不能把“最终文本裁到 EOS”称作“推理立即停止并省下计算”。

README 明确是最小可改的推理例子，MP 表 1/2/4/8 是该权重分片/示例启动条件，不等于纸面上任何 13B 模型都必须两卡；论文提到 13B 单 V100 的精度、上下文和具体实现条件未完全展开。README 的 setup/download 命令仅读未执行。

模型卡说明权重是 non-commercial bespoke license，代码头则 GPLv3；权重、代码和训练数据开放程度应分开。卡明确每个规模只训练一个模型，预训练随机性没有多次复验。卡包含 BIG-bench hard/COPA 入口而报告对应表并无完整结果；卡的 ARC-e 为 76.7/78.1/81.4/81.5，报告表 3 为 72.8/74.8/80.0/78.9，条件差异未解释。正式引用指定原表，不把二者拼作同一版评测。

## 对本书的采用与剩余范围

采用：训练成本与推理成本目标、token 配比与磁盘体积、有效宽度和实现对齐、模型规模与每项指标非单调、评测 protocol、指令跟随与正确性差异。附录生成只用自己的缩小反例说明，不大段复制作品。

待核：论文长度归一化的对应 eval 源码；完整许可证文本如果成品需要具体使用条款；训练数据的可取得性/授权逐项清单；现代后续版本。参考实现不是预训练复现，报告没有训练原始日志和全部数据流水线，不将本文标成“已完整复现 LLaMA”。后续补记：Llama 2、Code Llama、Llama 3报告现已全部读完，详见各自primary笔记；本段其它未公开/未核范围仍保留。
