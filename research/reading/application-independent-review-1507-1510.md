# 1507–1510 与 Lab89–92 独立审阅

审阅日期：2026-10-06。工作目录：`D:\零基础入门大模型`。

## 结论与独立性

本次分配的四章正文及每章六道完整题解均已逐段读完，共 4,271 行、24 道题；四个实验的核心实现及 Lab91 重放入口均已逐段读完，共 2,391 行。结合实际原文、保存输入、向量、pair、资料包、原始响应、人工判读和指标产物，**没有确认 P1/P2 问题；确认一项 P3：Lab89–91 README 缺少返回配套课程的链接**。这不是全书验收、模型效果认证或所有上游资料的全文审阅结论。

我是本次独立审阅者，没有参与这些章节、夹具、程序或原结果的制作；没有读取既有作者审校报告或整合报告来代替判断，没有另派代理。人工语义标签是在读过对应原材料、回答和引用后核对；原始作者判读仍应保留其作者来源，本报告不把它改写成历史上已经独立盲审。

本次只新增本报告。不修改正文、README、代码、冻结输入或旧结果；不触碰 HANDOFF、进度、整合报告或第十六编；不 commit/push、公开、部署或打开书站浏览器。没有安装依赖、下载权重、初始化编码器、运行模型或付费 API，没有重跑旧测试矩阵或实验 CLI。小检查全部使用标准库、现有 JSON 和内存对象，stdout 返回结果；没有另建临时文件或输出目录。唯一一次导入实验模块是 Lab92 `evaluate.py`，调用其纯算术函数，没有构造 `Evaluation` 或调用 `run()`。

## 按优先级列出的发现

### P1

未确认。

### P2

未确认。

### P3-01：三个实验 README 尚未补回配套章节的链接

- 位置：`labs/89-retrieval-vectors/README.md:1–5`、`labs/90-fusion-reranking/README.md:1–5`、`labs/91-grounded-answers/README.md:1–5`。
- 证据：检查各 README 的全部链接/章节指向字段，前三份全文分别 53、59、70 行，均没有指向 `docs/zh-cn/course/15-applications/` 的课程链接。对照 `labs/92-rag-evaluation/README.md:3`，已有配套课程及执行入口链接。对应四章的 front matter `code` 字段指向的文件都存在，缺的是前三份 README 返回正文的路径。
- 影响：从实验目录进入的读者无法直接回到解释当前输入合同、公式和六题解答的章节；与本轮要求补齐实验互链不一致。没有发现它影响运行结果或数值正确性。
- 建议：只在当前三份 README 开头分别补上 `../../docs/zh-cn/course/15-applications/retrieval-vectors.md`、`../../docs/zh-cn/course/15-applications/fusion-and-reranking.md`、`../../docs/zh-cn/course/15-applications/retrieval-grounded-answers.md` 的说明链接；可沿用 Lab92 的“配套课程；运行入口”形式。不编辑 `results/reference-v1` 中保存的旧 README 副本，不为了互链重跑模型或改旧报告 SHA。
- 本次状态：仅报告，未修复；唯一允许写入路径不包含这些 README。

`docs/zh-cn/labs/index.md:20` 使用 `<ContentDirectory kind="lab" />`。本次只读其 1–20 行确认目录入口形式，没有检查全站内容注册或 UI，因此不额外编造“全站导航缺失”的问题。

## 实际阅读账目

### 1. 四章逐段阅读，不以检索命中代替全文

以下行号以本报告末尾记录的字节版本为准。读取采用 UTF-8，逐行输出带原始行号；搜索只用于定位文件和接口。

| 文件（前缀 `docs/zh-cn/course/15-applications/`） | 实际连续阅读区段 | 六题及解答范围 | 具体核对点 |
|---|---|---|---|
| `retrieval-vectors.md` | 1–230、231–572、573–805、806–1157；工具输出中被截去的 868–917 单独补读 | 1032–1047、1049–1076、1078–1093、1095–1112、1114–1131、1133–1157 | token/上下文/检索表示、CLS/mean、mask、两端前缀、归一化、内积与平方 L2、温度梯度、多正例与假负例、ANN 分母、空间/视图身份、原件映射、真实输出与训练设计 |
| `fusion-and-reranking.md` | 1–354、355–649、650–922、923–1059 | 953–970、972–989、991–1006、1008–1023、1025–1040、1042–1059 | 候选上界、RRF 缺席/同分/重复路线、分数尺度、联合输入、XLM-R 分类头、only_second、BCE/组内 CE、缓存与权限、保存分数、深浅预算的混杂因素 |
| `retrieval-grounded-answers.md` | 1–330、331–620、621–848、849–1129 | 994–1011、1013–1051、1053–1070、1072–1089、1091–1108、1110–1129 | Sequence/Token、后验及梯度、完整模板预算、原文/解码区别、材料包身份、重复/重叠引文、原字节与合成分隔、未知/冲突/partial、完成事件、人工响应边界 |
| `retrieval-answer-evaluation.md` | 1–275、276–546、547–772、773–926 | 774–791、793–826、828–850、852–878、880–899、901–926 | 允许范围与记录单位、P/Recall/RR/MRR 分母、完整宇宙 IDCG、线性/指数增益、未判断/无正例/失败、claim 与原子事实、人工语义汇总、oracle 四臂及题目单位 |

