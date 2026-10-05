# Lab89：检索向量接口与实验设计草案

> 后续状态：本文件下方保留实现前设计。2026-10-06输入以e0bb6e6先冻结，随后实现并通过cf8a46七组检查、e52b7b一次真实CPU CLI与e898d1产物回读。当前结果、采用范围和未完成项见application-dense-lab-author-review.md及主progress，不能把下方历史“尚未实现”当最新状态。

2026-10-06，root。接续1507前三节、DPR/SBERT原文、真实tokenizer-v2与几何probe。**本文件是接口与检查设计；完整原始fixtures尚未落盘冻结，Lab89实现目录尚未创建，尚未模型前向。** 不因依赖/权重已准备就标实验通过。

拟目录 `labs/89-retrieval-vectors/`。默认仅固定BGE-small-zh-v1.5的小规模CPU前向和精确检索；无训练、付费API或云GPU。单卡/多卡是同一问题的扩展设计，不编耗时或实测曲线。

## 1. 要让读者实际追到哪一步

从原文出发，保存query与资料的编码输入、token IDs/位置、截断信息、最后层CLS、归一向量、逐维点积及排序，再回到Lab87来源与版本。三组证据分开：

- 几何输入：沿用已冻结手工向量，核内积/余弦/平方L2和非法向量边界，不评测“理解能力”。
- 真实模型：新造完整中文短资料与查询，记录实算分数与排名。标签用于解释支持关系与失败，不能把期待排名当代码输出，也不要求“dense一定赢BM25”才通过。
- 原资料集成：恢复Lab87已有reference-v1快照、调用其原访问入口；不advance、不重解析或改写旧结果。学习率修订、teacher-only/MIRROR、空访问集合继续生效。

## 2. 一份成对的编码合同

模型revision `7999e1d3359715c523056ef9478215996d62a620`；safetensors95827648B/SHA `354763b9b1357bc9c44f62c6be2276321081ed2567773608c0d0785b61d5a026`。tokenizer/config/vocab身份取已核manifest，主运行环境取32依赖锁；固定CPU、float32、eval、inference_mode，所有模型加载local_files_only=true、trust_remote_code=false。具体加载关键字与unexpected_keys政策在冻结实现前核当前库，不凭历史API猜测。

主路线无应用层trim/lower/NFKC；以原query.strip判空但不覆盖原字符串。query前缀固定“为这个句子生成表示以用于检索相关文章：”，资料不加；两端均用单字符串模板。max_length512包含前缀与CLS/SEP，right truncation/right padding。

pooling取最后层CLS位置，不用pooler_output；全部有效向量先检查有限数、长度512与原始范数，再L2归一。范数拒绝下限拟1e-12，归一向量范数允许误差拟1e-5；这些必须在fixtures中固定后才实现，不根据输出调到通过。

精确分数拟由保存的float32向量逐项转Python float，math.fsum累加点积；显示取舍入副本，排序用未舍入值，稳定次序为(-score,chunk_id)。不能把实现为float64累加的分数误记为某个Faiss float32原生返回值。

query/doc的recipe不同是合同本身的一部分，**不是要求两端输入配置哈希相同**。space_id绑定成对recipe、模型/词表/配置SHA、层/pooling、归一、dtype、库版本；另保留具体编码运行参数/批处理信息。不同文本映射各自绑定完整encoder_input SHA。

## 3. 空输入、特殊符号与截断

明确区分：

- empty_query：原问题全空白，不因加前缀以后有19token就当有效。
- excluded_blank：资料原search_text全空白，不编码为只有CLS/SEP的条目。
- no_content_tokens：非空原文可能被normalizer全部清除，例如只有NUL；实际有效内容token数为0，单列排除/查询拒绝原因。
- unknown_tokens：产生UNK但仍有内容位置，保留标记与原文，不能当空输入或“字面[UNK]注入”。
- literal_special：允许教学资料原文出现CLS/SEP/PAD/MASK等字符串，逐处标注原文字面；这不代表它们有系统指令权限。原始attention_mask必须来自tokenizer，不能以ID0自造padding mask。
- truncation：允许有限截断并在结果明确列出full/kept、overflow token/offset与对应原文；不把已截部分当看过。若query正文被前缀/长度上限挤成0内容token，给query_truncated_empty，不正常打分。

offset按实际Python码点保存；原件字节偏移继续取Lab87来源，不相互替代。模板token offset(0,0)不是来源片段。指令/正文的拼接边界需要标记，跨边界token不能强行归一侧。不要用decode重建原文。

search_text来自多段context/body拼装；保留Lab87原结构与search_text自身offset。若没有构造并验证完整拼装区间映射，就不能宣称每个token已经回到原件的准确字节段；读者仍可凭原chunk的body/context回查。实现阶段需要决定是否完整提供该映射，而不是输出未经验证的坐标。

## 4. 精确检索与访问入口

默认S3当前活动快照；历史阶段必须标记历史，不冒充当前。先校验input bindings、index_id、policy_id、space_id、view_id与actor，再调用原Engine.candidates取得允许集合。visitor无资料，不编码别人的资料后再仅隐藏显示。

