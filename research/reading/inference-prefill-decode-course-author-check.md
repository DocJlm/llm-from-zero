# 1302 作者检查与实际范围

日期：2026-09-21。状态：完整研究候选已稳定，作者静态检查完成，等待根任务接入与网站验收；不是已上线章节。本记录不改原论文研究、Lab43或任何已冻结包。

## 1．候选身份及本次写作范围

- 候选：`research/reading/inference-prefill-decode-course-candidate.md`。
- 标题《第一个字出现前，程序在忙什么》；`id: course-inference-prefill-decode`，order1302，kind course，part第十三编 · 推理与端侧部署。
- 最终正文39568字节、638行，SHA256 `0767ac3fcf5197b6e3d22243d2a6afa47d55097c3afb23bdebc33deac4679a4c`。
- 11节含6道完整详解；普通成功路径一段伪代码，另3个text代码块只是位置标签、给定配置和已有文件路径，没有声称能直接运行的API例子。
- 题材是输入形状、前向计算、缓存读写边界、Roofline与请求事件。1303的缓存位置语义/静态动态分配和1305的完整调度指标不在此另写一整章。
- 未来正式路径为`/zh-cn/course/13-inference-deployment/prefill-and-decode`；此次没有写docs、catalog或Git。1301作为第一先修由root整批接入时补，候选没有编造其已存在链接。

## 2．实际阅读，区分本轮与继承

| 来源 | 本次实际范围 | 采用及边界 |
| --- | --- | --- |
| `research/curriculum-inference.md` | 本轮完整读取1302、1303接口段；先前1304任务已有全篇阅读，本轮不另记整篇重读 | 1302只讲计算阶段与成本，1303讲缓存语义与容量，不让词表输出或外层ID长度替代实际forward宽度 |
| `inference-request-lifecycle-notes.md`与`-reading.md` | 本轮完整读取；收尾工具另显示部分内容时出现输出截断，该次显示不另外计全文 | 继承1301的单路、模板、采样、EOS/长度与文本层边界；他人源读台账不计为作者自己的全文源码阅读 |
| 903 `shared-key-values.md`及904 `rotary-and-long-context.md` | 上一个1304写作任务已全文读；本轮继承其稳定技术内容并核引用文件/ID，不再称第二次全文阅读 | GQA查询头和紧凑KV头分账；旧位置、全长与分块的先修解释已有，1302不重复整套推导 |
| 正式1203 `compute-and-bandwidth.md`、1204 `training-profiling.md` | 本轮各读取开头约2600字符，用于标题、元数据与衔接；1203作者此前全文写作/审读经历单独属于旧批 | 选定存储接口、同精度算力/带宽、下界与实际时间区别，测量边界链接；不把开头阅读写成当前全篇重读 |
| 1305 `inference-serving-schedule-course-candidate.md` | 本轮读取标题结构及340–417行指标节 | TTFT/逐token间隔/请求结束定义对齐；没有引用尚不存在的正式路径，没有声称全文审查1305 |
| Lab43 README | 本轮全文读取 | 继承已有固定CPU float64机制结果；确认verify_saved虽只用标准库，仍进行数值重算，不在1302运行它 |
| Lab43 config、既有report | config全文；report读取顶层/各子字段名，后定点读取config、cache.positions、K/V/output嵌套长度和comparisons各保存标量 | 只读JSON与列表长度；没有遍历复算全部原始矩阵、attention或梯度，也没有重新证明原31项检查 |
| PagedAttention v1与Orca OSDI22 | 继承本作者刚完成的35物理页TXT+PNG全文记录，见`inference-cache-scheduling-reading.md`；此轮没有重新下载或重读35页 | 采用Paged v1第3–4页生成/KV、第10页指标，Orca印刷522–523、525–526页阶段/输入形状；不是现代引擎源码或速度承诺 |

固定Transformers版本为4.57.6，commit `753d61104116eefc8ffc977327b441ee0c8d599f`，缓存位于`.references/inference-request-lifecycle/`。本作者本轮直接读取：

