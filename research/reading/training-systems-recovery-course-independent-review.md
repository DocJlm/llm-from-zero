# 1215 课程候选：独立审查

2026-09-21，审查者 `/root/sharding_chapter`，候选作者 root，研究作者 `/root/kl_independent_review`。本轮唯一写入本文件；没有修改候选、自查、交接、冻结研究、正式页面、Lab、上游缓存或 Git。

**结论：在声明的三份假想配置及固定 PyTorch 2.8 采用范围内，未发现阻断接入的资源计算或恢复语义错误。** 建议接入时补准两处直接支持论断的源码锚点，另有一处执行流程锚点可补。唯一代码块是有限控制顺序示意，不能升级为已经处理双异常、进程失败或完整应用恢复的程序。全部数值由纸面核对；本轮没有运行资源求值器、候选代码、旧 Lab、新恢复场景或模型。

## 1. 审查对象与完整阅读范围

下面八份文件均完整实际读完。候选按 1–240、241–420 行读；其余文件完整输出读取，没有将下载或哈希登记成通读。

| 文件（`research/reading/training-systems-recovery-` 前缀） | 字节 | 行数 | SHA256 |
| --- | ---: | ---: | --- |
| `course-candidate.md` | 30290 | 420 | `fc41906f229dd850a9b7be31a1703000d0112560d48115b71b949c02dd0dbf7d` |
| `course-author-check.md` | 2416 | 21 | `2615952f74cac66605fab19e2f3bf4a0a5bf1c780f1c87ee46218ad0fb59c2cc` |
| `course-handoff.md` | 1000 | 10 | `7c8d84e135b82a1b7be71b097925c9566bdf03ef9ff1140966a0cad90bd4a451` |
| `notes.md` | 13174 | 70 | `3c4f733881efd0557fd5ca2537db6964bff0416bb061209ea8ee06dec8377446` |
| `design.md` | 10390 | 103 | `398626ad98c92670dff61ca07aeb7404ccb8024625f59b6434640c68f450d272` |
| `design.json` | 4796 | 59 | `3a92ca31a1bc0a2b0521b761e5d1426003fdba860840b25bf08f7f113b8e8f80` |
| `reading.md` | 7821 | 59 | `57adda162526023ae673f754bd291742e1c178d58a24e62f91792c20d89c3713` |
| `root-intake.md` | 1418 | 11 | `cac4ea2fd183adc963d89a68840b881d4177499a1e7f989fec3821242d3a579a` |

以下行号均指上述候选身份。冻结 design 的结果仍为 null；候选中的纸面代入没有被当作设计作者执行过资源计算的证明，也没有回填冻结结果。

## 2. 需要补准的引用及非阻断边界

已先向 root 报告，未自行改候选。

1. **L248：请求 key 的严格性引用应补加载计划。** 当前句末链接 `stateful.py#L7-L39` 支持两个 Stateful 接口，却不直接支持“未请求的 data_cursor 不会被发现”。该结论正确；直接实现位于同提交 `default_planner.py#L453-L483`，尤其 467–473 行遍历请求的 `state_dict.items()` 并检查请求 key。建议补该链接，而非改变结论。
2. **L294：BytesIO 特例应补对应递归分支。** 当前 `#L334-L524` 可定位复制与 CPU 状态创建，包括零维 DTensor 的直接返回；BytesIO 保留原引用实际在 `_state_dict_utils.py#L117-L121`。建议增该锚点，或同时链接完整 `_iterate_state_dict` 的 74–203 行。正文已经将结论限定为特定对象分支，没有虚称污染实测。
3. **L236：实际计划/写入/finish 可加直达锚点。** 当前 saver 的 76–182 行包含保存合同和进入 `_save_state_dict` 的调用，实际 local/global plan、写入等待、finish 顺序在 `#L308-L379`。补这个锚点会让读者直接看到所述流程。此项是查阅便利性，不是技术错误。

另外两个边界已由候选正确注明，接入时应保留：

- L269–285 的 `finally: pending.result()` 解决正常退出/一般异常退出时漏等最后保存的问题，但没有实现“同时保留训练异常和保存异常”的完整处理。原异常发生后 finally 又抛出保存异常，后者会成为主要异常；Python 异常链可能保留背景，不能等同于应用已分类保留两份诊断。L287 已明确要求真实程序补充，两行等待示意不应作为完整故障处理成绩。
- 固定 saver 244–250 行还要求已初始化的异步保存进程组具备 CPU backend。候选明确说完整程序提供环境、不是独立多进程例子，因此这不是当前控制顺序的错误；若日后把片段扩成可运行教程，需要说明该条件及训练/后台保存的组与调用顺序，不能仅补模型函数便宣称可直接运行。当前审查未为此提出或运行新增测试。