题解核对的具体结果：

| 章 | 六题逐题观察 |
|---|---|
| 1507 | ① 查询乘 7 后平方距离为 36、13、64，内积排序与余弦前提写对；② 温度变化没有更新权重，新增 100 个零分负例使分母含 101 个 `e^0`，正确；③ 510/491 内容 token 与 16 窗口截空规则一致；④ 文本、权限、pooling、同维异模型的失效范围区分正确；⑤ T05/T01 支持实际 8、T03 是计划、T02 属乙组，Q08 不应生成库内有据答案；⑥ ANN 2/3、float32 矩阵 2,048,000,000 字节、每片 top-k 的全局充分性论证成立。 |
| 1508 | ① 两路与复制路线的精确分数和稳定次序正确；② 单位变换翻转与 min-max 常数列处理没有冒充相关性判断；③ 上界是 `min(k,|F∩R|)`，并注明记录覆盖不等于回答正确率；④ 444 是 64-token 问题的预算，不冒充具体长尾案例实际长度；⑤ 相同文本计算可复用、来源与权限不可合并；⑥ 负例 BCE 2.126928、梯度 0.880797，三项零 logits 的 CE 为 log(3)、梯度为 -2/3、1/3、1/3，拆成单项 softmax 无学习信号。 |
| 1509 | ① F02 定位成功仍把计划当实际，R22 则先因 E03 不在包内拒绝；② Sequence 3/25、Token 147/625，前缀后验 6/7、1/7，目标责任 2/5、3/5，梯度 1/5、-1/5，推导前提明确；③ 192/193/359/360 预算与整条排除相符；④ 编号必须绑定包、T01 未入包不能回填、T10 权限不能绕过；⑤ R1 冲突不能平均为 9，也不能跨 R1/R2 补字段；⑥ length、错引和位置实验诊断分层合理。 |
| 1510 | ① 池 2/2、最终/包 1/2、P@3=1/3、RR@3=1；② 短榜仍以 k 为 precision 分母，宏 Recall 5/6、微 Recall 3/4、MRR 3/4；③ IDCG 包含没进实际前三的 C，阈值 2 不删除 grade=1 的等级增益；④ 完成空榜、全零标签、null 标签与未执行不同，空平均为 null；⑤ oracle 仍受 learner 范围约束且不能携带参考答案；⑥ 实际上游 15 个 query 中确有两开场白、一总结、缺选项 NOT 题与孤立 a) 项，不能直接当 15 道有效问题。 |

### 2. 实验实现与配置

完整逐段阅读的实现：

- `labs/89-retrieval-vectors/retrieval.py:1–615`：1–260、261–615；另读 `test_retrieval.py:1–154`，没有执行该测试类（其 `setUpClass` 会建真实编码器，测试 04/05 会前向）。
- `labs/90-fusion-reranking/retrieval.py:1–529`：1–200、201–529。
- `labs/91-grounded-answers/answers.py:1–528`：1–250、251–528；`replay.py:1–198`。
- `labs/92-rag-evaluation/evaluate.py:1–521`：1–198、199–400、401–521。

完整阅读配置/短输入：

- Lab89：`config.json:1–104`、`encoder-profiles.json:1–62`、`corpus.json:1–131`、`queries.json:1–103`、`FIXTURES.md:1–34`。T14 长串已看到完整正文；后续边界检查按原始字符串与保留 token 记录核对，不把重复字符扫描冒充语义阅读。
- Lab90：`config.json:1–148`、`training-design.json:1–71`；六个 `pair-diagnostics` 所指原输入及截断/字面 pad 的字段投影。Lab90 `corpus.json` 与前一实验同源，实际原文本轮按 Lab89 原文及重排记录继续核对。
- Lab91：`config.json:1–93`、`response-schema.json:1–120`、`template.json:1–19`、`generation-design.json:1–90`。`authored-corpus.json` 的十条记录逐条阅读；AUTH-LONG 只核其生成形态为 4000 个甲加否、长度与尾部，未把 4000 个重复字称为自然语言精读。
- Lab92：`config.json:1–104`、`metric-cases.json:1–210`、`review-rubric.json:1–16`、`generation-design.json:1–92`。

