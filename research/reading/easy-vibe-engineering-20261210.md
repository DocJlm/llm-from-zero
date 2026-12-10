# 工程实践附录的三篇课怎样认出译本

核对日期为 2026-12-10。上游为 datawhalechina/easy-vibe 的 `130e9b75b28b524e8cc74e615fd9733a4e2b330d`。这三篇简中原文已有[代码质量、设计模式](easy-vibe-root-08.jsonl)和[安全思维](easy-vibe-root-07.jsonl)的逐篇通读笔记。本次处理尚未归档的德、西、日、韩、阿、越六种译本，在固定快照内比较标题、组件位置、代码与选段。每行记录包含所读行号和对应的简中来源。没有逐篇通读这 18 份译本，也没有运行上游组件。

| 文章 | 每种译本实际选读的非空行 | 可复查的观察 |
| --- | ---: | --- |
| [代码质量与重构](easy-vibe-engineering-code-quality-refactoring-20261210.jsonl) | 73 | 把 `u.a` 换成 `user.isActive` 会影响只有旧字段的记录。核对重构时可以先冻结输入，再对照两次计算保留了哪些用户。 |
| [设计模式](easy-vibe-engineering-design-patterns-20261210.jsonl) | 64 | 时间包装先把时间写进消息，级别包装接着在左侧加上 INFO。注释却把时间列在最前。静态方法的两次返回值相同，也不足以说明无法调用公开的构造函数。 |
| [安全思维](easy-vibe-engineering-security-thinking-20261210.jsonl) | 31 | 用户名检查只约束长度，纯空格也可能通过。校验值、控制数据库权限和限制错误信息分别保护不同位置。只读防御段和清单，未执行安全示例。 |

以非空行的结构对齐时，德、日两版的重构篇和模式篇在提示词附近出现额外行。阿语模式篇的过度设计小标题中夹有中文。上述差异保留在记录中。三份机器记录分别对应[重构](easy-vibe-engineering-code-quality-refactoring-20261210.json)、[模式](easy-vibe-engineering-design-patterns-20261210.json)和[安全思维](easy-vibe-engineering-security-thinking-20261210.json)。它们核对上游文件摘要、Git blob、标题、围栏、已读选段摘要与简中通读笔记，不能据此判定整篇译文准确。

在项目根目录运行 `python -B -X utf8 research/reading/easy_vibe_ops_review.py` 可同时核对此前的运维和人工智能附录记录。再运行 `python -B -X utf8 research/reading-audit-20261108/text-queue.py` 更新固定清单。工程实践这批只将 18 条待核路径归为译本，通读数没有增加。