允许集合中每个chunk保留各自来源，即使文本或向量相同也不合并ACL。可以按相同输入与space缓存前向结果，但权限检查不能被缓存命中短路；view_id仍绑定当前actor、允许chunk/原文身份、上游索引和policy。

从允许且可编码的资料精确扫描全部分数。与Lab88“没有共同词就不候选”不同，稠密表示通常对每个有效候选都有分数；默认返回min(k,N)，**没有已标定阈值就不把top-k称成命中或答案支持**。零/负分的处理与是否有阈值必须出现在接口合同里；不因低分就编造“无答案”判断。

ANN不作为默认依赖。扩展设计先保存精确top-k作算法召回参照，再换近似索引比较遗漏；ANN近邻召回不等于业务相关性。融合/重排属1508，不能在本章悄悄用额外模型把预期排名“修好”。

## 5. 原始fixture尚需逐项落盘

在实现前写完整原文和人工判据，不只列名字：

1. 同义改写、数字8/80、否定/未记录、近义但不回答、字面专名/ASCII大小写、重复文本不同来源的短资料组；每个query明确任务对象，不通过含糊问题制造唯一金答案。
2. query无前缀、显式lowercase、mean pooling等对照使用独立profile；不能混入主space索引，亦不能把控制变量以外的改变当同条件对比。
3. 继承17条分词probe有用的边界，补一个确实产生##继续子词的输入；目前learning_rate并未触发此分支。记录长尾“否”被截/未截的一对输入，而非只按长度猜。
4. Lab87当前learner/teacher/visitor允许集合，以及必要的历史更新场景；绑定旧输入SHA，核对原件不变。
5. 完整非法输入：缺字段/多字段/类型错/重复ID/非法k/旧身份/不合space/模型文件SHA不符/非有限向量/维度不符/零范数/错误mask/错误offset。数值数组异常走几何接口，不靠破坏真实权重模拟。
6. 相同输入单条/批量前向的近似一致、eval重复运行、恢复输入顺序；先固定容差。精确同分用同一保存向量或缓存副本构造，不能依赖不同batch浮点运算恰好逐位一致。

期待文件只供验证解释，不传入编码/检索核心。真实语义排序允许与人工相关预期不一致，必须保留并讨论；数学、权限、来源和身份不变量则应真正通过。

## 6. 产物与检查

拟保存：inputs只读副本/身份、runtime与model manifest、实际输入token轨迹、每条raw CLS与unit vector、全部候选逐维贡献或可重算完整向量、排名、支持关系逐例人工观察、原chunk来源、异常输入的真实错误与前后状态、最后报告的全部产物SHA。模型权重与venv继续忽略，不提交。

CLI必须输出新目录；配置/绑定错误在创建成功报告前拒绝；部分失败产物不伪装成成功。不要通过删旧结果重新运行来隐藏第一次失败。

必要检查分组：几何手算；真实tokenizer合同；编码形状/有限/范数和batch恢复；精确扫描与矩阵点积对照；上游ACL/旧索引拒绝；异常路径与源码/结果身份。作者读代码与独立审查分开记录；最终还要正文数字对照、静态、正式接入、构建与两宽浏览器验收。

## 7. 资源路线

CPU路线默认小语料、同一固定4层/512维模型、显式有限batch和线程数；先编码资料后查询，分别记耗时与缓存复用。真实峰值内存若没测到就留未知，95.8MB权重文件大小不能代替峰值内存。

单卡路线仅改变明确记录的device/batch/精度参数，保留相同输入/模型/评价；用实际显存测量探索batch与长度，不按显卡名称虚构吞吐。

多卡路线先区分资料独立分片编码与编码器训练：前者合并相同空间中的片段ID/向量并核无漏项/重项，后者另有跨卡负例、梯度同步与成本。完整训练设计列数据、采样、loss、假负例、验证集、停止规则；本章不默认租GPU执行。

当前下一步是把第5节完整fixture文件写出并先提交，然后实现。不得以本设计标题、依赖安装完成或权重哈希通过代替Lab89实跑。

## 实施后合同闭合

原始fixture为13文件：14份资料、12问题/人工支持关系、24请求、40异常、19分词边界、五profiles、24上游绑定与几何/依赖/身份期待。默认仍无训练与云GPU。

当前实现使用AutoModel.from_pretrained的dtype=float32、attn_implementation=eager、local_files_only与use_safetensors；保存position_ids先与arange512实值核对，实际loading_info无缺失/意外/错形状/错误。CPU2线程/batch4与数值容差在运行前冻结。

主路线已构造search_text的context/body/人工分隔符区间，并通过原件normalize边界映到原字节；验证时独立回切9858个token映射。lowercase改过文字的两份候选明确不映原偏移。未重解析Markdown、未切片或推进Lab87状态。

实现与实际验证均由作者完成。尚待独立复核及1507完整正文/六题、正式接入和网站验收；不因为本Lab检查通过就将整书Goal完成。