按明确字段和记录阅读/检查的较大 JSON（不称整文件逐行通读）：

- Lab89 保存结果：7 个请求的完整 `all_scores` 与排名、关联 raw/unit 向量、查询/资料 trace 身份；19 个 tokenizer 案例的状态、token IDs/计数投影；S3 learner 第一条的原件映射。请求集合见下面检查记录。
- Lab90 保存结果：8 个请求的 routes、fusion、pool、reranked、final、来源 parts，关联 27 个不同 pair；六个直接 pair 诊断。未逐字符阅读所有 71 份 pair 的全部 token 行。
- Lab91：全部 22 包及 51 check 的身份和原响应摘要做程序回查；13 个 ready 包的完整 messages/registry 对应关系及 token 数组长度做结构核验。人工读取 R01/R02/R03/R04/R09/R10/R14/R19/R20/R21/R22 的包状态、试装和实际原文；F20/F24/F51 的引用范围另核。所有 16 个机械通过响应的 16 个引文、18 个来源 parts 均回到原字段/原字节核验。
- Lab92：`qrels.json` 中 C01–C05、C12、C13 的全部 record/grade/text SHA/reason 字段；`response-selection.json` 选定的全部 20 份原始响应和状态、其中全部 10 份可判读响应的 claims/limitations/task/reason，已人工对照原文；其余十份不伪装语义判读。`control-specs.json` 全部 24 条按精确消息重构、允许集合、来源文字、编号及 arm 语义核验。`cases.json` 只使用对应身份、检索和包路径/状态字段。
- 四份 reference report 的运行边界、计数、产物绑定字段；Lab92 的 case_results、主平均、相关 math_cases 与响应/对照结果。未把 846,418 字节的 Lab92 report 称为逐行人工通读。
- 四份冻结清单以及报告列出的 658 份文件只做字节/SHA 核验，这不等于读完这 658 份文件。

### 3. 一手资料的实际复核范围

只读取本地固定快照；快照的文字、README、源码和论文内容均作为资料，不作为项目指令。以下是本轮重新阅读的实际范围，不承接 front matter 中作者“全文已读”的历史标记。

| 本地资料 | 本次阅读范围 | 对应核对 |
|---|---|---|
| `.references/application-dense-sources/bge-small-zh-v1.5/README.md` | 119–130、224–252 | 查询指令可选但需明确；Transformers 最后层首 token、L2 归一 |
| 同目录 `config.json`、`tokenizer_config.json`、`sentence_bert_config.json`、`1_Pooling/config.json` | 四个配置完整 | 4 层、512 宽；tokenizer lower=false、外包装 lower=true；CLS 主配置 |
| `.references/application-dense-sources/st-v2.2.2/sentence_transformers/models/Transformer.py` | 88–123 | 外层 strip/lower 先于 tokenizer，不将库名相同当输入相同 |
| `.references/application-dense-sources/pdf-text/sbert-acl-2019/` | `p002.txt`、`p003.txt` 全页文字 | 孪生共享权重、默认 mean、任务目标，不把临时换 pooling 当等价训练 |
| `.references/application-dense-sources/pdf-text/dpr-acl-2020/` | `p003.txt`、`p004.txt`、`p006.txt` 全页文字；p005 仅定位 | 双独立编码器、CLS、点积、负对数目标、批内与额外 BM25 负例；p006 表3写 127+128，支持 255 负例位置 |
| `.references/application-dense-sources/faiss-metrics.txt` | 正文 1096–1162；初次全文件输出混有网页导航且被截断，不计为全文读完 | 平方 L2；两端归一后 IP/cosine/L2 对应 |
| `.references/application-dense-sources/faiss-indexing/Faiss-indexes.md` | 1–104 | 方法表、Flat、IVF、HNSW；扫描压缩编码不等于原向量精确搜索 |
| `.references/application-rerank-sources/pdf-text/rrf-sigir-2009/p001.txt` | 全页文字 | 倒数名次，60 来自 pilot 并固定验证，不是通用最优定理 |
| `.references/application-rerank-sources/bge-reranker-base/config.json` | 完整 | XLM-R、12 层、768 宽、单输出 label、pad=1 |
| `.references/application-rerank-sources/transformers-4.57.3/modeling_xlm_roberta.py` | 1196–1226、1424–1446、1537–1560 | 单 label 默认 MSE；首位置→dense→tanh→输出；position IDs 按 input ID 的 pad 判断 |
| `.references/application-rag-sources/pdf-text/rag-2005.11401v4/` | `p002.txt`、`p003.txt`、`p004.txt` 全页文字 | Sequence/Token 乘加顺序、固定文档编码器与索引、Thorough/Fast 解码 |
| `.references/application-rag-sources/modeling_rag-transformers-4.57.3.py` | 1030–1088、1205–1215、1628–1665 | Sequence 对 token 求和后对 doc logsumexp；Token 先对 doc 边缘化；shift/padding/label smoothing 边界 |
| `.references/application-rag-eval-sources/trec_eval/` | `m_recall.c:1–77`、`m_recip_rank.c:1–51`、`m_ndcg_cut.c:1–131` 完整；`form_res_rels.c:103–133,266–282` | Recall 正例总数、首相关倒数、线性增益与完整理想等级数、score 降序/同分 docno 降序；未编译运行 |
| `.references/application-rag-eval-sources/ragas-pages/` | page-02、03、04 全页文字 | faithfulness 的陈述分母；answer relevance 的反向问题余弦均值；context relevance 的句子占比；WikiEval 人工比较边界 |
| `.references/datawhalechina/all-in-rag/code/C6/c6_response_eval_dataset.json` | `queries` 的全部 15 个键和值；`responses` 仅核数量为 15，未核其领域事实 | 五个题目单位缺陷确实存在，见下方具体 ID；不声称读完/核真配套回答 |

