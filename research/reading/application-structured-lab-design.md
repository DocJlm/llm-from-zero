# Lab85：结构化输出离线检查（暂停于设计起步）

2026-09-21，`/root/quantization_affine_source`。

**状态：未完成设计，未获实现接收。** root 转达用户要求：当前章节完成后停止，并准备换电脑交接。收到通知后立即停止扩展本任务；仅保存已经完成的阅读与协调状态。拟目录 `labs/85-structured-output/` 没有在本任务中创建，没有生成 schema、fixture、实现、测试或运行报告。

## 已完成的实际阅读

- 前一项 XGrammar 独立审阅任务中，已全文读 `application-structured-intake-design.md`；本任务继承该范围，尚未完成一次新的全文复读。
- 本任务已全文读 `application-structured-json-primary.md` 与 `application-structured-json-ledger.json`。RFC8259 原文 915 行由 root 阅读，本作者本次只接读中文笔记与台账，不冒领 RFC 原文通读。
- 本任务已全文读 `application-structured-schema-primary.md` 与 `application-structured-schema-ledger.json`。Core/Validation 采用小节的原文由 root 阅读，本作者只接读中文笔记与台账；不能称两份规范全文或验证器源码已读。
- root 告知本地包为 `jsonschema 4.26.0`、`referencing 0.37.0`、`jsonschema-specifications 2025.9.1`，相关来源记录正在核查。本作者未导入这些库，未重新核安装状态或读取其源码，也未运行任何 validator、测试、模型或语法引擎。

## 已与正文作者协调的方向

已联系 `/root/olmo_lab_review`。作者正在写 1503，§3 完整 schema 尚未交付稳定快照；下面只记录作者消息中的拟定结构，**不是已冻结的实际 schema 文件**：

- 根对象七项 required：`schema_version`、`material_id`、`material_version`、`gradient`、`updated_w`、`calculation`、`batch`；不接受额外属性。
- `schema_version` 固定 `study-step-v1`；材料 ID/版本为非空字符串；梯度与新参数为 number；计算说明为 `minLength:1` 的字符串。
- batch 共同层要求 status/value/needed_record 三项且拒绝额外键；status 只允许 known/unknown。
- 条件中明确 required status；unknown 分支要求 value 为 null、needed_record 为非空字符串；known 分支要求 value 为正整数、needed_record 为 null。
- 作者明确纯空白可通过 `minLength:1`，1.0 可按整数数学值通过，boolean 不是 number。实际库行为尚待 root 所负责的源码核查与后续有限验证，当前没有执行结果。

尚未接读作者 §3 的稳定完整对象，不能声称已完成逐字对齐。本作者没有修改候选正文。

## 接续设计已经确定的约束

这些来自 root 的任务要求与已读资料，待后续恢复时展开为完整合同：

1. 只处理固定本地 schema 与人工公开 fixture；不调用模型、不生成修复答复、不接 XGrammar。
2. stop、length、refusal、service_error 是人工给定的协议事件。不得从解析失败反推拒答。length 的完整对象可作诊断，但不能因此变成可交付结果；refusal/service_error 不作为课程对象继续解析。
3. 分开保存原文解析、本地重复键政策、非有限数政策、schema、自动业务检查、人工说明核对。尚未执行的后续层应明确 `not_checked`。
4. NaN 字面量不属于标准 JSON；`1e400` 在数字语法内，若默认浮点读取为无穷，应在后续本地数值政策拒绝，不能改称原文语法非法。转义后同名的重复键也应拒绝，并注明这属于本书互操作政策，而非标准语法 MUST。
5. 即使两个数值及自动检查都正确，也应保留 `needs_human_review`：`calculation` 是否与数值/材料一致、`needed_record` 是否真正有用仍需人工核对，不由非空字符串或字段齐全代替。
6. 只读固定路径，CLI 只接受唯一 `--out`；输出目录独占且不覆盖。保留源文件、原始文本、版本、哈希、解释器和库身份；最后写报告。人工期待与实际观测分开，不能从期待表复制出“实际通过”。
7. 有限输入字节上限仅服务这组教学材料，不扩写为任意不可信数据的生产安全保证。schema 校验使用固定版本的真实库，不自造一套假称完整 2020-12 的验证器。

## 尚未完成，不能视为已交付

- 尚未确定各层状态字段、汇总状态与错误位置记录的完整 JSON 形状。
- 尚未写出 intake 十二组错误的约二十条完整原文 fixture 矩阵，未创建任何 fixture 或期待文件。
- 尚未与作者稳定 §3 schema 逐字闭合。
- 尚未冻结文件布局、CLI 细节、具体字节上限与五至六项有针对性的检查方案。
- 尚无实现、独立代码审查、validator/tests 执行、离线结果或成绩。

恢复工作时应先确认整体制作任务的接续授权与当时作者的稳定版本，再完成本设计并交 root 审阅；不要因为本文件存在或已备份，就直接跳到实现或把这些条目标为已经验证。
