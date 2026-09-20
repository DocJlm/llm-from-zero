# 1304 缓存分配候选：作者检查

2026-09-21。状态：完整候选、作者有限检查完成；尚未独立接收、并站、构建或浏览器验收。只写本前缀candidate/author-check/handoff三个文件，不修改研究冻结、Lab、docs、catalog或Git。

## 当前候选身份

- `research/reading/inference-cache-allocation-course-candidate.md`：40012字节，604行，SHA-256 `8a75cd0141e6838e8ebc93178b62631ffa6c8b94328de68d1b5ad07c76402646`。
- 题名《请求长短不同，缓存怎样分格子》；id `course-inference-cache-allocation`，kind `course`，order1304。
- 建议正式路径 `/zh-cn/course/13-inference-deployment/cache-allocation`，此时只在候选目录，不宣称正式路径存在。
- 先修只使用已存在903/904，未填未来1301–1303；related使用已存在hybrid-attention、flash-attention、training-memory-lifecycle的真实ID。

## 写作与手工复核

正文11节加6题详解，不照搬easy-vibe选题/案例，也没有把原调查笔记直接当正文。原创纸面例从三枚提示token开始，block_size=2，物理池0–3，A/B显式fork，C独立请求。全部表值为手工条件推导，没有模拟器、数据文件或模型成绩。

已手工逐项核：

1. 先缓存3位置，再选出的第4个token尚无K/V；只有处理并提交后n变4。正文和练习6均区分已处理边界/待处理token；结束可不为最终停止token补无用K/V。
2. 商/余数+块表寻址，位置j=n非法，即使表有容量；逻辑块分区不改变绝对位置。full-block追加申请新块而非复制完整共享前缀。
3. 单序列尾槽`b*ceil(n/b)-n`，条件n>0且顺序填满；上界b−1不涵盖池空闲/metadata。假想L2/Hkv2/dk3/dv2/s2：每token40B、每block80B，初始有效120B/占块160B/池320B；练习b3/n7为3块9槽，280/360B，8块池960B。
4. A/B从[2,0]引用各2开始，A COW至[2,1]，B随后可独占0写入；最终refs2/1/1、3物理块对4逻辑引用，240B对320B独立容量。尾部p2的值相同但物理复制，未按唯一语义内容误算载荷。
5. C占3后无空闲；A再增位置4应拒绝且不改n/table。关闭A只释放物理1，物理2仍被B持有；设备在途工作及额外持有者明确在简化合同之外，不能仅凭CPU取消标志回收。
6. 注意力仍跨全部合法位置归一化。分数0/0/ln4、V0/2/9：块分母2/4，未归一化和2/36；全局38/6=19/3，局部输出直接平均5错误；空槽若多出权重1则38/7错误。使用不同块最大值时要统一尺度，空块不能做-inf−(-inf)。全部为符号/纸笔复核，未调用exp或attention。
7. 重算用保存历史恢复同一边界，不重新采样；全注意力删除旧历史通常改函数；swap CPU RAM与磁盘概念分开。共享/组抢占是固定2023论文条件，不当现代API通则。
8. 六题分别覆盖寻址、三层资源口径、全局分母、COW、拒绝/释放、恢复语义；题1/2的另一纸面表明示不是正文四块池的第二次执行。

两个伪代码分别是locate和append成功路径，均在text围栏。append给出K束[2,2,3]/V束[2,2,2]，输入对应同一新位置；未假称完整GPU实现或通用异常/并发管理。完整有界操作设计沿同一三请求序列，0模型前向/反向，未新分配Lab编号或执行预算。

## 已实际执行的静态检查

仅用现有Node依赖读取Markdown：gray-matter、markdown-it及@ mdit/plugin-katex（实际包名无空格，1.1.1）；采用throwOnError=true/trust=false并检查katex-error。没有导入任何Lab或Torch，没有执行文中text伪代码/张量/模型/调度。

