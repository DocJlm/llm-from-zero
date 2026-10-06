# Lab96统一应用合同v1

2026-10-06。本文与app.schema.json共同定义要实现的程序；冻结身份由input-freeze.json给出。冻结只锁定合同/输入，不是已运行的系统或实现完成。实际检查和修订另留版本，不修改冻结期望来迁就输出。

## 1. 用户闭环与运行边界

同一Python运行层支持CLI和本地Vue界面。操作者初始化一个工作目录，从包内课程资料开始，也可由可信本地命令导入自己的文本资料。新建任务后提交任意符合大小限制的问题，程序按当前资料范围实际检索，组装材料包，产出摘录或调用明确配置的模型，逐层核查，然后接受单独的保存/审核操作。历史读取不触发这些计算和写入。

这是单机、单一可信操作者的学习程序。owner来自工作目录配置，不能由网页请求、材料、模型输出自报。测试中的另一owner和私有资料均为构造输入，不是账号认证或磁盘隔离功能。API不开公开地址，不收费调用；操作本地文件的可信用户本来就能读取自己的数据库。

三种模式：

- extract：真实检索，逐字呈现选入片段，标“原文摘录”，不叫模型回答。
- generate：固定vLLM HTTP合同，真实原体与终态留存，机械通过后仍为待审稿。
- replay_fixture：作者提供的固定候选原件，经真实检索/组包后进入同一解析/检查流程；标“固定响应重放”。入口只在教学CLI/检查器，网页正常问答不提供隐藏重放。

完整候选都按Answer对象表示；extract的claim.text和citation.quote必须等于对应整段原文，不能悄悄概括。没有命中时，extract返回insufficient、空claims及说明；generate不发出模型请求，记录no_evidence。模型的insufficient也保留，不把它当资料已经穷尽的证明。

## 2. 字节、字符、JSON和身份

外部JSON先查实际体积，再严格UTF-8解码，拒BOM、重复键、尾随第二值、非有限数（含1e400溢出）、孤立代理码点，容器深度最多16。候选原体上限16384 B；前台JSON上限262144 B；可信导入文件上限2097152 B；模型wire原体上限1048576 B。JSON Schema之外还执行对应UTF-8字节上限；maxLength是Unicode码点数，不能冒充字节数或token数。

内部JSON规范序列化固定ensure_ascii=false、sort_keys=true、separators=(',',':')、allow_nan=false，然后UTF-8。摘要均SHA-256；原体摘要对实际保存字节计算，不对美化后的JSON计算。模型原答先保存，再解释；解释失败也保留在受限数据库中。

DocumentRevision.record_sha256只覆盖doc_id、collection_id、revision、title、text_sha256和course_path，不含创建时刻或摘要自身。index_sha256覆盖按doc_id排序的当前文档上述身份及chunker/analyzer/scoring配置；policy_sha256覆盖完整Policy。packet_sha256、draft_sha256、note_sha256覆盖各自对象去掉该摘要字段后的规范JSON，包含其实际关联身份；messages_sha256只覆盖两消息数组。不能把字典中现成的摘要当成已核原件。

调用者可提供request_id/operation_id用于去重，它们只是有限标识符，不授予权限。task_id、note_id同样不是路径。attempt_id、packet_id、draft_id、review_id由应用产生；测试输入只通过结果引用这些真实返回的ID，不预造“真实运行”记录。

同request_id/相同完整请求返回原尝试并按当前范围生成视图；不同内容报request_conflict。原尝试运行中或结果未知，也不自动重开。排队容量检查在新请求创建之前执行；已有相同请求的查询不消耗新队列位置。

每次尝试保存：问题与请求摘要、操作者/任务、配置/Schema/代码清单身份、资料/策略版本、检索与包、后端请求/原答、检查结果、真实阶段事件。发布包的代码/资源清单须按实际发行字节生成；本轮没有假代码hash。

## 3. 原创资料与当前权限

初始course-pack是作者原创的课程练习资料，body为实际检索原文，title不重复加入检索文本。每条资料包含稳定doc_id、collection_id、原始text和逻辑课程路径。导入只接受同一形状的文本，不执行Markdown/HTML/代码，也不联网抓URL；权限不来自文档字段。

