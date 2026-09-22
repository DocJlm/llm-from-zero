# Lab87设计v2：原文可回查的片段索引

2026-09-22，root。依据1505前三节、source-span-v1、已读规范/源码与17解析探针。当前只有设计、位置样例与合同核对；**Lab87目录尚未创建，完整索引没有实现或运行**。作者设计审视不是独立审查。

## 1．要实现的完整变化链

小型原创Markdown资料集，先全量建立S0，再以S0为基础产生S1/S2/S3。每次都保存不可变索引快照、变更清单、来源和缓存证据，并与同条件从原件全量重建的有效项逐值比较。无网络、embedding、模型、PDF/OCR或数据库服务；索引为真实可读取的JSON记录集合。

不是用修改时间判断更新，不从.references搬教程进索引。程序不读作者expectations来决定结果；运行次数与缓存命中从实际代码路径计数。

## 2．固定来源与输入计划

拟目录`labs/87-traceable-index/`：

- sources/：只含本项目原创UTF-8原件，保留CRLF/LF真实字节，按修订分文件，不覆盖。
- source-manifest.json：固定collection/doc/revision、文件相对路径、原始SHA、origin。
- stages.json：S0–S3明确列每个当前来源与访问策略，作为目标快照；变更清单由程序比较得出。
- profiles.json：教学actor到受信任访问组的映射，查询文本不得自行增加组。
- pipeline.json：normalizer/parser/chunker版本和配置、字节/块数资源限额。
- location.schema.json：与当前research的source-span-v1逐字一致。
- invalid-inputs.jsonl：完整坏输入或明确坏manifest/缓存变更，独立给出，不从简称“同上改一项”重建。
- expectations.json：作者事前列预期，执行入口不读取。
- index.py、test_index.py、README、requirements.txt。

拟七个初始逻辑来源：C01、MIRROR-C01、NOTES、TABLE、CODE、EMPTY、REMOVED。C01两版直接采用本次位置例子；MIRROR-C01用与C01-v1完全相同的字节，但不同doc_id且仅teacher可见，用于检查同文去重不能合并权限/出处。标题仍为C01，因为这是故意复制的材料，doc_id标识库中来源，不由标题猜。

NOTES包含同名标题的两节及超过窗口的中文段落；TABLE含有单位的表头、多行与转义管道；CODE含看似标题的代码行；EMPTY只有空白；REMOVED用于退出和重新加入。ADDED在S1加入。每份原件完整落盘并读过后才能冻结，当前不宣称上述内容已经存在。

| 阶段 | 来源变化 | 访问/规则变化 |
|---|---|---|
| S0 | 七个初始来源 | C01等learner/teacher可用，MIRROR只teacher |
| S1 | C01-v2替换v1，新增ADDED，移除REMOVED | MIRROR策略修订为deny-all；原始字节不变 |
| S2 | 重新加入与历史身份完全相同的REMOVED-v1 | 沿S1策略 |
| S3 | 来源与S2相同 | 改切片窗口/重叠，产生新pipeline身份 |

来源修订在本Lab为不可变绑定。同collection/doc/revision出现另一个raw SHA是revision_conflict，拒绝替换。重新加入已知相同修订可以恢复当前可见项，不能把它算作首次收到一份从未见过的原件。

## 3．文字与位置合同

utf8-lf-v1固定为严格UTF-8、拒绝BOM/NUL、CRLF/CR换LF、其余码点保持。BOM与NUL拒绝是本输入合同，非通用Unicode/Markdown要求。保留从每个归一码点边界到原始字节边界的B数组；不NFC/NFKC、casefold或strip整份材料。

行起点按归一文字的LF建立，加入EOF哨兵；不得使用str.splitlines，因为U+2028等与CommonMark行定义不同。所有偏移零起点半开区间。source-span-v1的整数值在Schema后转换为Python int，不接受bool，范围必须受实际源长度限制。

每个body/context位置对象完整带source、两级SHA、normalization、码点/字节起止和text。验证全部对象能对同一固定原件回切。拼接后的search_text没有单一连续原文范围，不填写假的start/end。

现有坐标脚本只用于样例核对；其中按唯一needle查位置的方法不能直接成为Lab分块算法。正式Lab从解析器map传递位置。