- 105个数学片段实际渲染，16显示+89行内，无KaTeX错误；内存中的HTML为178061B，未写页面产物。
- 6个details/6闭合，7个text代码围栏块；无需对伪代码作Python执行或AST冒验。
- 4个正文唯一内部链接目标均存在；2个先修path对应frontmatter id吻合。
- frontmatter id/kind/order与任务一致。外部来源指向前一已固定原文，不再次扫现代框架。
- 样式/移动端/导航接入/全站构建未做，交root后续；公式渲染通过不等同网页视觉通过。

工具定位有几次无写入失败：PowerShell下传09*给rg未展开，猜测的插件lib/index.js和站点config.mts不存在；随后rg定位实际dist/index与config.mjs，读取必要接口。另首次双章输出超过工具显示预算，补读被截开头。失败不算读完或执行通过；无安装、无环境更改。

## 资料采用与实际读取范围

前一研究已真实全文两篇35物理页/全PNG；保留原82项冻结不动。PagedAttention v1原PDF SHA `55b3b324d779a67c59dac2519445e3b07c14e6ff5c656fadb47a3d7b5997469e`，Orca官方PDF SHA `b8038438ad8ff99bb131c1a6e16f7df10cf2f962aeb1bf4f1c00cc37e70658ca`。本章重点采用Paged p3–8/p10–13、Orca印刷528；原Eq4分母排印疑点不照抄，直接从全局softmax正确重排，也不把正文写成勘误清单。

| 本次来源 | 字节 | 当前SHA-256 | 读取范围/用途 |
| --- | ---: | --- | --- |
| `docs/zh-cn/course/09-modern-architectures/shared-key-values.md` | 17500 | `8c328f44a20feedde229938200ad502196db1df55ae15030039f854a2072e5fe` | 本次全文读取，包括原有Lab43结果与6答案；未执行其中代码。 |
| `docs/zh-cn/course/09-modern-architectures/rotary-and-long-context.md` | 21338 | `9eb55ca5276d0ffb00cf6fa1c99b8d7e1ee5f100afeee35f0a43d97ad3ffcf17` | 本次全文读取；首轮合并工具输出开头被截后补读1–58行，范围补齐；未执行代码。 |
| `docs/zh-cn/course/09-modern-architectures/hybrid-attention.md` | 21473 | `73925d0ca5da51febf5086416545c5c7a6e8d98328a27080c93e0b0859e58563` | 本次frontmatter/开头45行、标题/命中定位、182–240行逐行读取；不登记整章新全文。 |
| `docs/zh-cn/course/12-training-systems/flash-attention.md` | 45297 | `5370daf7b425d7eb4125bb06c3dac6ecf89cf75da99141573c6d184eb288d3d4` | 本次前60行/元数据；原章由本代理先前撰写，分块稳定softmax知识继承已核范围，不声称本次重读整章。 |
| `research/reading/inference-cache-scheduling-notes.md` | 24003 | `b7ab7f0fa7ab301413489c6ca4d99ad62ee85e3538a3416abd5e380227db0de6` | 刚完成的本代理两篇原文研究；本次回读前85行与尾52行，不把这次笔记回读称再次全文论文阅读。 |
| `research/reading/inference-cache-scheduling-handoff.md` | 5232 | `b5448693b4c7892e52db4926b9a2e5d93fd80a5e42aa9b9272a7f3bfa8d98c7e` | 本次全文，固定前一研究范围与0执行边界。 |
| `.references/inference-cache-scheduling/pagedattention-v1/page-012.txt` | 5271 | `748cd5ac4b8f6ba1e261b73e2e990ec75e1c7fb8530d6b141b18dcd109ce469b` | 本次定点回读全文，核20–26% kernel与论文实验措辞；图18及全部PNG已在前一研究实际查看。 |
| `research/curriculum-inference.md` | 14813 | `7cc2d88f9d7cc9f2ceee7d6e89255c11b0b174cc889bfd67ffcf8a8ead3534e7` | 上一任务已全文读取，1304任务沿此接口和本次root明确题名/order，不修改课程安排。 |

本次不新增原文全文、不读现代框架、不执行Lab43，不复制既有浮点误差为新结果。具体性能仅保留论文必要反例及条件，正文不声称吞吐测量或GPU收益。作者检查不代替独立审校。