工作目录Policy定义当前owner、允许集合、禁止文档、允许笔记/审核与单调递增revision。新任务owner绑定当前配置。HTTP不提供改Policy的接口；可信本地命令须持写锁并用预期revision更新。参数里的集合只能缩小允许集合。

DocumentRevision中的revision由应用管理，从1开始。同doc_id在相同集合的相同title/text/course_path导入为无变化；内容或元数据变化产生下一revision，旧原件留存。换集合不是隐式迁移，须拒绝并要求新doc_id。重复doc_id、未知集合和导入包越界整体拒绝，不部分导入。每文档最多16384码点、65536 B；最多64当前文档、总体UTF-8不超过1048576 B。

资料正文原始字节及其SHA与规范记录SHA分开。索引身份绑定当前可搜索文档修订/摘要与chunker/analyzer/scoring配置。策略先过滤，再在允许片段集合内统计N/df/平均长度；不把私有资料数量或摘要泄漏进读者检索结果。

历史中的旧原件留在受限数据库供操作者诊断；常规CLI/show与网页再次显示前核当前owner、集合/禁止文档及修订。撤权时整体隐藏受影响的包/原答/笔记内容，只给该任务允许显示的状态及redacted标记；旧修订仍可读时明确historical，不能冒充当前资料。保存旧草稿要求当前修订逐一相同，否则source_stale。

## 4. 真正的检索和材料包

按两个连续换行分段，忽略空段。每段按最多600个Unicode码点切成连续不重叠片段；换行位置从原text算，不先strip整份原文。保存半开区间[start,end)，text必须等于原文切片。片段编号按原文起点递增，evidence_id形如doc_id:r1:c0；字面相同的编号不替代packet_id/修订/摘要校验。

词法分析采用Lab88已读的规则：仅ASCII英文转小写；英文模式[A-Za-z][A-Za-z0-9_]*、数字模式[0-9]+(?:\.[0-9]+)?；U+4E00–U+9FFF按冻结词表最长匹配，未匹配退到单字；其他字符分隔。不做NFKC、词干、同义词或向量编码。词表和规则在retrieval-config.json，不能随测试结果调词再覆盖冻结版。

统计单位是非空token片段，只有允许集合参与。查询term排序去重，使用正值IDF：

`score = sum(log1p((N-df+0.5)/(df+0.5)) * tf*(k1+1)/(tf+k1*(1-b+b*length/avg_length)))`

k1=1.2、b=0.75；有匹配才进入榜单。分数降序，同分按doc_id、revision、start、end升序。用完整浮点值比较，显示舍入不参与排序。没有可检索片段、问题无可分析term、没有命中分别记录，不虚构最相关资料。

top_k为1–6，最多取6个片段；按排名完整选入，材料总UTF-8不超过12000 B，完整两消息规范JSON不超过24576 B。任何缩减只去掉最低排名的完整片段并记录drop原因；剩0则no_evidence。固定system消息和user对象模板随包提供，user对象含原问题与evidence数组。来源文本永远在资料字段内，不能升为system或工具授权。

vLLM额外执行/tokenize预检，完整输入+512不超过min(8192,server_max_model_len)。最多6次预检，每次去掉一个末尾片段；最小单片段仍超限则input_budget，不发送生成。无默默截断，不把字节限额换成token限额。最终packet保存完整消息及服务token预检原件关联。

## 5. 原答、机械检查和语义审核

Answer只允许answer_type、claims、follow_up。摘录最多6条claim以容纳完整6个选入片段；模型/固定候选按ModelAnswer限1–4条，每条text最多800码点、1–3条引文。insufficient必须claims=[]且有非空follow_up说明。引文只有evidence_id和quote，不能提交新的来源、URL、权限或保存指令。

检查顺序：后端终态/身份与预算→严格候选解析→相应Answer/ModelAnswer Schema→包绑定→引文定位→当前资料范围/修订。quote须是该已发片段的非空原文子串；记录所有匹配区间，不擅自给不唯一文本选一个“证明位置”。不存在、被排除或来自另一包的证据拒绝。原文中出现一段话不证明claim.text被它支持。