## 4．解析与切片规则v1

解析器固定markdown-it-py4.2.0/mdurl0.1.2，`MarkdownIt("commonmark", {"html": False}).enable("table")`。保存配置SHA与实际模块版本。解析器会自己归一换行，但输入已按同一换行约定处理，且NUL已拒绝，不让它无记录改字。

首版应用只采用顶层heading、paragraph、fence、table。其他结构先明确报unsupported_structure，不静默丢弃后宣称整个文档完成；后续若扩展列表/引用等，另读实际采用路径并加输入/映射测试。这个受限资料格式不宣称完整Markdown或任意PDF解析。

顶层标题维持层级栈，范围保留井号和真实行；同名标题靠位置区分。普通段落body直接回切完整源范围，不用token.content。代码围栏作为完整原子块保留，包含围栏本身，不执行；未闭合围栏是CommonMark能接受的输入，但本Lab拟拒绝为unclosed_fence以显式暴露资料质量条件。

表格按完整行分组，表头及分隔行作为单独context范围，body为连续数据行。列数不齐时显式报告table_shape_mismatch，不能让parser补空/忽略多列后假称每项信息都保留。计列采用固定4.2.0已读的`markdown_it.rules_block.table.escapedSplit`：先去整行边缘空白，再与原实现相同地去掉首尾空管道项，逐数据行要求与表头列数相同。明确它是内部接口/版本依赖，不复制成自称原创算法，也不宣称覆盖所有GFM实现。表格没有数据行时，body保留表头和分隔两行，context只含外层标题，不重复附加同一表头。

段落v1采用码点窗口，拟max_body_codepoints=80、overlap_codepoints=16；必需0<=overlap<max，步长为max-overlap。最后一块不继续制造空窗口。固定窗口是可解释基线，不保证词、字素簇或语义边界最优；长段记录window_split提示，加入组合重音边界反例。它不会切断单个Unicode码点的UTF-8编码，但可能切开多码点字素簇，不称实现UAX29。表格按行、围栏整体保留，单行/代码超目标长度时标oversize；全局原件字节上限仍约束资源。

max_body_codepoints只限制body，不是search_text或token上限。附加标题/表头后必须另计总码点/字节；未来接编码器再按真实tokenizer核输入预算。本Lab不加载分词器来编向量质量结果。

标题通常作为context；若一个标题节没有任何body，保留一个heading-only片段。实现时记录每个标题的范围、级别与当时父标题栈，先生成所有body，再按标题的逆源顺序补充尚未出现在body/context中的标题，补充时同时标记其父context已覆盖。最后按body源起点排序。因此父标题已作为子节context时不再单独重复，空标题节和EOF也不丢信息。

覆盖核对：每条有意义源行都应出现在body/context范围中；空白行可不成为检索片段，但原件与归一全文保留。未映射的非空文字（例如不在当前支持范围的链接定义）必须产生错误，不能无声略去。

## 5．记录身份与缓存分工

最终chunk至少含kind、body、context（每项有role和source span）、search_text、payload_sha256、pipeline_id、chunk_id、访问策略身份。context按源标题层级后表头的顺序组合；明确拼接算法，保持例子中的标题换行/空行，不从HTML重新提取。

chunk_id根据完整规范化描述生成：来源三元组及raw SHA、pipeline身份、body范围、context范围/kind。重复同名标题不会碰撞；不同来源同文仍有不同绑定。保留描述本身以检查身份，不拿哈希替代所有字段。

payload_sha256只对应最终search_text，供解释未来计算缓存；没有向量数据。原件内容变化导致来源绑定更新，即使某些body文字没变；解析计算可按raw SHA+normalizer/parser配置缓存，MIRROR可复用相同内容的解析结果，但必须重新绑定doc_id和访问策略。

切片缓存与解析缓存区分：S3切片配置变了，可以复用已验证解析结果，却不能沿用旧chunk边界。访问策略变化只影响可见性绑定，不能把它错判成材料未变而跳过权限更新。写入新的索引快照，不改旧S0文件。

