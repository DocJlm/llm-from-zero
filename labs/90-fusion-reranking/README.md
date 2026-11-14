# Lab90：候选融合以后，实际执行一次交叉编码重排

[返回课程：候选融合以后，怎样重新排列证据](../../docs/zh-cn/course/15-applications/fusion-and-reranking.md) · [实验入口](retrieval.py)

同一个问题先得到词法和向量候选，把每路名次逐项计入RRF，再让固定交叉编码器读取问题—段落对，保存raw logit和最终次序。没有调用生成模型，也不把排名或sigmoid当答案正确概率。

词法分数使用 Lab88 首次运行随包保存的程序快照。Lab88 后来修订了 JSONL 分行读取；Lab90 按原清单验证旧快照的字节数和 SHA-256，再加载其中的评分函数。

## 准备和运行

从仓库根目录执行，使用Python3.13。固定依赖针对Windows CPU，环境与GPU路线的差异另作实验条件，不能仅改安装命令就称同一结果。

```powershell
python -m venv .venv-rerank
.\.venv-rerank\Scripts\python.exe -X utf8 -B labs/90-fusion-reranking/prepare_model.py
.\.venv-rerank\Scripts\python.exe -m pip install -r labs/90-fusion-reranking/requirements-win-cpu.lock.txt
.\.venv-rerank\Scripts\python.exe -X utf8 -B -m unittest discover -s labs/90-fusion-reranking -p test_retrieval.py -v
.\.venv-rerank\Scripts\python.exe -X utf8 -B labs/90-fusion-reranking/retrieval.py --out labs/90-fusion-reranking/results/my-first-run
```

prepare_model只取六份固定revision的模型/分词文件。缓存已存在时核SHA，损坏原件拒绝覆盖，--check-only可只核本地。无需下载论文、运行研究采集器或准备旧Lab89的模型权重。旧Lab89完整向量和原文结果已随仓库保存，本实验回读它们。

重排模型为BAAI/bge-reranker-base，revision2cfc18c9415c912f9d8155881c133215df768a70；safetensors约1.11GB，另有分词文件和独立Python依赖。FP32 CPU，2线程、batch4、seed0、eval+inference_mode、eager注意力；32包版本和六文件大小/SHA都在config.json。

--out必须是新目录；重复--out、缩写--o或现存路径均拒绝。正式CLI的report仅在全部执行步骤结束后写出；若中途失败，已有诊断文件不等于成功报告。测试默认只核对结果，不覆盖仓库中已经保存的参考证据，可以重复运行。

若要另存自己这次的单条/批量比较，运行测试前把环境变量LLM0_LAB90_TEST_EVIDENCE设为一个不存在的JSON文件路径；保存仍为独占创建，已有路径会拒绝。仓库的research/results/application-rerank-model-sanity-v1.json是作者第一次实际检查的原始记录，不需要删除它。

## 哪些是回读，哪些真正重新计算

- 稠密一路：核191个绑定上游文件，重新核query/actor/index/policy/space/view、原文和完整候选覆盖；从已保存的all_scores取指定深度，还回读单位向量用math.fsum核原分数。不重复执行编码器。
- 词法一路：通过明确适配器调用Lab88原分析器和BM25实现，使用与稠密一路相同的Lab89允许资料对象。N/DF及空词项排除仍按词法合同计算。
- 融合：Fraction精确累加1/(c+rank)，缺席贡献0，两路同记录合并，单路重复拒绝；先按完整分数再按doc_id。共同允许集合和各路自身可检索项分别保留。
- 重排：实际加载新交叉编码模型，对送入池的完整原始问题/资料执行前向。按raw logit降序、doc_id升序返回。缓存按模型配方和原始文本对复用；同文不同权限记录仍各自查权限和保存来源。

本地样例actor_id不是真实登录系统；有文件权限的人仍能直接读取仓库里的教学资料。实验验证的是应用数据路径怎样保留访问边界，不声称把本地明文变成保密存储。

## 输入长度和空值

问题/资料最多4096码点；问题还受64个非结构token约束，继承的词法入口另要求不超过1024码点。原字符串不strip后改写，只用strip判断全空白。C0控制字符除TAB/LF/CR以及DEL拒绝；字面特殊符号保持并记录其原生ID、mask与位置ID。

XLM-R pair模板是<s>A</s></s>B</s>，总长512，only_second右截资料；不静默截问题。即使只有一对，也使用成对批量入口，避免空B在单条入口被当作不存在。空问题/空资料由应用明确拒绝，不让只有结构符号的序列混进自然语言评分。

每条pair保存截断前/后完整token、query/doc归属、mask、原生offset和原文字串。offset只是库报告范围，组合重音的规范化可能不能通过单个offset完整回溯；真正引用依据仍是保存的原件及其来源定位。模型原生位置构造以ID==pad判断，与attention mask不是同一规则，不为得到预期输出擅自改mask。

## 请求和产物

35请求含26个继承来源、8个浅/深对照和1个c0对照。主参数两路各4、入池6、交付3；浅池两路各1、入池2；深池最多32覆盖现有完整分数。Q09空问题、Q10控制字符、Q11过长问题明确拒绝；visitor为空。S0–S2标为历史，S3才是当前索引，当前状态入口和返回前视图都再核。

产物包括：

- inputs：本Lab源码/完整输入和191个绑定上游文件的字节副本。
- requests：每次完整请求、当前允许集合、词法逐词贡献、已存稠密全分数、两路实际榜单、RRF逐项贡献、入池/未入池、raw logit及最终列表。
- pairs：真正执行的原始问题/资料、token/截断、分数与实际batch的padding/position IDs。
- pair-diagnostics：固定三条实际/计划资料、长文否定尾部、字面特殊符号和Unicode案例；不是质量保证。
- invalid-results：47个完整错误输入和原状态/拒绝码/后状态。
- report：实际依赖、模型加载keys、计数、时间及每个其他文件SHA。

pair_tokenization_seconds包含新pair分词准备和查缓存的时间；forward_and_output_check_seconds包含模型调用、取出标量及输出shape/有限性检查。scored_pairs只计真正新算的文本对；cache_hits计已存在缓存命中，批内相同文本对只算一次。这个流程的端到端时间含回读密集向量，不是线上重新运行两个模型的服务延迟。

七组检查覆盖冻结输入/原分数、拒绝状态、RRF/特殊符号/截断、真实CPU单条与批量/重复、权限与同文、原件定位/旧版本、CLI。人工支持标签和expectations只供分析/检查，模型排序不读取它们。

training-design.json给明确五步训练设计，未执行。单label分类模型直接传labels可能走默认MSE；若研究训练，必须显式实现所选的组内CE等目标。多卡按完整问题组/文本对ID分片并重组，不能先各自丢掉候选再声称与完整排序等价。默认无云GPU或外部API费用。
