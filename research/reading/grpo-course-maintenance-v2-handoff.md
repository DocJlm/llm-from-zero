# Lab62 N3 窄修交接

2026-09-20。已按 root 指示补上历史批准身份比较，没有改章节、README、数学核心、旧报告或旧冻结。

## 精确修改

当前 protocol.py 为 13270 字节，SHA256 `e6a16e8c8d7cafd94f1483a6cda045ea6dd6c19d43bcaf8191a9401775a9761b`。仅有两处变化：当前 PROVENANCE.run_plan 指向 `grpo-course-maintenance-run-plan-v2.json`；legacy_identities 在返回前比较完整 `provenance['approval']` 与固定旧 `plan['approval']`，不一致即抛出 ValueError。

固定旧计划 SHA 仍为 `573096adada13f28145c50c0b0f3a0d9d1549327812ee482594d54704c710f7e`；它已绑定批准文件的完整路径、2707 字节和 SHA `054da35323534aa53aca2c06ff271c4861e0a1da228ea067004621e88bdeea62`。本次比较使用这个已固定计划中的身份，不从待验证报告推导历史允许值。

改前 protocol 原字节在 `labs/62-group-relative-objectives/archived-source/maintenance-v1/protocol.py`，13146 字节、SHA `95bde1cdd2a426969a03417d56900911e409ca206ea13fbdad377128f9648321`。旧维护计划与 c798 作者冻结保留原字节。新计划 SHA `b1067ae037af5d6640853c494e63bae7d943e438e3e0fc4405f00a775f869a46`，记录新六来源。

## 实际检查

先写 `grpo-course-maintenance-v2-plan.md`，再归档、修补和检查。`research/grpo-course-maintenance-v2-check.py` 首次运行通过，仅做：

- AST 语法、return 前比较及 ValueError 分支位置；准确逆向文本对照确认只上述两处修改。
- 当前批准身份与固定旧计划内批准身份完全相等。
- 新计划的六来源、旧计划、旧维护计划和独立核验工具身份匹配。
- 旧 c798 作者冻结 40 产物/6 依赖逐项核对，仅 protocol 的旧 live 路径映射到维护 v1 准确归档；此前数值冻结的 22 条历史映射继续一致。

静态结果为 `grpo-course-maintenance-v2-check.json`，24375 字节、SHA `28d303ae52eb3032afa9257c0a4a278603f9810e23b66c4dbf0b2194a740289e`。可用同脚本 `--verify` 只读核对已保存静态证据，不导入 Lab。

这次 0 CLI、0 FD、0目标重算、0故障注入、0自动求导/训练/抽样。未复制 4.5 MB 旧结果，也没有重新检验完整保存 CLI 的运行路径。旧正常数值通过与 N1/N2 有限维护运行事实保持不变；不把它们重新标为新 protocol 已经运行过。

新的窄范围清单为 `grpo-course-maintenance-v2-freeze.json`。旧 `grpo-course-freeze.json` 的字节不动，其 live protocol 假设改由上述明确映射保留；不要回写旧检查或称旧原地冻结脚本在当前源码上仍适用。候选 SHA 仍是 `9ea7378a57633d2b0cf63533676f8cbe05778dcfd0891a8d981039ffc10dcf99`，交 root 和 KL 只读复核。