## 3. 资源账的独立纸面核对

### 3.1 同一工作量与状态归属

L59–73 固定唯一参数标量数、对象数、分组数，区分共享名字与独立参数。N 为 2^20、K 为 16，四个等组；所有对象均可被两 rank 分片，且题目没有 tied、padding、额外 buffer。FP32 参数/梯度/两矩各一份，没有暗中再加低精度 master。每对象 step 是题设的 FP32 标量，不外推成所有 Adam 后端的相同位置和 dtype。

十次更新、每次 32 条序列、每条 128 个 shift 后有效目标，纸面得到 Q=40960。L63 明确“有效目标”而非原序列长度；L71 要求局部缩放与归约合成全局 mean，L73 保持初态与数据顺序。同一工作量允许比较本题资源，但不推出相同舍入轨迹或十步达到目标质量。

### 3.2 每 rank 状态与 C 的完整梯度暂存

L91–105 的 A/B 四份标量数组共 16 MiB，16 个 step 共 64 B。C 只将四份大数组除二，保留每 rank 16 个本地 Parameter 对象及 step，所以基础为 8 MiB +64 B。练习1的错误式将 step 也除二，恰少计 32 B。对象数与标量数的分母没有混用。

L109–117 每组 G=N/4，FP32 一组 1 MiB；本地参数 shard 保留时，完整 gathered 参数另加 1 MiB。C 的 2 MiB 工作区明确存当前组完整参数梯度和单独 RS 输入副本，两者各 1 MiB；RS 输出直接进入已预留的梯度 shard 容量。未拿 gathered 参数缓冲同时充当完整梯度，也未漏掉独立 RS 输入。

这是一种无组间重叠、无预取、无额外通信副本的明示逻辑安排，可成立。将所有梯度 shard 预留并和当前完整梯度同时相加是保守上界；不是断言各时刻所有梯度都已经产生。正文不声称真实 FSDP2 分配器严格按该布局分配。

L133–141 纸面表相符：A 为 26 MiB+64 B，B 为 22 MiB+64 B，C 为 15 MiB+64 B。额外 allocator/library/bucket/conversion 等被明确设为题目中的零项、实际部署未知项。没有将这三数称为真实 GPU 峰值。这个上界属于训练持有模型；后文 CPU staging 单独核账，不被“训练状态能放下”自动覆盖。

### 3.3 远端发送的分母与四组求和

L145–155 明确 D=bN=4 MiB，按每 rank 的远端发送计，不把接收再次相加，也不与全 world 总量混淆。P=2 时：一次 AR 两阶段共 4 MiB；一次 AG 或 RS 各 2 MiB。C 的两个 AG 和一个 RS 共 6 MiB，四组各只带 D/4，求和后才是上述完整 D。练习2不再额外乘四正确。

假设中 mean 缩放不新增同尺寸通信轮；本章采用全局 mean 合同但没有把 SUM/AVG 任意互换。L159 也保留了“减掉一次 AG 同时改变保留参数容量”的耦合，未拼接不同策略的最好列。字节不用于预测墙钟。

### 3.4 时间、吞吐和两组限制

L163–173 的 12/8/10 秒直接来自题设，区间包含所有设备占用至最终 checkpoint 成功，没有把初始化或保存等待悄悄移出；题设另无编译/预热/验证。Q 除这些假设时间，纸面为约3413.33、5120、4096目标/秒。全部设备整个区间占用，设备秒分别12、16、20，分时加入时需另求和的限制已说清。

L179–180 两组选择正确：容量24 MiB且墙钟≤11秒，A同时超容量和墙钟，B/C均可；容量24 MiB且设备秒≤15，A容量不符，B/C设备秒不符，因此无可行项。练习3把设备秒上限改为18后，仅B同时符合。64 B尾项不改变这几项严格留有余量的比较。没有据此推价格、能耗、利用率或质量等价。

### 3.5 保存载荷

L304–311 在更新完成且清理梯度后，只数模型和两矩以及 step：A/B每 rank 12 MiB+64 B，C每 rank 6 MiB+64 B。没有保留梯度的一份，符合保存边界。数据/RNG/应用字段仍必需但大小未给，不冒充完整恢复文件容量。逻辑本地载荷、节点 CPU staging 求和、去重后的全局文件占用明确分开。C不偷加CPU offload第四配置。

本节所有等式和数值关系只在纸面核，不使用 Python/JS 算术来求资源表，也没有执行公式字符串。

## 4. 恢复与接口结论

### 4.1 三层证据及更新边界

L184–200 的三层区分恰当：权重可推理、应用定义的逻辑训练状态完整、固定条件下有限续训轨迹相符。Lab73只保存往返和 alias 检查，不能变成续训证据；Lab67有限 S3→S5 也不承诺任意随机或多 rank 任务。这些历史事实本轮由已读研究记录继承，**没有重新读取原运行产物或独立复算其数值**。