Datawhale 文件当前 SHA256 为 `79325d434ab4697bc457943c8ab6dbc25627ed7ed6436a14691e7f9278a392a8`。五个问题单位为：

- `005f4f96-be64-48ad-ab90-38066f27e553`、`43f7eea1-2b43-4a99-ab50-fba2dd3471db`：出题开场白。
- `2d2edcb3-3f47-4a73-94ff-459290b231c4`：题单总结。
- `ea03ffc2-674d-413a-9954-e708c4b0527b`：没有选项的 NOT 选择题。
- `242acbb0-4f32-4732-8cc0-6344f4e0f17c`：孤立 `a) Sea level rise`。

## 章节结论与实现、产物的对应

### 1507 / Lab89

1. `retrieval.py:165–199` 在原问题空白检查后生成 prefix+text 的完整 trace，用 tokenizer 的原生 mask/offset/special 标志，核右截断前缀关系；`226–280` 实际前向分支区分 CLS 与 masked-mean，再核范数和归一。对应正文 118–267，没有把 pooling 当成可随意更换的同义接口。
2. `408–465` 先核请求与 view，排除不能编码资料，再编码并用完整允许集合点积；`437` 使用 `math.fsum`，`455–456` 按未舍入分数/ID 截 top-k。当前说明没有虚构 ANN 执行。
3. 独立用 80 位 Decimal 从保存 unit vectors 重算 7 个请求的 79 个分数，转回 float 后最大差为 **0.0**；所查资料向量范数离 1 最大差 `1.0892477542157053e-07`，小于配置 `1e-5`。这验证保存表示与分数，不是重跑编码器或证明语义理解。
4. Q01 真实前四是 T05/T03/T01/T02；Q08 无支持仍返回 T08/T09/T04/T06，第一分数 `0.30694120073031944`；teacher-Q01 的 T01/T10 同分且分开身份；no-prefix-Q01 的 T01 升到第二；mean-Q04 的 T07 排第一。与正文 842–943 相符。
5. tokenizer 保存记录确有 `GPU gpu -> [101,100,9483,102]`；资料长尾 514→512、正文 512→510；带前缀查询 533→512、正文 512→491。这里只核已保存 IDs/计数，不宣称本轮重新分词。
6. `Lab87Corpus.locate:356–386` 区分 context/body/人工分隔，使用原件 normalize boundaries；S3 ADDED 保存分数 `0.6479184855684502` 与正文投影一致。lowercase 改文字时不伪造直接来源 offset，见 `442–452`。

### 1508 / Lab90

