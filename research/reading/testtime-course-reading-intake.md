# 1110设计：本次资料读取范围

状态：设计待root完整审阅，尚未冻结或执行实验。2026-09-20。

本次完整读取下列本地笔记和读取范围记录。前两篇论文由root此前全文读；后两篇由本代理此前全文读。本次不把笔记复读记为四篇原论文又全文重读，也没有新增上游定点原页读取。

| 本次完整读取文件（research/reading下） | SHA256 | 本次采用内容 |
|---|---|---|
| testtime-primary-self-consistency-notes.md | 9157ac52105fbf03565a0b4e62d072f5eedeab23c38dc43d7325cd4aa9077692 | 众数与边缘化、解码分布、投票/覆盖/实际选择、概率重复加权及统计条件。 |
| testtime-primary-progress.md | bb22060cbe17a2d5d810267c5e075b9483b21cfc2386cb690abe981536c18ad7 | root实际24页范围、15页PNG与全部图表、历史“尚未读”条目的后续补读，不替root扩大阅读声明。 |
| verifier-primary-teaching-notes.md | 706f96fbba6047d27c302e04df689212d406dc458da9891ba8ce7c20435a6047 | 标签程序/评分器/离线评价职责，token-level结果标签，覆盖与极值误判，历史代码不是原训练栈。 |
| verifier-primary-pages.md | f855043bd353d93c6a0d8d381265a2e66ef7c9258ec50e97f4b9fcf20ac509f8 | root22页原文与固定源码实际范围、被选示例与总体指标边界。 |
| testtime-scaling-notes.md | 0dca746c8e06dd31c58c01874d0193f923900eb5fa0cc2f837821ad00e826ff6 | 搜索/修改、2048估难、两折策略选择、oracle条件与生命周期预算。 |
| testtime-scaling-root-intake.md | fbd04961455b24781e620f4547cf20305f2fdb67410819c47718cd81d8da52a2 | root限定原页检查，R方向、成本缺口与负结果必须保留。 |
| testtime-scaling-code-entries.md | 6072899ab59d818c81cbf985d857acad3ab2587373aa097f9f4a17a8b689fea5 | 未定位PaLM2全套官方实现，第三方工程入口不冒认原复现。 |
| process-verifier-primary-notes.md | 1633155061442e887049c0d3cc5ac8f392915ba36a8d77ac6eadac920960293e | PRM/ORM监督差异、step correctness与rollout value、乘积聚合及数据比较条件。 |
| process-verifier-primary-code-notes.md | d91420facf4d8fbc1e9830f062e1f36c0d4f7fcc866362d59f3d00b88f5cad82 | 失败槽位补None、400次有限池试验、动态题组分母、公开范围。 |
| process-verifier-primary-root-intake.md | 40028ec56195f65f82cc94b10df925821f91ed0be3e0e0ab0d702161f6538d4b | root原文抽核与已知数字不一致；不将论文问题清单变成章节主线。 |

另定位并读 `research/curriculum-reinforcement.md` 的1101—1110行及有关来源进度行，定位已有11编正式页路径，没有本次重读所有旧章正文。收到root分工提醒后全文读 `research/reading/verifier-course-design.md` 当前设计：1107/Lab63处理数值解析、单位、容差、奖励分账与标签语义；1110不再实现这些模块，只接人工预声明的规范答案视图，处理固定权重下怎样产生、选择候选以及付出什么成本。该设计仍可能变更，本记录不冻结root文件。

新实验将是18条原创手写候选、固定小树、修改链与声明过的估难提示。旧笔记的五路径概率例、p=.6三次投票、.7/.2/.95排序例、.4/.4/.7加权例、4槽1正确例以及M=14生命周期数值都不复制成“本次新实验”。章节可引用已有结论，但新实验有独立输入与有限枚举对象。

本次仅读取/文件哈希及写设计；一次PowerShell哈希批处理因foreach管道语法错误未执行，改成先保存结果数组后成功。完成fixture后做过一次`ConvertFrom-Json`语法读取，通过；没有执行候选选择/枚举。没有实验程序、结果文件、模型、训练、抽样或冻结。来源身份是读取时点记录，不代表这些动态研究笔记今后永不修改。