index_id由pipeline和排序确定的全部当前记录描述生成，时间戳放运行report之外，不参与可复现内容身份。人工标签S0/S1只是阶段名，不冒充来源版本。

缓存装入必须核来源/config/数据身份，不能相信任意已有JSON写着hit。本Lab固定为cache_identity_mismatch时拒绝本次增量阶段，保留旧active索引；不自动复算并掩盖损坏。全量重建是另一次明确的构建，用于对照，也可作为后续恢复设计的输入。

## 6．当前访问过滤和删除

只对active索引构造candidate pool，再交后续1506/1507检索。actor身份来自profiles中的教学输入，组由应用查表，query字段不能自报teacher扩权。允许列表为空即deny-all；同文不同doc_id分别过滤。

普通查询不得把旧S0索引当当前版本绕过S1权限收回：入口须检查active index/policy身份，旧版本请求明确stale_index。历史记录用于独立审计路径，不能仅因曾经允许就继续对普通查询开放。

移除REMOVED表示从当前候选集合移除，包括所有派生chunk绑定；S0审计快照仍保留。这里没有宣称物理擦除全部历史副本。用户提出清除历史是另一种生命周期操作，不能把本Lab的逻辑移除当成那个动作已经完成。

全部数据为公开的作者样例。JSON文件中的权限字段和教学过滤函数不构成真实身份认证/部署隔离，不能据此宣称本地目录能保守真实机密。

## 7．构建原子性与输出

一次阶段转换先验证所有输入和依赖，再生成候选索引并检查完整性，成功后才把active指针推进；失败保留旧active身份，保存失败原因与输入身份。不得静默丢弃解析失败文档后发布一个貌似完整的新索引。

CLI拟为`python -X utf8 -B labs/87-traceable-index/index.py --out labs/87-traceable-index/results/my-first-run`；out必须不存在，参数不接受缩写/重复。source-manifest路径须解析后仍在固定sources目录内，拒绝穿越和指向外部的链接，不执行原件内代码。原件复制按bytes，生成JSON/文本显式UTF-8/LF，避免Windows隐式CRLF改变校验值。

产物保存sources副本、每版normalized全文与B映射、parse block记录、stage索引/chunks、updates、actor候选清单、full-rebuild对照、坏输入/坏缓存结果和最终report。report最后写，列全部非report产物长度/SHA、依赖版本和真实计数。没有“模型成功率”、伪造向量或成本曲线。

## 8．需先冻结的错误/边界矩阵

正常S0–S3之外至少覆盖下列完整输入。具体编号和原文须先落盘，再实现，当前不是观察结果：

1. 同逻辑修订不同原始字节；
2. 原件SHA不符；
3. 非UTF-8、BOM、NUL三类；
4. 目录穿越和外部路径；
5. end<start/越界/错误字节映射的缓存记录；
6. 同名标题两个不同位置与heading-only节；
7. 围栏里的伪标题、未闭合围栏；
8. 转义管道、短行/多列、只有表头；
9. U+2028行分隔差异；
10. 长段重叠与组合重音边界，overlap>=max拒绝；
11. 长代码/长表行oversize但受全局原件上限约束；
12. 解析器支持范围外结构和未覆盖非空源行；
13. metadata-only权限收回、未知actor、旧索引请求；
14. 删除后无旧chunk、重新加入保持历史身份；
15. S3配置变更不能复用旧切片；
16. 缓存损坏不当作有效命中；
17. 空白文件合法地产生零body；
18. 失败阶段不推进active指针。

六组有限检查：来源/映射回切；结构/切片/覆盖；版本/缓存与真实调用计数；增量对照全量；访问/删除/旧版本；CLI/原件与产物身份。具体检查直接针对上述行为，不为了数量重复旧Lab或只测实现自己构造的同一公式。

## 9．设计自审结论与未完成项

source-span合同与两版C01已实际核过；完整parser定位探针为独立前置证据。设计已经明确来源绑定与payload缓存、当前策略与历史审计、码点窗口与字素簇边界的差别。

表格计列、heading-only补全和坏缓存拒绝政策已在本版写明。下一步先完成资料集、阶段manifest与全原文错误样例，再实现。不得把目前的17解析输入或17位置核对换个文件名当作Lab87的完整测试。
