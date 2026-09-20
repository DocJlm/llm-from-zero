# Lab 42 独立审查

2026-09-20；审查者 `/root/read_language_training`。本记录对应修复前快照。作者随后修复时，应另写复核记录，保留这里的原始问题与 SHA。

结论：固定构造样例的结果正确，原有 18 项检查全部通过。发现两处在读者修改实验条件时会产生错误结果的问题：任务均值分母固定为 3，以及两个协议共享可变预算对象。它们不改变已有 `reference.json` 的数值，但应在正式交付前修复。

## 阅读与实际运行范围

完整读取 `mechanisms.py` 144 行、`fixtures.py` 28 行、`checks.py` 138 行、`run_lab.py` 53 行、`README.md` 21 行及完整 `results/reference.json`；完整读取 `research/reading/gemini-topic-design.md`。本次没有阅读未来 Gemini 正文，也没有重复核读 Gemini 原报告；不会据此新增原文通读状态。

只写本审查前缀的文件。Lab 源文件与旧结果在独立程序运行前后 SHA 一致。执行 `checks.py` 时关闭字节码写入，测试自身的临时输出仍按原有逻辑创建、清理。没有模型、API、网络、付费或训练调用。

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
.venv/Scripts/python.exe -B -X utf8 labs/42-gemini-evaluation/checks.py
.venv/Scripts/python.exe -B -X utf8 research/reading/gemini-lab-peer-review-checks.py --output research/reading/gemini-lab-peer-review-evidence.json
```

第二条命令实际成功；输出已存在时会拒绝覆盖。该脚本固定记录修复前行为，包含确认 F1/F2 已复现的断言。它不是修复后的回归测试，修复后应新建同前缀复核脚本。

证据 JSON SHA256：`76af12ce9e35753999ce1ddd1a607fe278a70462fc77be889a0b3fe97913495e`。

## 需修复的问题

### F1 — P2：任务数量变化后，平均 pass@2 使用错误分母

位置：[run_lab.py:37](../../labs/42-gemini-evaluation/run_lab.py#L37)。这里遍历 `fixtures.BINARY_ATTEMPTS`，却把总和除以常数 3。

原始三题的 pass@2 分别是 `1/2、1、0`，均值确实为 `1/2`。把三行完整复制一遍成为六题，不改变任务比例，均值仍应为 `1/2`；实际报告变成 `1.0`。复制为九题时变成 `1.5`，已经超出概率范围。与此同时 `binary.mean_single_attempt_score` 正确保持 `5/12`，导致同一份报告的任务计数与 pass@2 汇总不一致。

复现只在内存中替换 `fixtures.BINARY_ATTEMPTS`，退出时恢复，不修改作者文件。建议按实际题目数取均值，并加入“重复整个任务集，平均指标不变”的测试。原有 [checks.py:82](../../labs/42-gemini-evaluation/checks.py#L82) 与 [checks.py:95](../../labs/42-gemini-evaluation/checks.py#L95) 分别检查固定矩阵和单题组合概率，未覆盖报告层的这个分母。

### F2 — P2：协议快照共用预算对象，会漏报预算变化

位置：[run_lab.py:24](../../labs/42-gemini-evaluation/run_lab.py#L24)。`new = dict(old, ...)` 只复制第一层，`old['budget']` 与 `new['budget']` 指向同一个字典。

对 `build_report()['protocol']['right']['budget']['steps']` 单独赋值 1000 后，左侧原先的 500 也变成 1000。随后调用 `protocol_diff(left, right)`，结果不含 `budget`。两个协议本应独立，读者改变预算这一明确展示的实验条件时，旧条件被同时改写。

`protocol_diff` 在接收两个真正独立的字典时工作正确；独立检查逐项改变全部 11 个字段，都能找到正确差异。问题在示例协议的构造，而非差异函数。建议构造相互独立的深拷贝，并测试修改右侧嵌套预算后左侧仍为 500、diff 中包含预算变化。原有 [checks.py:118](../../labs/42-gemini-evaluation/checks.py#L118) 只检查直接替换的 `tools` 与 `aggregation`，没有覆盖嵌套字段。

## 已独立复核通过的内容

以下共有 11 组复核，详细输入、结果和原 18 项检查日志保存在证据 JSON；不把成千上万个枚举组合冒称成成千上万种不同测试设计。

1. **完整参考输出**：当前 Python 3.12.10 下，重新调用 `build_report()`，完整 JSON 与旧 `reference.json` 一致，包括输入哈希。
2. **阈值手算**：候选阈值 `0、0.5、0.75、1、1.01` 的验证集正确题数依次是 `4、4、7、6、5`；额外贪心生成数是 `0、0、3、5、8`。选择 `0.75` 有据。相等阈值不回退，略大于 `0.75` 则回退；票数相同的字符串按字典序选择，属于本实验明确约定。
3. **调用分母**：所选策略验证集生成 32 个候选、额外贪心 3 次，总计 35；测试集是 16 加 2，总计 18。这里采用“一条候选对应一次生成”的简化成本单位，且只核算所选路由策略。它不是实际 API 请求数、token 数、计费金额，也不包含另行运行一个完整贪心基线的成本。
4. **真正的验证/测试隔离**：固定数据的 ID、记录对象、可变 votes 列表均无跨集合重用。独立脚本替换 `fixtures.TEST` 的全部 gold、greedy、votes，再调用实际 `build_report()`；阈值选择结果和验证集输出完全不变，测试正确率变为 0。对真实选择函数入口的观察也确认只传入 `fixtures.VALIDATION`。此外，仅改测试 gold 不会改变输出答案、回退决定或生成计数。原有 [checks.py:65](../../labs/42-gemini-evaluation/checks.py#L65) 改的是局部测试副本，再独立调用验证选择函数，保证较弱；这次补上了报告入口的扰动检查。当前代码没有实际泄漏。
5. **学习记录与证据**：8 条记录全部 40,320 种排列都返回 A2、B2、C2、D1。引用 ID 保留；同版本内容相同的记录选择字典序最小 ID；相互冲突的记录报错。末尾四条的实际结果是 D 缺失、B 回到旧版本，和 README 一致。保留预算单位是“条记录”。
6. **指标手算**：二值矩阵平均单次成功率 `5/12`，至少一次成功的任务比例 `2/3`；部分分矩阵平均单次得分 `1/3`，oracle 最大部分分均值 `5/8`，单次完整成功率 `1/6`，至少一次完整成功的任务比例 `1/2`。这四项不是同一种成功率。规则比较中，全部字段错误的文本仍有 `11/15` 相似度；额外字段可使字段正确率为 1，但严格字典匹配失败。
7. **组合概率**：用 `Fraction` 累乘不放回抽样中“全部失败”的条件概率，作为独立于 `math.comb` 实现的精确 oracle，检查 `1≤n≤16` 的全部 `c、k`，共 1,632 组，误差不超过 `1e-15`。
8. **零成功上界**：用 80 位 Decimal 的指数/对数独立计算，核验 `n=1、10、100、1000、10,000,000`。函数使用 `expm1`，小概率时仍稳定。README 正确限定独立同分布二项条件，未把任意自适应试探当作同一统计模型。
9. **协议字段**：11 个字段逐一独立修改均能检出；空 diff 没有被表述成公平性的证明。F2 是示例共享对象问题，不能据此否定差异函数本身。
10. **命令行行为**：原 18 项检查中的异目录运行、独占创建输出、拒绝覆盖保持通过。输入按脚本位置读取，相对输出按调用者 cwd 解释，README 声明正确。
11. **固定快照**：完整 Lab 文件清单在上述检查前后未变；没有改写旧结果。

## 边界与正文衔接建议

这些不影响固定教学样例，不列为本轮阻断问题，但正文应使用与实现相符的表述。

- [mechanisms.py:41](../../labs/42-gemini-evaluation/mechanisms.py#L41) 和 [mechanisms.py:46](../../labs/42-gemini-evaluation/mechanisms.py#L46) 使用 Python 值相等；`{'A': True}` 会与 `{'A': 1}` 匹配。它检查键和值的相等，不是带类型约束的 JSON Schema 验证器。若正文要承诺“类型也严格一致”，需另实现类型规则并测试；否则保持当前范围即可。
- [mechanisms.py:112](../../labs/42-gemini-evaluation/mechanisms.py#L112) 在极大 `n` 时有浮点相减消减误差：`pass_at_k(10**17,1,1)` 返回 0，精确值为 `1e-17`。这远超教学样例，不要求为此扩展实验；不要把这个小函数直接描述成对所有规模数值稳定的生产实现。
- [run_lab.py:19](../../labs/42-gemini-evaluation/run_lab.py#L19) 的 mock `dataset_sha256` 与 `prompt_sha256` 来自字符串标签的哈希，不是真实数据文件与提示词文件的快照。顶层 `inputs` 中的文件 SHA 才是本次实际输入溯源。正文要把两者分开；记录 `run_lab.py` 自身 SHA 也能覆盖报告装配公式的变化。
- 设计文档最初写“字符预算截断”，实现采用记录条数预算。README 与程序已明确是四条记录，属于合理缩小；正文应同步采用条数，不能再称为字符或 token 实验。
- `candidate_calls` 与 `extra_greedy_calls` 是构造数据所表达的生成数量，没有实际执行调用。README、模块开头与 JSON 已明确候选来自作者、没有模型/API。正文仍应保留“这是评测机制的算例，不是 Gemini 能力测量”的事实范围，无需反复添加免责声明。
- `choose_threshold` 检查 split 字段，不提供数据来源认证或跨文件自动去重。当前固定数据实际隔离，不能把这个检查扩写为完整防污染系统。

## 固定审查快照

| 文件 | SHA256 |
|---|---|
| `checks.py` | `383a4cb101eecce5aa931fcfefbcb2b1adebced08de6a15616c768f27b4da870` |
| `fixtures.py` | `74342631e60a39f40b8c2ebc53dbc3b747bb49a56e67ef249d1323ae16addb11` |
| `mechanisms.py` | `5f521701c723167e311a3f8bc80f38165f92fc9272f41b647edf51d6ec42ca7a` |
| `run_lab.py` | `ac66fd63dd088a5f574cf2d70a64b470494a45422a317087c741fe7469d0d3ce` |
| `README.md` | `a3d872bfa533d954246f3ece2c488241014616273d5c0d2754d958b7fd6f3d44` |
| `results/reference.json` | `6dc764112a806d5f4447e1c08d84959791141edf3c64c315cd3ed154183690df` |

待完成：作者修复 F1/F2 后，针对变更复核新代码、新 reference 和新增回归检查。Gemma 4 冻结产物未改动。