Check对象逐层保存passed/rejected/not_run、明确code和所核输入摘要。只有全部机械检查通过才生成可保存Draft。失败原体可诊断，但不能由“保存为草稿”绕过结构或权限。通过的model/fixture草稿语义初始为unreviewed；extract为not_applicable，表示没有模型生成主张，不是全世界事实已核实。

人工Review与候选/材料版本绑定，逐条claim给supported/partial/unsupported/unknown及理由；不能用作者题标签自动审核任意新回答。所有主张supported才为supported，出现unsupported优先为unsupported，否则partial，再否则unknown。insufficient没有主张，审核应选not_applicable并给说明，不能用空数组算“全对”。审核变化不改写原答或机械记录。

extract不接受模型主张式Review，其状态为not_applicable；model/fixture的claim_reviews须恰好覆盖每个索引一次。笔记保存时的saved_review_state是历史快照；后加审核可另外显示为最新审核，不偷偷更改旧笔记修订或该快照。

## 6. 笔记是单独的受限写入

SaveRequest指向task_id、draft_id、目标note_id、预期笔记revision、operation_id、title和读者annotation。新笔记预期revision=0；更新须等于当前值。保存复制不可变候选、证据身份、审核状态，并把annotation明确标为读者输入；自由注释不自动继承候选的“支持”判断。

当前owner必须拥有任务、草稿和目标笔记，Policy允许写入，草稿仍可见且引用当前修订；这些都在同一写事务重新检查。笔记更新与操作回执一起提交。相同operation_id/相同请求摘要返回原回执但仍核当前可见范围；相同ID不同请求报告operation_conflict。权限变化后不得借旧回执发起新写入。

同一操作的实际提交和前端有没有看到提示是两件事。失败若确定SQL事务回滚，记not_committed；提交后回执丢失，调用者先查询原ID，不能自动换ID重写。重新打开数据库可查到原回执时，恢复显示committed，不额外递增笔记修订。无法取得可信记录时保留unknown。

## 7. 实际阶段、期限与中断

阶段request、allowed_view、retrieve、pack、tokenize（仅generate）、generate/extract/replay、check、persist；保存和审核各为独立操作。start/end事件从实际入口发出，有单调seq、UTC微秒、同一process_instance的monotonic_ns及状态。未开始阶段不补事件；耗时用同一进程时钟差。总墙钟从接受到父进程收尾，不能把嵌套阶段相加冒充总延迟。

单次运行停止期限180000ms（包含排队、检索、预检与生成，不包含用户之后保存）。父进程在每段本地工作前后及资料遍历中检查单调时钟；网络由它拥有的有限子进程处理，socket阻塞等待至多min(10000ms,剩余预算)。父进程最多每50ms检查网络子进程/取消/总期限，达到期限则停止接受成功并终止网络子进程，记录实际退出确认。后端清理状态保持unknown，除非另有服务证据；本地进程退出不说明GPU计算已取消。父进程保存中断状态的有限收尾时间另记，不谎称所有机器上精确180秒硬实时停止。

服务单个活动任务、至多4个排队任务；排队时间计入180秒。CLI与服务写入互斥，只读show/history可在服务运行期间访问。后台任务进入终态后，页面以同一个attempt_id显示结果，不靠定时器模拟百分比。详细互斥/恢复见PERSISTENCE.md。

## 8. 检查与完成要求

作者案例在fixtures提供完整请求/动作/原件和期望理由；运行层不能读取expectations决定答案。错误案例原体保留原始坏字节，不自动修复。

随包的data/replay-fixtures.json只为显式replay_fixture模式提供标明作者构造的原件；普通extract/generate绝不读取它。回归用的执行步骤、效果断言及语义答案仍留在fixtures，不装进普通运行包。动态结果引用只由检查器在指定ID/摘要字段解析，传进运行层的始终是完整普通请求。

独立发行包须在脱离仓库的目录安装，用临时新问题实际走通CLI与Vue检索/材料/草稿/笔记/重开；查询不能限制为作者case_id。正常工作还应能导入新文本、处理权限或修订更新、只读查看历史和明确创建新的重算attempt。模型替身只验证协议，真实模型实验与资源范围另列。

本合同的Schema验证只证明形状。引用关系、事务效果、权限更新、实际期限、归档完整性、页面交互与语义判读均需要相应实现/执行证据。本文没有把未完成部分删去或算作通过。