- `generation_utils.py` 449–482，完整`_cache_dependant_input_preparation`；按已处理位置切片，不泛称所有模型实现相同。
- 同文件546–614，只读`prepare_inputs_for_generation`的一段，不是完整函数；包括输入切片、输入字段和位置准备开头，614附近尚在方法内部。
- 同文件2508–2515：支持接口时设置`logits_to_keep=1`的条件。
- 同文件2768–2839：单路循环中的准备、forward、最后位置logits、处理与选择等片段，不是重新全文读整个`_sample`或`generate`。完整流程采用已封1301笔记的范围，明确区分。
- `streamers.py` 27–230直接完整读取BaseStreamer、TextStreamer、TextIteratorStreamer及其方法/示例；只读、不执行。采用换行/部分CJK/最后空格的输出启发式，说明可见文本块不与token一一对应；不推广成HTTP/SSE统一协议。

源码其余部分、模型forward、缓存具体后端、服务框架、分词器权重、GPU路径没有扩审。原论文下载和历史全文阅读不重复计为本次新阅读量。

## 3．纸面核算与论证检查

以下是作者手工代入/推导检查，不是新程序产生的实验结果：

1. **生成边界**：P4/N3路径输入4、1、1，最终ID长7、已处理KV长6；一般一次完整prefill加N−1单token forward，新处理P+N−1位置。练习P6/N4对应6、1、1、1，逻辑10、缓存9。均限定没有提前EOS/辅助分支的普通成功路径；prefill若分块，底层调用数另计。
2. **形状**：同长无padding、全历史因果注意力；查询头不因GQA减少。练习B3/Hq4/Hkv2/dk4/dv3/P5/T6，Q/score/compactKV的四轴逐项核对。最后选出的token在尚未送入forward前没有自身KV。
3. **块内线性计算**：主例每层Q/K/V/O为64/32/32/64，总192；普通两矩阵FFN256；两层Wlin896。B2/P4给14336，单位置给3584。Wlin不是全模型参数，更非SwiGLU/MoE默认式。
4. **attention core**：乘加约定2 FLOPs；两层、全batch、全查询头的每位置对系数128；提示下三角10对1280，方形16对2048，单查询T5为640。全文明确方形分数和方形概率×V都执行时用P²，不把mask后的零当作已节省计算。词表V32/d8只取末位置另加1024，所有四位置为4096。
5. **无缓存对照**：三次宽度4/5/6对4/1/1；线性53760对21504；理想因果core5888对2688。两路词表头口径相同；数学工作差异不直接承诺加速比。
6. **KV载荷**：主例每请求每位置32字节，全batch64；四位置256，五位置320。练习六旧位置384，加64为448。旧KV读、当前KV写、保留载荷不混同；没有分配峰值或真实总访存结论。
7. **假想Roofline**：选定30亿矩阵参数、每个2B且每轮跨所选DRAM一次→6GB，F=2RW，I=R FLOP/B；同一路径30TF/s、300GB/s给权重读20ms，R1/8/128计算0.2/1.6/25.6ms。只取理想下界，额外流量/利用率/依赖均可能增时；不引用任何真实设备或已测延迟。只对已知串行阶段累加分阶段max。
8. **给定时间戳**：arrival0、forward12→37、token-ready40/55/73、finish80；TTFT40、forward25、ITL15/18、请求内均值16.5、总时间/输出数约26.67。原始n计数、EOS约定、单token无间隔、零token无TTFT、时钟与文本块边界均有说明。

Lab43旧记录读取的cache.positions为0–6；K `[2,2,7,4]`、V `[2,2,7,3]`、output `[2,7,6]`。分块3+2+1+1推得分数逻辑形状`[2,4,3,3]`、`[2,4,2,5]`、`[2,4,1,6]`、`[2,4,1,7]`。最后三者是基于已知维度的纸面形状解释，不是本次运行新存的中间数组。旧`chunked_error=2.220446049250313e-16`只作既有报告引用；没有新求attention、exp、矩阵乘法或梯度。

## 4．静态检查与修订历史

root先报告候选132 rendered/135 detected。作者仅用Markdown token解析定位，发现三处行内公式后直接紧接`ms`或`ms/token`，KaTeX单公式合法但Markdown没有识别；分别在单位前加一个空格。此失败与修正均是文档渲染问题，不涉及数值结果。正文中4处描述生成或执行条件的“合同”按root建议改为“约定/条件”；另明确全历史因果注意力及方形core乘法范围。

随后一次完整作者静态检查，用已装Node、gray-matter、MarkdownIt、`@mdit/plugin-katex`和本站`checkMathOutput`，内存渲染、无文件输出：