L204–230 按归约完成、是否真实 optimizer 更新、scheduler/scaler、已提交数据、梯度清理定义边界。没有把 AMP skipped update 计成有效更新；不使用 scaler 时明确不适用。半轮累积需保存未更新梯度、微批进度与分母，正文不以一个 step 代替。prefetch 不等于已消费位置，练习4关于跳样本的解释成立；未加入新的数据恢复机制运行。

### 4.2 谁参与、谁最后完成

固定 saver 的 `save` 和 `_save_state_dict` 支持 L236 的全参与组、local/global plan、各 rank 写入与最终 coordinator finish 顺序。HYBRID_SHARD 选一完整组的特例没有被简化为 rank0 保存。filesystem.finish 729–750 行先建立 metadata 内容，写临时文件，条件 fsync，再 rename；若旧 metadata 存在还会先删除。候选 L240 用新的保存位置并限制为所采用实现，不声称任意文件系统崩溃原子性，处理准确。

只看 `.distcp` 或目录存在不能证明最终成功。L287 每个新 checkpoint_id 独立位置，不依赖默认覆盖保护；固定 FileSystemWriter 的 overwrite 默认为 True，候选没有相反宣称。

### 4.3 应用清单、名称层级和布局

L244–250 正确说明 Stateful只是两个接口，不会发现 scheduler/RNG/data_cursor。DefaultLoadPlanner 的严格性只遍历应用请求字段，不核一份不存在于请求中的“完整恢复清单”。教程 AppState 确实只有 model/optim，保存外层是 app；后面的普通推理例请求顶层 model。候选提醒保持 app.model 层级或显式转换，结论有原文支持，没有把静态衔接问题写成执行报错。

固定 load 53–245 的合同要求目标张量预分配、同组 key 一致，Stateful 前后各调用相应接口。planner按目标请求产生读取块且核全局形状。L242/L315 的“先建目标模型/布局/存储”与 L325/L329 的支持范围限制相符。tied关系需由模型定义建立并另核对象身份；值相同或名称存在不等于 alias 自动恢复。

L327 对 rank 专有 RNG/游标给出独立命名和归属的责任，但没有虚构默认去重保存每份同名不同值。若未来提供具体实现，仍须同时满足 load 的组内 key 合同；当前只是清单，不是现成 rank-state 序列化算法。

### 4.4 单 Future 与默认 staging

固定 async_save 186–294 的返回是一个最终 Future；268行 stage完成后再调用executor，292行按属性决定是否同步，294行返回。默认 FileSystemWriter继承 BlockingAsyncStager；其stage对普通Tensor创建CPU目标并以默认非异步copy路径复制后返回。L261–265既没有调用后来的双Future接口，也没有把 `_synchronize_after_execute=False` 单独等同于未完成复制。

候选先做下一次更新，再等上一份保存、再请求新保存，在**默认普通Tensor已安全staging**的范围内允许这样重叠。`pending`保存返回值；新的保存请求前等待上一份，finally等待最后一份。`done()`与`result()`区别、最终成功与缓存可复用边界均正确。是否cached并不改变这套最多一个待保存Future的保守顺序；默认未缓存时相邻保存实际可各有新buffer，正文不能被读成保证已发生缓存复用。

特殊对象分支在深读限定：BytesIO直接返回原引用，零维DTensor在CPU状态创建路径直接返回对象。因此普通Tensor的隔离不能外推到任意Python对象或全部DTensor。这里是源码观察，不是已经复现污染结果。只有源码锚点需补准。

### 4.5 world size 与有限轨迹

L313–329把张量重分片与全局batch/分母、数据分配、随机调用、归约顺序分开。新布局读到参数/Adam不保证scheduler、游标等齐全，更不保证逐bit续训。练习6只支持给定布局和范围的状态读取，要求事先定义有限参照和容差，结论准确。没有承诺跨版本、模型尺寸变更或任意TP/EP布局都兼容。

## 5. 本审查新读的固定源码范围

