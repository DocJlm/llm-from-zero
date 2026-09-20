# Lab62 N3：历史批准身份的一处窄修

2026-09-20。root 与独立补丁审查指出：当前 legacy_identities 已固定旧 run-plan 和六生成来源，但 approval 仅取现行文件身份，再与报告比较。若现行批准文件、报告和快照对应字段同时变化，缺少与固定旧计划内 approval 的直接比较。本问题不否定已保存的正常数值结果。

仅作以下修改：

1. 先核当前 protocol.py 为 13146 字节、SHA256 `95bde1cdd2a426969a03417d56900911e409ca206ea13fbdad377128f9648321`，按原字节保存到 `labs/62-group-relative-objectives/archived-source/maintenance-v1/protocol.py`。
2. legacy_identities 在形成 provenance 后、return 前，显式比较 `provenance['approval']` 与固定旧计划 `plan['approval']` 的完整 path/bytes/SHA 身份；不相等即 ValueError。
3. 当前 PROVENANCE.run_plan 指向新 `grpo-course-maintenance-run-plan-v2.json`，保存准确当前六来源。原维护 run-plan 不改；原 c798 作者冻结不改，通过单一 protocol 归档映射保存其 40 产物/6 依赖身份。

检查仅限 AST、准确文本改动范围、文件大小/SHA、当前与固定旧 approval 相等、旧作者冻结映射、新六来源计划一致。0 CLI 运行、0 FD、0目标重算、0故障注入、0训练/抽样。不导入 Lab 模块，不复制 4.5 MB 报告，不修改 README、候选、历史报告或其他源码。

新 v2 检查/交接/冻结记录单独新增，原维护检查执行事实与候选 SHA 保持原样。完成后交 root 和 KL 独立代理只读复核；本修补不声称经过新的完整 CLI 或生成运行。