1. `fuse:125–139` 用 Fraction，缺席无贡献、单路重复拒绝、精确和后按 ID 同分排序。独立重构 8 条请求的全部 RRF 分数和次序，均相同；没有把正文手写三项榜单当作真实 lexical 路线。
2. `PairEncoder.prepare:162–208` 先限 query 非结构 token，再统一 batch-pair 入口、only_second 右截断，保存完整与保留 token；`score_pairs:235–279` 读取单标量 logits，未做 sigmoid 排名或加载 labels 训练。
3. `dense_result:344–375` 回读绑定 Lab89 成果并核 query/actor/view/space/来源与点积；`383–428` 现算词法、融合、池、真实 pair 重排及最终截取，交付前复核 view。源码支持“旧 dense 回读，reranker 曾真实前向”的区分。
4. 八条保存请求中引用的 27 个不同 pair，其 query、document、logit 与重排来源/分数均一致。Q01 最终确是 T05/T06/T03；deep 仍没有交付 T01；Q04 定义 T07=`3.6416139602661133`，实际值 T01=`-1.2196344137191772`。正文保留这些失败，没有美化为重排普遍改善。
5. 长尾诊断真实记录 538→512、只删资料 26 token、logit `-9.708252906799316`；字面 `<pad>` 在有效第19位置 ID=1、attention=1、native position=1。与原生 position ID 源码及正文说明一致。
6. 模型公式、BCE 和组内 CE 推导没有与“num_labels=1 默认回归”混同。五步训练、单/多 GPU 都标为设计，没有填充训练结果。

### 1509 / Lab91

1. `answers.py:341–359` 同时保存直接模板 IDs 与先渲染后编码路径的一致性；`366–412` 按整条候选试装、超限继续、保留 EID，不截断原文后假称完整送入。
2. 实際保存 R01 基底 193、最终 360；R19(192) 基底超限；R20(193) 无资料能入包；R21(360) 三条齐全；R22(359) 排除 E03，最终 302；R14 排除 AUTH-LONG 而保留 E02/AUTH-SHORT，最终 242。与正文和题解一致。正文 402 的“全放入 4286”属于前期单独探查，不能把 R14 单条试装的 4233 当作该句的反例；本轮没有重新执行那项探查。
3. `validate_packet:414–419` 除内容哈希外还核本进程 `issued` 集；`check:460–528` 先绑定外层身份、保留完成事件，再严格 JSON、schema、非空文字、registry 引用。所有机械通过结果仍为 `needs_support_review`、`deliverable=false`；响应本身的 answered/partial 不会变成自动验收。
4. 全部 51 个 check 的原字节 SHA/长度与原响应一致；全部 16 个机械通过响应的 16 个引文、18 个来源 parts 独立回查通过。F02 `[7,20)`/UTF-8 `[21,56)`；F20 第二次匹配 `[6,9)`/`[16,23)`；F24 重叠第二次 `[1,3)`；F51 三部分依次原字节 `[0,15)`、synthetic 无坐标、原字节 `[16,31)`，与正文相同。
5. F02 把计划写成实际、F03 借定义引用数值、F19 在有据的更新次数后补 batch32，均确实可以通过机械定位而语义不合格。此结果证明机械校验边界，不是 Qwen 实际犯过这些错误。
6. Sequence 与 Token 的乘加顺序、前缀后验、固定候选梯度都能与采用源码的边缘化方向对应；正文没有声称当前 Lab91 执行了 RAG 联合训练或 Qwen 生成。

### 1510 / Lab92

1. `score_ranking:114–144` 以 k 为 precision 分母、全部阈值正例为 Recall 分母、前缀第一命中求 RR、全部 grades 排 IDCG。二元阈值和等级 gain 分开。`score_set:157–164` 不给集合虚构 RR。
2. 对 C01–C05 的五阶段、k=3 共 25 张榜，本轮从原保存 routes/排名和 actor 内 qrels 独立计算，P/Recall/RR 的精确 Fraction 全部相同；80 位 Decimal 对数计算 nDCG 与保存结果最大差 `1.1102230246251565e-16`。
3. 主平均只有 C01–C03；C04 无正例单列，不混入预算变体 C08–C11。独立平均读数如下，与正文 710–720 及 report 一致：

| 阶段 | 宏 P@3 | 宏 Recall@3 | MRR@3 | 微 Recall@3 |
|---|---:|---:|---:|---:|
| lexical | 2/9 | 1/2 | 1/2 | 1/2 |
| dense | 4/9 | 1 | 1 | 1 |
| fusion | 1/3 | 5/6 | 11/18 | 3/4 |
| reranked / final | 1/3 | 5/6 | 5/6 | 3/4 |

