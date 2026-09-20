# Lab50 独立审校后的有界修补交接

日期：2026-09-20。状态：修补与针对性验证完成，交根代理审阅；未并站、未提交、未部署。

## 改了什么

只修改授权的两份现有文件：

1. `labs/50-linear-state/verify_saved.py`：在数值复算之前核两份固定检查点的 schema、mode、mapping、epsilon、dtype、program/fixture SHA；拒绝 KDA 状态额外带 z。schema 不接受 Python 中数值相等的布尔值，epsilon 不接受布尔值。验证输出新增当前验证器 SHA 和核验字段清单。
2. `labs/50-linear-state/README.md`：更新验证器范围；明确输入 SHA 指固定 fixture 文件，标准入口从该文件建立张量，`checkpoint` 本身不证明任意调用者此前没有改过运行时 Q/K/V；说明新验证记录与原始 v2 报告的关系。

修改前逐字节副本在 `research/reading/linear-state-repair-before/`，路径、长度与 SHA 在 `linear-state-repair-before.json`。主程序、oracle、fixture、行为检查、原 v1/v2 输出、旧 freeze 和 909 草稿均未修改。

## 为什么仍然使用 v2 报告

原报告记录 program/oracle/fixture SHA，不记录 verify_saved.py SHA。本次没有改变算法或生成报告的源文件，所以没有另造一份内容相同的训练/机制报告。`runs/cpu-fixed-v2/` 及其旧验证记录保持原字节；当前验证器仍可直接核验该保存包。

新的完整验证输出在 `research/reading/linear-state-repair-current-verification.json`，其中记录当前验证器 SHA。修补检查的总结果在 `linear-state-repair-validation.json`。旧 freeze 本身未改；其中 verify_saved.py、README.md 的旧身份应对照归档原件，当前两个文件身份由新 repair-freeze 记录，不把旧 freeze 伪装成仍匹配当前工作文件。

## 实际检查

执行 `research/linear-state-repair-checks.py`，结果通过：

- 逐份、逐字段改变两个检查点的 schema/mode/mapping/epsilon/dtype/program SHA/fixture SHA，14 个反例全部拒绝。
- 两份检查点的 schema=True、epsilon=False 共 4 个类型边界全部拒绝；KDA 多带 z 的 1 个反例拒绝。共 19 个负例。
- 独立审校留下的原 epsilon=.25 反例副本现在被拒绝，反例文件未改。
- 正常 v2 包通过完整标准库数值复算；`verified/report_sha256/independent_errors/exact_fraction_three_steps/finite_difference_coordinates/checkpoint_prefixes` 六个字段与旧验证记录逐项完全相等。
- 从新建的不同 cwd 调用默认 CLI，返回完整 JSON 与正常函数调用相等，cwd 无写入；`--output` 新路径输出一致，重复同路径被拒绝且文件 SHA 不变。
- 原冻结 32 文件 + 30 来源逐项校验；两份授权修改文件通过其原字节归档核原身份，其余原文件原地核验。独立审校已冻结的 9 项也保持不变。
- 修补后的验证器全文复读，两个变更文件 `git diff --check` 通过。

本次没有重跑作者 `check_examples.py` 的 19 组行为检查。正常数值验证和三个 CLI 调用会重复现有标准库 468 坐标检查，记录明确注明这一点，没有计为新的独立算法检查。19 个元数据反例在前置配置核查时拒绝，不必反复执行无关数值计算。

此前的独立算法检查仍在 `linear-state-independent-results.json`：新 B3/T7/C3/M2、不同文档/padding 布局、完整商法则、时间有序 KDA 展开与方向导数都通过。最大解析误差 4.441e-16；方向导数误差不超过 5.778e-10。独立报告与原文审校分别在 `linear-state-independent-review.md`、`linear-state-independent-source-review.md`，真实阅读范围在其中保留。

## 需要根代理采纳的正文建议

冻结稿未改。第 204 行可将检查点一句替换为：

> Lab50还会保存固定输入文件、特征映射、精度和ε等配置身份，加载时逐项对照，再核状态形状和文档位置。标准入口从这份固定输入建立张量；保存函数本身不检查调用者此前有没有改过张量。状态是否与前缀计算一致，由独立验证器重新算一遍确认。

这只是讲清保证范围，原数值、练习答案、续接实验结论无需修改。可选教学补充是在分子反传之后给出完整归一化的两条支路：`∂L/∂n=g/d`、`∂L/∂d=−(g·n)/d²`。稿件原有范围没有公式错误，是否展开由根代理决定。

## 身份

| 文件 | SHA256 |
|---|---|
| 原 verify_saved.py（归档） | `163eb8d00e8c01d3d6cb7bab404e927b16fd3fc67d069493a6d658b2cdb0bec8` |
| 当前 verify_saved.py | `fac76b4db39b669291a791bdcf3b64d520c16ab581c44084cf5b672809e91748` |
| 原 README.md（归档） | `559b4b2df0f36ffdae0057a0b5ade84491e76db3741b2db791aaef1ad390e7c6` |
| 当前 README.md | `20bc6983061a112837648c1e72c68b257eb7435204c9dc072bbc940e11226825` |
| v2 report.json（保持原字节） | `e4940ff1a8b0f46d67136f864efbcd133c769743a1224be51476d421df386e18` |
| repair-current-verification.json | `545fb53f9d4d1dd5d8614fd733df3e1441895749468d416e9c88653302c60d3c` |

完整新文件清单由 `linear-state-repair-freeze.json` 固定。修补脚本和独立脚本都采用排他创建记录；再次实验应使用新输出目录，不覆盖历史记录。保留的 `linear-state-repair-probe/` 四份副本已在每次突变后恢复原字节，它们只服务修补重现；不是另一次模型运行或新的质量结果。

没有剩余算法修补请求；网站接入、正文编辑、构建及浏览器验收由根代理继续完成。