- 135条检测公式全部实际渲染，30显示、105行内；每式另用KaTeX strict/error检查通过。
- 6个`details`、6个关闭标记、6个“展开详解”匹配。
- 4个text fenced blocks开闭一致；没有可执行代码块/缺环境的调用例子。
- 5个正文内部链接均对应已有正式Markdown；3个先修链接与实际文件id一致。
- “合同”字样不再出现；未添加不存在的1301/1303/1305正式路径。
- 此次只检查本候选，不冒称全站DAG、全文搜索、构建、手机公式宽度或浏览器验收已完成。

## 5．执行边界和待根任务完成事项

本轮所有新模型/分词器/attention/矩阵/采样/仿真/性能/训练调用为0，Torch导入为0，旧Lab重跑为0，权重下载/GPU/付费为0。执行过标准库文件读取、JSON解析、嵌套列表长度、文本写入、SHA和Node文档静态渲染；没有安装依赖。读取report时控制台对中文标签出现编码显示损失，不影响原文件字节，正文采用README的已知标签而未修改JSON。

待root：接入1301第一先修；整合1302正式页与导航/跨链；全站构建、浏览器和手机阅读验收；按用户约定私有push。作者稳定候选与此范围记录，不把候选完成等同于正式发布。

## 6．本次采用身份

以下只证明读取对象的文件身份，不扩大前述实际阅读范围。

| 文件 | 字节 | SHA256 |
| --- | ---: | --- |
| `research/curriculum-inference.md` | 14813 | `7cc2d88f9d7cc9f2ceee7d6e89255c11b0b174cc889bfd67ffcf8a8ead3534e7` |
| `research/reading/inference-request-lifecycle-notes.md` | 19377 | `f1604ba2cdd6ae11cc0c5228de77117c31661e3614c39e8cdfdeca32869c9768` |
| `research/reading/inference-request-lifecycle-reading.md` | 7463 | `951201b8979dad2f21086f2b7ac35ce57362162b47b3e742070217100f17d94a` |
| `.references/inference-request-lifecycle/generation_utils.py` | 210172 | `55fd5c50aa785e226afa03e4507b8d27c0328714c0bd048bc60af9e8813a1173` |
| `.references/inference-request-lifecycle/streamers.py` | 12985 | `323fdb3c53c2878db6e59fe814b739c0b7a024f094cc5f37a69a230dd875f660` |
| `.references/inference-cache-scheduling/pagedattention-v1.pdf` | 1459631 | `55b3b324d779a67c59dac2519445e3b07c14e6ff5c656fadb47a3d7b5997469e` |
| `.references/inference-cache-scheduling/orca-osdi22.pdf` | 3906936 | `b8038438ad8ff99bb131c1a6e16f7df10cf2f962aeb1bf4f1c00cc37e70658ca` |
| `docs/zh-cn/course/09-modern-architectures/shared-key-values.md` | 17500 | `8c328f44a20feedde229938200ad502196db1df55ae15030039f854a2072e5fe` |
| `docs/zh-cn/course/09-modern-architectures/rotary-and-long-context.md` | 21338 | `9eb55ca5276d0ffb00cf6fa1c99b8d7e1ee5f100afeee35f0a43d97ad3ffcf17` |
| `docs/zh-cn/course/12-training-systems/compute-and-bandwidth.md` | 35091 | `8646d1d767e6de16bcb8d36507455523e74f87bba29c9ff920740ca377a8f42c` |
| `docs/zh-cn/course/12-training-systems/training-profiling.md` | 43117 | `cbf3adaf3aecf101f1c027bee133da91c9dcbac4abb8f9408f5aa1ee5829882e` |
| `labs/43-attention-positions/README.md` | 7731 | `5cb08a6baf69e6c798a8b7ae03d150a3ef758bf98fb48592292196214b60d1e6` |
| `labs/43-attention-positions/config.json` | 497 | `f0b3fc62efcfd8c05b25aabaf7f3d356ebae521cff72c61b4013e116b80ba518` |
| `labs/43-attention-positions/runs/2026-09-20-cpu-v1/report.json` | 40208 | `e8cf715818667cddbd515856b7d3fb1793a147faddb0ce7c2228d7bb69f7dc65` |