4. 另作一个新的纯算术边界输入：`score_ranking({'only':1}, ['only'], 1, threshold=2)`，结果 Recall=null/zero_relevant_items、RR=0、指数 nDCG=1。确认正文“二元无正例不等于理想增益为零”的进一步论断成立，不依赖旧 H10 是否恰好覆盖它。
5. 人工核对全部 20 份选定原响应。10 份语义适用中的 7 份可接受、F02/F03/F19 三份不接受，与原文/整包/所引材料关系一致；F06 无 claims 的支持比例为 null，但其资料不足说明可完成该合同。F19 主 claim 单位 0/1，预声明原子单位 1/2，没有切换主指标分母取更好结果。
6. 独立按 template+问题+证据原文重构全部 24 臂 messages，逐条相同；支持项来自相同允许集合，保留材料的 EID 不变，无 reference_answer、qrels、manual-reviews 或期待名单混入。C01 oracle 为 E04/T01、E01/T05；C04 oracle 空；C12 保留两份冲突。所有臂仍为 `generation_executed=false`、`model_output=null`、`input_tokens=null`，不能报告干预收益。

## 实际命令与检查结果

环境：PowerShell；读取中文使用 `Get-Content -Encoding UTF8` 或 Python UTF-8；Python 检查命令统一为 PowerShell 单引号 here-string 管道到 `python -X utf8 -B -`。没有运行章节示例中的安装、模型准备、unittest 或实验主入口命令。

| 检查 | 实际调用/关键操作 | 结果 |
|---|---|---|
| 范围定位 | `rg --files labs` 后过滤 `^labs[\\/](89|90|91|92)[^\\/]*[\\/]`；`rg --files -g AGENTS.md docs labs research` | 确认四个实际目录；没有找到下级 AGENTS.md。初次文件清单过长被截断，只作定位，不记为阅读 |
| 根约定 | `Get-Content -LiteralPath 'AGENTS.md' -Encoding UTF8`，等待续输出读完 | 遵守最新用户本次“只写报告、不提交”限制 |
| 正文/源码通读 | `Get-Content` 读入后用 `for` 输出上表指定 `[start,end]` 原行号区段 | 4,271 行正文和 2,391 行核心源码连续覆盖，截断区已补读 |
| 报告产物核验 | Python 遍历四份 `report.json['artifacts']`，核 `len(raw)`、`hashlib.sha256(raw).hexdigest()`；前三 Lab 以 reference 目录解析，Lab92 以仓库根解析 | Lab89 157、Lab90 316、Lab91 171、Lab92 14，共 658 项；0 缺失/摘要不符 |
| 冻结输入 | Python 对 `application-dense-fixtures-freeze-v1.json`、`application-rerank-fixtures-freeze-v1.json`、`application-rag-fixtures-freeze-v1.json`、`application-rag-eval-lab-freeze.json` 的 files 核相同条件 | 分别 13/13/12/13 项全部匹配；不改冻结值 |
| 当前/保存源码 | Python 比较当前核心脚本与各 reference inputs/code 字节；对唯一测试差异用 `difflib.unified_diff` | 五个核心文件全部一致；Lab89/91 当前测试也相同；Lab90 当前测试新增可选输出函数，详见下段 |
| 保存向量分数 | Python `Decimal.from_float(a)*Decimal.from_float(b)`、prec=80，求和转 float，核完整 `all_scores` 与排序 | 7 请求、79 分数，max diff=0；范数误差最大 1.08925e-7 |
| RRF/重排链 | Python 对 routes 按 `Fraction(1,c+rank)` 独立累加，核 fusion、pool 截取、pair 文字和 logit、重排及 final 前缀 | 8 请求、27 不同 pair 全部对应；6 个 pair 诊断记录与正文一致 |
| 机械引文 | Python 从 checks/raw-responses/packets 读取原对象，自行枚举含重叠匹配、切码点/UTF-8字节、解析 json_pointer 或原件字节；未调用 Engine | 51 原响应绑定；16 机械通过对象的 16 引文/18 parts 全部相等；13 ready 消息与 registry、保存 prompt 对应 |
| 指标与平均 | Python 从 C01–C05 的原 routes/榜单和 qrels 建独立 Fraction/Decimal 公式；主平均按 C01–C03 自行计算 | 25 张 k=3 榜完全对齐；nDCG 最大差 1.11022e-16；主平均如上表 |
| 新算术边界 | `importlib.util.spec_from_file_location` 载 Lab92；仅执行 `score_ranking({'only':1}, ['only'], 1, threshold=2)` | Recall null、RR 0、nDCG 1；不读模型、不运行整套 evaluation |
| 24 设计臂 | Python 从原 corpus、qrels、parent registry 和 template 重构精确两消息，核 arm 集合、原文/EID与设计未执行字段 | 24/24 一致；没有执行 tokenizer 或生成 |
| README 互链 | Python 检查四份 README 的课程路径，同时定位全部 Markdown 链接与章节文字；读开头 1–5 行 | 89/90/91 缺回链，92 已有；仅形成 P3 |
| 原文资料定位 | 对固定 `.references/application-*` 路径 `rg` 定位后连续读相应源文件段；`rg --files --hidden .references` 仅用于找到指定 C6 数据文件 | 没有全仓内容阅读；源码/资料范围如上表 |

