# Lab89实现前冻结输入

2026-10-06，root原创教学输入。当前retrieval.py尚未写，模型尚未加载/前向；已有tokenizer-v2和手工几何研究结果并不伪装成未知。输入生成脚本是research/author-application-dense-fixtures.py，预期不供执行核心读取。

- corpus.json：14份完整短资料/边界文字，含甲乙丙组、数字8/80、计划与事实、未记录、同文教师副本、字面特殊符号、空白、NUL和完整511甲+否。原文不是训练日志。
- queries.json：12个完整问题及人工支持关系。标签说明谁支持什么，不是要求模型输出的排名；返回top-k不等于库里有答案。
- requests.json：24完整请求，含14个main actor/query请求、9个单因素profile对照及1个短窗口查询被截空案例。所有身份已按书面合同计算，不由模型输出反推。
- encoder-profiles.json：main、no-prefix、lowercase、mean、tiny-window五个profile；CLS是主路线。mean包括mask有效的特殊token位置，是改变训练提取约定的演示，不声称等同另一个训练好的mean模型。
- tokenizer-cases.json：继承原17例，新增gpuing（词表有gpu和##ing、无gpuing，期待真实ID101/9483/8221/102）与仅NUL；两条长文本按明确规则展开保存结果。
- geometry.json：继承已冻结的手工坐标，不称模型表示；只核数学边界。
- invalid-inputs.json：40个完整非法请求/快照/向量/mask/offset/JSON/绑定案例。@nan、@inf只在数值测试适配器转为非有限数，不支持在正常资料里执行任意字符串。孤立surrogate按JSON转义保存。
- lab87-inputs.json：24个已有源/快照/原件SHA绑定，继承12个阶段与actor请求/允许候选基准。默认S3，S0–S2是明确历史重放，不advance或改写原件。
- config.json与requirements-win-cpu.lock.txt：固定CPU float32/eager、2线程/batch4、32依赖及六模型文件；锁针对CPython3.13/Windows x64。其他平台需独立锁与验证。
- expectations.json：人工/算术/身份预期，只用于检查。原始CLS允许单条/批量绝对差1e-4、归一向量1e-5、单位范数1e-5；精确fsum与NumPy float64点积差1e-12。阈值先于模型运行固定。

## 身份与顺序

canonical JSON为UTF-8、ensure_ascii=False、sort_keys=True、separators=(",",":")、allow_nan=False。space_id为dense-space-v1：模型id/revision、按固定顺序的模型文件bytes/SHA（不含机器路径）、完整runtime与execution、完整profile。query/doc不同前缀属于这一个成对合同。

toy index_id为整个snapshot身份，policy_id为doc_id排序的doc_id/allow_groups数组身份，profiles_id为actors文件解析值身份。view_id为dense-view-v1：index_id、policy_id、profiles_id、actor、space_id，以及按doc_id排的所有允许候选doc_id/record_sha256/text_sha256。空白和NUL记录也进入view身份，之后才按编码有效性排除。

请求只接受actor_id/query/index_id/policy_id/space_id/view_id/top_k。先核shape、UTF-8字符串和k范围，再核index/policy、actor、space、view。身份失败不能被空查询绕过。valid请求若无可编码资料，优先no_searchable_documents；否则原问题空白为empty_query、规范化后无内容为no_content_tokens、窗口挤掉全部query内容为query_truncated_empty，其他有效请求为ok。

资料先过滤允许集合，再分词/编码。缓存按space/role/实际原文身份复用，不按权限反推，缓存命中不能代替每次访问检查。同文不同来源不合并；排序按未舍入(-score,doc_id)，零/负分不另设质量阈值。

## 加载、位置与产物

固定safetensors中含非持久的embeddings.position_ids。源码已确认当前BERT以arange512创建此buffer；执行时先核保存值等于0..511，只容许loading_info中这一已解释的unexpected key（也容许库自动忽略而不报告）；missing/mismatched/error均必须为空，不能泛化忽略其他缺权重。

主profile保留文字，可将token offset映到拼装search_text区间与原body/context码点。人工拼接分隔符标synthetic；lowercase对照若改变原文字，不将转换后offset伪装成原文位置。原件字节定位沿用Lab87已验证的原span；如细分token到字节，必须使用实际原文规范化映射，不能只累加猜CRLF。

保存每次资料/问题的完整编码输入与token轨迹、raw CLS/mean及unit vector、全部候选分数、稳定排名、来源、截断/未知符号诊断和实际运行参数。最终报告只在所有步骤成功后生成。--out必须是新目录；不接受缩写、重复参数或任意JSON快照恢复。模型权重/依赖不入Git，固定输入和实际结果入Git。

尚无独立审校。先commit这些输入，再写实现，不事后改期待来掩盖模型或程序失败。