下面是本审查亲自读到的范围；均只读文本，未import。PyTorch提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7`；教程提交 `b5637fab3b5a7a0d5687ca8c865b9045428e03f0`。一次合并工具输出截断了planner/loader部分，已单独完整重读所列行段后才列入。

| 原件 | 本轮范围 | 用途及未读边界 |
| --- | --- | --- |
| `state_dict_saver.py` | 76–379 | save、async_save、Stateful转换、保存计划与收尾完整函数；未读前部 imports/deprecated旧入口，不追底层集合通信 |
| `staging.py` | 1–115全文 | stager合同、默认blocking与cache；不是其它stager实现通读 |
| `_async_thread_executor.py` | 1–39全文 | THREAD提交save及Future；未读PROCESS executor |
| `stateful.py` | 1–42全文 | 协议、两个方法、末尾类型变量 |
| `filesystem.py` | 729–758、912–976 | finish、metadata、公共writer及staging继承；未读完整文件、Reader、序列化或异常文件系统 |
| `_state_dict_utils.py` | 74–203、334–524 | 完整递归、copy、CPU创建与similarity；非整个文件或DTensor后台实现 |
| `default_planner.py` | 270–385、453–504 | DefaultLoadPlanner、默认local/global读取计划；未读save planner或chunk overlap完整实现 |
| `state_dict_loader.py` | 53–245 | load及内部读取流程完整；未读旧入口或后部key helper |
| `distributed_checkpoint_recipe.rst` | 69–97、130–142、245–263、299–316 | AppState、app保存/加载、顶层model例的采用段；仅选读，不把全文367行登记为本人通读 |

还用rg定位两篇教程关键词，搜索命中不另算正文通读。异步教程全文、官网正文/图、九份历史运行记录以及1211原实现阅读仍按研究作者的台账继承，本审查没有宣称亲自重新通读。`sources.json`只读开头元数据并解析定位采用条目的身份，不把整个源清单文字标成全文研究。

上述九个实际选读缓存的字节/SHA均与冻结sources条目核同：

| 原件 | 字节 | SHA256 |
| --- | ---: | --- |
| `state_dict_saver.py` | 14138 | `ec55593cfa87b9544ab050a7a77d7786455d377c3938c50e07956423900874d3` |
| `state_dict_loader.py` | 12428 | `dddef65f5e2b147b567435e75a6f25a9d461c663752d8a9a738a08c57743613a` |
| `staging.py` | 4958 | `fad178980b865e56ce9608ec7f9bf3a251ae754056752f003568b383c73c5783` |
| `_async_thread_executor.py` | 1365 | `51e1a10b24ba5c1f11bc794c36dab9b5c9ffeb9b08a7b9efd417f1ebb1cc6b09` |
| `stateful.py` | 1061 | `d5c2531ab3bf4cf15e4a0bb24213d80b0f3ba61fd08c945a7f2015831f6eedb2` |
| `filesystem.py` | 34192 | `12b316549d02728c494f291472c157587635159c2706fe2bddbfcf208e493898` |
| `_state_dict_utils.py` | 29277 | `5e767c12b298618349245bf6be89ba2d696df8c6f90ad145651cdd23eb9458c1` |
| `default_planner.py` | 26212 | `6583d2c93914ea13bfe2ee1d833d6371006c87dab0a137001738a23d9c415670` |
| `distributed_checkpoint_recipe.rst` | 13907 | `ea364bd829f7695d58c9c8c8a9af1c09f5070c8d1e9f21633830006530ce38e4` |

## 6. 实际静态检查与未执行范围

通过stdin运行仅文件读取、文本结构、AST、JSON、Markdown/KaTeX渲染和SHA的检查，没有写额外脚本或结果文件。

- gray-matter解析通过：ID `course-training-plan-and-recovery`、order1215、3先修与5related均存在。
- 当次正式页面加本候选共194个ID节点；候选无重复，所有先修ID存在且DAG无环。这里只检查frontmatter，不宣称重新通读194页。
- 4条正文站内链接、3条先修路径均有实际正式文件；7对details、6个精确“展开详解”，无异常控制字符。
- 从实际Markdown parser取得42个数学token，其中36 inline、6 block；逐式KaTeX `strict:error`、`throwOnError:true`通过。使用项目数学插件和`checkMathOutput`实际Markdown渲染也得到42个`.katex`。
- 唯一Python代码块仅`ast.parse`，语法通过；没有导入其中Torch，没有调用任何函数。设计JSON只解析结构，公式字符串未求值，结果null未改。
- 上述八份审查对象实际字节/SHA与候选作者/交接身份对应；九份采用缓存与sources身份核同。

**本轮为0候选代码执行、0资源汇总求值器、0旧Lab或verifier、0训练/模型/前后向/autograd/optimizer、0通信/多进程/GPU/计时、0checkpoint写入/读取/继续更新、0故障注入、0 `.pt` 反序列化。** 纸面数值核对不是设备实验，Markdown公式渲染也不是数值计算。

未做全站构建、手机/浏览器视觉、导航/搜索/书签、线上外链可用性或部署验收；未证明所有Python版本/平台、存储后端、并行布局或异常组合可运行。旧Lab成本与轨迹结论沿用记录，未新验证其原始运行。接入及建议的小范围补链由root处理；本审查文件完成即停止，不改其它路径。