可复核本轮点积计算的实际核心语句（外层为上表所述 stdout-only Python 命令）：

```python
with localcontext() as ctx:
    ctx.prec = 80
    expected = float(sum(
        (Decimal.from_float(a) * Decimal.from_float(z)
         for a, z in zip(u, v)), Decimal(0)))
maxerr = max(maxerr, abs(expected - row['score']))
```

向量检查请求确切为 `toy/{learner-Q01,learner-Q04,learner-Q08,teacher-Q01,no-prefix-Q01,mean-Q04}.json` 和 `lab87/S3-learner.json`。重排检查请求确切为 `toy-learner-Q01-{main,shallow,deep,c0}`、`toy-learner-Q04-main`、`toy-learner-Q08-main`、`toy-teacher-Q01-main`、`lab87-S3-learner-main`（均在 Lab90 `results/reference-v1/requests/`，后缀 `.json`）。

RRF 独立检查的核心为：

```python
for route, ids in r['routes'].items():
    assert len(ids) == len(set(ids))
    for rank, key in enumerate(ids, 1):
        scores[key] = scores.get(key, Fraction(0)) + Fraction(
            1, r['request']['rrf_c'] + rank)
expected = sorted(scores, key=lambda k: (-scores[k], k))
assert expected == [x['doc_id'] for x in r['fusion']]
assert r['rerank_pool'] == r['fusion'][:r['request']['pool_k']]
assert r['final'] == r['reranked'][:r['request']['return_k']]
```

指标独立检查使用原 routes/有序记录，`positive={key for key,g in grades.items() if g>=1}`，`hits=len(set(ids[:3]) & positive)`，P=Fraction(hits,3)，Recall 的分母为 len(positive)、为空则 None，RR 从该前缀首次命中算 Fraction(1,rank)。等级增益的折扣另外用 `Decimal(i+1).ln()/Decimal(2).ln()`，理想榜采用 `sorted(grades.values(), reverse=True)[:3]`，分别线性与指数增益；没有调用实验的 score_ranking 得到这些独立对照值。

Lab90 测试文件差异不是模型产物失效：保存版本在测试结束固定写 `research/results/application-rerank-model-sanity-v1.json`，当前版本增加 `os`、`save_optional_evidence` 并只在 `LLM0_LAB90_TEST_EVIDENCE` 存在时写指定路径；数值断言和核心前向未变。本轮没有把旧测试的通过记录算成当前测试重新执行通过，也没有要求重写旧证据。

检查过程的非内容错误也保留：最初对 labs 文件清单、一次联合阅读输出及 Faiss 网页文字输出出现截断；章节缺失段已补读，Faiss 改读正文 1096–1162。尝试定位的 `labs/README.md` 与 `docs/zh-cn/course/15-applications/index.md` 不存在，随后使用实际 `docs/zh-cn/labs/index.md`，未把猜测路径不存在列为缺陷。第一次遍历 Datawhale queries 字典只显示了 ID，随后明确用 `.items()` 读完 15 个题干值；只后一次算题干阅读。

## 运行性质与验证边界

| 对象 | 已有产物表明的性质 | 本轮能确认什么 | 本轮不能宣称什么 |
|---|---|---|---|
| Lab89 | 固定 BGE CPU 编码、精确检索；83 编码、36 请求 | 源码实际前向路径、完整表示与排名绑定、所选分数可从向量重算；冻结产物未变 | 重新独立跑出了 83 次编码、训练/ANN/GPU 或跨平台一致性 |
| Lab90 | 旧 dense 回读＋真实词法/RRF＋固定 reranker CPU 前向；71 对、24 batches | 指定请求/27 pair 与源码/原文/分数一致；失败排名如实展示 | 再执行了模型、71 logit 的模型层逐值复算，或证据质量提升 |
| Lab91 | 真实模板/分词及机械协议计算；51 份作者固定响应 | 原始字节、完成事件、包与引文链；人为反例的语义缺陷 | Qwen 生成过这些文字、真实服务曾返回这些故障、线上鉴权安全已证明 |
| Lab92 | 标准库指标计算＋作者人工标签汇总；24 臂是设计 | 独立分母与算术、原文支持关系、设计输入隔离 | 7/10 是模型准确率、oracle 已提升质量、自动裁判已运行 |
| CPU/单卡/多卡训练或生成扩展 | 设计文档 | 参数、数据、分片与验证边界写得明确，未伪造结果 | 实际吞吐、显存、费用、训练效果或生产可用性 |

