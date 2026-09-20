# Lab63 独立实现与保存产物审校

2026-09-20。审查 root 首次正式运行后的固定版本。本轮只有源码静态审阅、已保存 JSON/台账对照和文件身份读取；**没有导入或执行 Lab63 模块，没有重跑 36 例或保存核验，没有新增候选、数学扫描、故障注入、随机采样、模型/API、求导或训练**。未执行 Git，也未改 Lab63、设计或既有独立审校文件。

结论：36 个保存分类及其数值/奖励与固定规则相容，来源字节与保存绑定一致，异常路径的驱动器状态持有方式满足本轮有限合同。发现 1 项需处理的条件性核验缺口：优化模式会移除 `assert` 检查，入口仍可能输出通过。已即时通知 root。它不否定当前保存的普通执行结果；本审校也不把静态代码路径视为异常分支已实际测试。

## 阅读范围

本轮全文阅读以下内容，输出未截断：

| 文件 | 实际行数/范围 |
| --- | --- |
| `labs/63-answer-verifiers/checker.py` | 1–95 |
| `labs/63-answer-verifiers/run_lab.py` | 1–124 |
| `labs/63-answer-verifiers/verify_saved.py` | 1–33 |
| `labs/63-answer-verifiers/README.md` | 1–59 |
| `labs/63-answer-verifiers/fixtures.json` | 1–65，包含全部 36 例 |
| `labs/63-answer-verifiers/outputs/cpu-formal-v1/context.json` | 1–33 |
| `labs/63-answer-verifiers/outputs/cpu-formal-v1/report.json` | 1–840，包含展开的长文本与全部结果 |
| `research/reading/verifier-course-execution-ledger.md` | 1–15 |
| `research/reading/verifier-course-saved-check.json` | 1–15 |

设计的最终 49 行及 fixture 在上一轮设计审查已全文读过；本轮仅再次核设计身份未变，没有重读上游论文、primary 研究、其它实验或尚未完成的 1107 正文。源码注释、README 和执行台账各自说明的边界均按其真实角色理解，没有把作者的一次保存重放当成本轮独立执行。

## I1：优化模式移除验收检查后仍可能报告通过（P2，已反馈）

**定位：** `run_lab.py:42`、`:44`、`:46`、`:57`、`:69`、`:73`、`:75`、`:76`、`:77`；`verify_saved.py:16`、`:17`、`:18`、`:24`、`:25`。

fixture/schema、ID 唯一性、每例预期、跨例关系、生成身份、运行范围、保存结果和独立 context 的检查都写成 Python `assert`。当 Python 使用 `-O`/`-OO` 或外层环境开启 `PYTHONOPTIMIZE` 时，这些断言被移除：

- `run_lab.evaluate` 中的 `status_checks_passed += 1` 仍执行，检查本身已经不存在；跨例 `append` 也仍会把该检查名称加入结果。
- `verify_saved.main` 仍会读取 fixture、重放 `evaluate`，并在末尾打印 `"status": "pass"`，但此时来源身份和保存结果相等检查均已消失。报告有可读取的 JSON 结构不再足以代表它经过这些核验。

这不是需要新增故障扫描才能怀疑的猜测，而是从上述控制流和 Python 对断言的语义直接得到的条件性问题。本轮没有动态重现，也没有证据表明首次正式运行启用了优化模式；现有保存数值和源文件身份仍可按后文逐项核对。

**建议：** 当前可执行入口在任何声明“通过”之前显式拒绝优化模式，例如用普通 `if not __debug__` 分支抛出异常；或将必须执行的验收改为普通条件检查。不能再用另一条 `assert __debug__` 作保护。若维护修复涉及已冻结生成源码，应保留原字节与报告绑定；新验证工具/受审归档映射另记身份，不回写首次报告的 `generation_sources`。修复与未来验证由 root 决定，本代理不修改原产物。

## 分类优先级与有界解析

`checker.py:42–69` 与 fixture 合同相符：非字符串抛 TypeError；先查原始长度，NFKC 后再查长度；逐行 strip 并忽略空行；重复前缀先判 `ambiguous`；没有前缀或唯一前缀不在最后非空行判 `format_error`；再 fullmatch 数值/单位整体、查数字总数、转 Fraction 并拒绝零分母。

具体观察：

- `checker.py:8` 用 `[0-9]`，没有把 Python 的 Unicode `\d` 当成数值正文；前置 NFKC 明确支持全角等规范化形式。单位字符类的 `\d` 则用于排除后缀中的数字。
- `checker.py:59` 的 `fullmatch` 不会只读一个有利数值前缀后忽略尾句或运算符。分数允许开头符号、无符号数字分母，`Fraction` 在 24 位总数字上限之后处理；大整数输入不会先被转换再限长。
- 完整小数需要点前和点后都有数字；`.5`、`4.`、科学计数法、`NaN` 和分母符号不在正文数值语法内。固定 36 例仅实际覆盖其中明确列出的形式；未覆盖者这里是源码控制流判断。
- `checker.py:9` 的单位后缀上限为 8；数值/单位之间只放行空格或 tab。后缀语法失败统一作为 `invalid_number` 已在 README:34 与 fixture:11 声明，名称不应被解释成数学真伪判决。
- 实际字符类明确排除的是数字、空白和 `+ - * / .`；以后若正文列举“所有算术操作符”，应照源码写清实际集合，不由这段正则推导它识别了任意数学符号。未知但语法可容纳的单位仍在下一步被任务字典拒绝，因此当前固定任务不会因此通过一个新单位。

`checker.py:71–82` 先核允许单位，再用精确 Fraction 换算；转换因子必须为正，atol/rtol 非负。比较是 `abs(value*factor-gold) <= atol+rtol*abs(gold)`，没有用预测值计算相对容差。任务元数据被明确视为受信固定配置（`:39`）；本轮没有把这个教学 API 评成对任意恶意 fixture 的完整验证框架。

## 保存结果与数值/奖励对照

已逐条读到 report 的全部 36 条结果，与 fixture 的 ID、文本、预期、用途相符；保存状态的组成仍为：17 `correct`、5 `incorrect`、7 `invalid_number`、2 `format_error`、2 `ambiguous`、2 `unit_mismatch`、1 `too_long`。这是人工诊断库存，不能作模型准确率的分母。

数值项在本轮直接手核保存字符串，未调用 Fraction 或解析器重算：

| 保存定位 | 对照结果 |
| --- | --- |
| report:58–109 | `4`、`4.000`、`+004` 均保存为 4；误差 0。 |
| report:127–132、268–273 | 5 与 gold 4 相差 1；999 与 gold 4 相差 995。 |
| report:309–383 | 四种一半表示均保存 `1/2`，误差 0。 |
| report:455–460 | -2 与参考 -2 相同。 |
| report:532–533 | 长文本保存 raw_length、1031 字符：`2*513 + 1个换行 + 4个末行字符 = 1031`。 |
| report:551–602 | 0.5 米、50 厘米、50 cm 均换算为 `1/2`。 |
| report:658–663 | 0.5 厘米为 `1/200` 米，与 `1/2` 米相差 `99/200`。 |
| report:681–686、704–709、750–755 | `501/50`、`499/50` 及 1002 厘米的误差均为 `1/50`，等于阈值，因此闭边界通过。 |
| report:727–732 | `10021/1000` 与 10 相差 `21/1000`，大于 `1/50`。 |
| report:773–801 | 零参考的阈值只有 `1/100`；`1/100` 通过，`101/10000` 超出。 |

`checker.py:18–32` 把数值正确奖励与格式奖励分开。报告 17 个正确例各保存 `1 + 1/10 = 11/10`，5 个合法格式的数值错例各 `0 + 1/10 = 1/10`，其它失败类型均为 0。`correct` 布尔值在这里表示“本检查器接受并比较通过”，不是对无法解析文本进行数学证伪；更不能作为步骤标签使用。

report:135–156 保留故意错误解释但终答正确的例子并给 11/10；report:158–174 对无前缀的 4 给格式错误和 0。README:40–47 准确说明了这种可观察范围，不声称推理可靠或真实模型已学会投机。

report:805–838 的 4 个跨例记录与 `run_lab.py:61–78` 对应：两组等值、闭边界、奖励/解释边界。它们复用已有结果，没有新增 `grade` 调用。台账:11–13 记首次 36 次与保存重放 36 次，共 72 次；本轮新增调用数为 0。保存产物只能支持这些已记录的有限执行，不能证明未采样输出上的表现。

## 来源身份与保存复核范围

`run_lab.py:15–20` 固定四项生成依赖，`:23–31` 将路径 resolve 后记录完整大小/SHA。context 的四条记录与 report 内嵌 context 相同；本轮读取的四份源文件大小/SHA 也分别与它们相符。

在普通解释器模式下，`verify_saved.py:17` 按固定 SOURCE_PATHS 列表比整个身份记录，不能通过只删掉报告某个依赖来自报合格；`:24` 比完整 results，`:25` 比独立 context。它复用同一个 evaluate，准确地把自身描述成身份核验和固定诊断重放，未冒称第二套独立数学证明。优化模式风险见 I1。