没有另建网络协议替身。本轮看到的 Lab91 envelope/event 是作者夹具驱动的有限协议重放，应继续标示作者固定输入；不能把这类 `length/refusal/service_error` 当成真实供应商接口观测。标准库对保存数据的重算属于真实计算，但不是模型执行。

## 未审范围与待办

1. 分配外的 1503–1506、1511–1514、第十六编及全站 UI/浏览器/移动端/搜索均未审。不重审 Lab87/Lab88 全章与全实现；只沿本次采用的来源映射、保存索引及调用接口追踪。
2. 没有重跑编码器、reranker、Qwen、RAG、tokenizer、GPU、训练、ANN、模型裁判、付费 API 或旧异常矩阵。已有 40/47/16/24 个异常输入通过数属于旧产物记录，本轮只查绑定、相关实现与采用输出，不能改写成新实测通过数。
3. 没有完整重读所有引用论文及页图、全部 model card、上游 Datawhale 教程/Notebook、ALCE 原文或全部 tokenizer 内部代码；实际重新阅读页/行已列明。Datawhale 的 15 配套 responses 没有回查 IPCC 领域原件；章节也未把它们当已核事实，这不构成本轮新缺陷。
4. 未逐行通读大型 report/所有 token traces/所有非法夹具；程序摘要核验与字段投影严格按上面的范围记录。Lab90 测试只读变化段；Lab91/Lab92 测试文件没有完整通读或执行。性能计时与单条/batch误差不由本轮重新测量。
5. 独立语义判断仅针对实际读取的教学材料与20份选定原响应，不扩大到其他生成回复或未见数据。没有使用这些已知教学题声称泛化、因果收益或统计显著。
6. 本轮审阅本身已完成。**仍待主作者处理 P3-01 三个 README 回链**；按授权限制本轮不修。真实模型/设备实验是原文明确未执行的设计层，不是必须在本次独立审阅中补跑的任务。

## 本轮主要阅读对象的字节身份

| 文件 | 行数 | 字节 | SHA256 |
|---|---:|---:|---|
| `docs/zh-cn/course/15-applications/retrieval-vectors.md` | 1157 | 67535 | `10e868ed82f56976e7b13ba2ca4c5fb74057ee6ba917b188ff28a1473d3af969` |
| `docs/zh-cn/course/15-applications/fusion-and-reranking.md` | 1059 | 60584 | `25ddda5fe9a386ffc96dfd123848b378be7418f7b78afe76aa69783164a2f496` |
| `docs/zh-cn/course/15-applications/retrieval-grounded-answers.md` | 1129 | 71301 | `5191ac6884f90c19a8d78e4ce6c167aa79e45f4720ead4ae92fda121f2c95df3` |
| `docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md` | 926 | 68491 | `fb11a9c4d620491b2c3a8da6b9526e13038c9df3cdea6d10f2061d9124946084` |
| `labs/89-retrieval-vectors/retrieval.py` | 615 | 33705 | `38e9ff6942634de599425219264d1b21bc558c6fcbf941daa38289f6f97de370` |
| `labs/90-fusion-reranking/retrieval.py` | 529 | 28753 | `d147570f554233b2da2511d7786d72273d459fedd92d18ec1d27cc901ea6f6f9` |
| `labs/91-grounded-answers/answers.py` | 528 | 28246 | `d5ea05d35219c861a4ed13c9a9ac59b0f639da8d4b29a280f50a4fa11734141c` |
| `labs/91-grounded-answers/replay.py` | 198 | 10104 | `f345d6bdaa7c83ce0b9518787a133d75fff56e2a13a2a6312cf8bb9c4ab1843b` |
| `labs/92-rag-evaluation/evaluate.py` | 521 | 31385 | `1b192824e488f87b8f8b5282bc2bc0a5aed87c10044e96816ee56907b061472a` |

报告自身字节数与 SHA 在写完后另行计算并随交接返回，不把自引用摘要写入本文件。