saved-check:5–13 将验证工具身份和原 report 路径/大小/SHA 分开；验证器本身没有被伪写成首次生成依赖。该工具的 `identity(__file__)` 不替代生成依赖，因为被调用的 run_lab/checker 本来就在四项固定清单中。当前版本没有历史归档映射；源码有意变化后，直接拿当前字节核旧报告会拒绝，README:16 已说明应另开运行。若以后选择兼容旧报告，须新增明确的历史身份合同，不可悄悄换掉旧记录。

## 异常和已完成记录的持有方式

`run_lab.py:94` 在 evaluate 之前创建 state；`:104` 显式传入；`evaluate:47–58` 逐例更新同一对象。grade 成功返回后先记录完成计数、追加完整结果，再检查预期状态；因此预期不符时，该失败例自己的实际返回值与此前例子都已在驱动器持有的 state 中，status_checks_passed 不会把该失败例算通过（普通解释器模式）。若 grade 自身抛出异常，current_case 仍指向该例，started 已增加、completed 未增加；异常处理 `:111–120` 引用同一 state，不依赖 compute 最后成功 return 才获得局部记录。

若错误发生在 `case_text` 或 task 查找之前，`calls_started` 已在 `:49` 增加；它准确表示已开始处理一个例子，而不能严格外推为已经进入 grade 函数。当前冻结 fixture 不触发这个差别，已保存的 36/36 调用账没有因此改变。以后若输出故障统计，宜继续保留当前例与异常阶段来解释计数。

`output.mkdir(..., exist_ok=False)` 在 try 前执行，拒绝旧目录时不会向旧结果补 failure；实际新文件使用 `open('x')`。写入失败会保留已经存在的内容，并尝试写 failure；若磁盘本身不可写，内部异常打印 stderr 后原异常继续抛出，符合“不可写时不承诺完整失败文件”的边界。json 输出禁用 NaN。

这些均为静态控制流审查。本轮未运行覆盖拒绝、异常保存、部分 JSON 写入、系统中断、磁盘满、外部目录或任何故障注入；不能把对普通 Python Exception 的保存逻辑扩写成任意进程/操作系统失败都能恢复的保证。

## 本次身份清单

以下大小/SHA 由本轮只读命令取得，没有执行实验代码。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `labs/63-answer-verifiers/checker.py` | 3901 | `e1349e4d6468477fb02589db7c3dc0db73c8bd9a46362964b54f9b39f4470bff` |
| `labs/63-answer-verifiers/run_lab.py` | 5644 | `7818b72689bdd236811f957d3e2704666c9d2ed5bf478fecb496dab4b85bd6c5` |
| `labs/63-answer-verifiers/verify_saved.py` | 1510 | `9b2f22c612841e0e50939a76179b1464767a8ccd1e6b76bd4c2aa8910e5ea647` |
| `labs/63-answer-verifiers/README.md` | 4642 | `e7b7801d22bba5db9520a280aa1c8050ad99e34130e372af4f7102ceff602f62` |
| `labs/63-answer-verifiers/fixtures.json` | 8660 | `0abd10d66f9a77b19fbbda6b29ce385e57eb39bc8b744c33dd46aae7a83abfde` |
| `labs/63-answer-verifiers/outputs/cpu-formal-v1/context.json` | 972 | `423b951ce2437cc5255adf90943fe5163620e8fafcf75f74bd8e2f99268b8a37` |
| `labs/63-answer-verifiers/outputs/cpu-formal-v1/report.json` | 25991 | `7191df5ce88d5a1ba3049067463699dcf26f1960270db3fadbec03cd5f93a2f9` |
| `research/reading/verifier-course-design.md` | 7021 | `aa684530717af234cc559b1edfba0949c0562ea2320450574405c3330618aa74` |
| `research/reading/verifier-course-execution-ledger.md` | 1892 | `fb742c87643fb87488781c8d24fa6108f9004c56359895d29515c27fc09b0e75` |
| `research/reading/verifier-course-saved-check.json` | 530 | `f496db6398d4050d72c39a562f3d0cdc3527a121de48e01394278a08fa199817` |

当前没有必须追加动态验证才能完成本轮审查的问题。修复 I1 后的新入口行为如需执行，应另给具体有限预算；本轮不自行扩大。尚未覆盖一般代数等价、真实代码沙箱、任意输入 fuzz、模型准确率、神经奖励模型/PRM、真实策略奖励投机或正式正文/网站。
