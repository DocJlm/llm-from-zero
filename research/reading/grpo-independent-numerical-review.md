# Lab62 冻结数值包独立审校

2026-09-20。对象为 `cpu-formal-v1` 首批冻结数值包。原 report 为 4503808 字节，SHA-256 `a29e018fb07f7094f7c10148747d44007ba5266938c272871a711de199e78214`；numerical-freeze 为 4703 字节，SHA `f6639cba25b7aedc828cb3548781039bd53639ca232cee4d3d2ab3a6a37f743d`。

结论：本轮未发现已保存普通执行数值的实质错误。28 项实际由原 report 的 25 项数值检查与另行绑定的 3 项存储检查组成；七阶段与来源绑定一致。发现两项维护缺口，已在审阅中通知 root：优化模式会省略部分命名断言；存储阶段中途失败时已完成的局部记录没有及时交给 driver。它们不否定原成功结果。cwd 依赖另列为文档运行边界，不据此扩张路径支持范围。

## 实际阅读、程序预算与覆盖边界

先全文读交接 1–27 行、implementation-preflight 1–9 行、run-plan 1–64 行、numerical-freeze 1–124 行，再全文读下列六份源码，输出均未截断：

| 文件，均位于 `labs/62-group-relative-objectives/` | 范围 |
| --- | --- |
| `mechanisms.py` | 1–209 |
| `oracle.py` | 1–196 |
| `checks.py` | 1–187 |
| `protocol.py` | 1–170 |
| `run_lab.py` | 1–76 |
| `verify_saved.py` | 1–38 |

先落盘 `grpo-independent-numerical-review-plan.md`，随后恰好使用两次标准库 JSON 脚本：

1. `research/grpo-independent-inspect-saved.py` 读取原 report、storage-checks 和七阶段 JSON，提取结构/计数/13 项摘要/4 条已存 FD/固定 metadata；结果为 `grpo-independent-numerical-inspection.json`。第一次工具展示在中部截断，已用普通文本读取补读输出文件 895–1380 行的剩余目标、exact_means、FD 与动态账目。
2. `research/grpo-independent-compare-saved.py` 做身份、JSON 相等、已保存数据重聚合及 6 组既有解析关系比较，结果为 `grpo-independent-numerical-comparisons.json`。20 个命名保存关系比较全部成立；这 20 项是本次只读审计项目，不是作者 28 项实验的重复计数。

没有导入或执行作者模块、没有重放保存验证器、没有计算新目标/新梯度/新 FD、没有新参数/组枚举、没有 autograd、训练、抽样、模型/API或故障注入。13 项“重聚合”只加权已有每组标量/向量，不重新求解策略函数；计数形式也只使用已存代表组值，不能冒称独立实现了作者 oracle。随机分母两个精确分数没有在本轮从零重新枚举推导。

4.5 MB report 和重复阶段数组由 JSON 解析与有限结构比较覆盖，不声称逐字符人工通读所有重复 token 矩阵。两次后续相对/绝对保存 CLI 的执行事实来自 handoff:13；本轮未读取它们当时的完整 stdout，也未重跑。未重新阅读原论文、上游实现或整份设计来源集合。fixture 在先前设计审校已全文读过，本轮核其字节及 report 内嵌内容一致。

## N1：优化模式省略部分命名条件，但仍可报告全部通过（P2）

**定位：** `checks.py:85–88`、`:99`、`:113–120`、`:127`、`:157–165`；当前 `run_lab.py:1–18` 与 `verify_saved.py:1–12` 没有优化模式保护。

Python `-O`/`-OO` 或非零 `PYTHONOPTIMIZE` 会移除 assert。这里包括统计均值/符号、epsilon 尺度差别、概率与 token 库存、计数对应关系、行列式、PAD/确定性梯度和全同优势等关系断言；`checks.numeric` 仍在 185–186 行直接返回 25 项标签，两个 CLI 仍能报告 28 项。

本包大量 `close` 和 `if ...: raise` 校验仍会执行，**不能因此声称优化模式会接受任意被篡改的报告或关闭所有来源校验**。缺口是把实际省略的检查仍当作已执行的命名条件，而且入口未限定所需解释器模式。现有普通运行的来源和数值对照不受该条件性问题否定；本轮没有证据认为原报告是在优化模式下生成。

建议当前执行/核验入口在导入数值模块、创建目录或进行重建前使用非 assert 的优化模式拒绝；也可将必须执行的关系改为普通显式检查。不得再用 `assert __debug__` 自我保护。维护补丁需保留当前冻结生成字节与原报告绑定，未知生成身份不能通过随意替换来源行放行。本轮未执行优化模式验证。

## N2：第七阶段中途失败会丢失已经形成的存储检查细节（P2）

**定位：** `run_lab.py:55–56`，`protocol.py:143–162`，异常保存 `run_lab.py:66–72`。

数值阶段把容器预先放入 driver 的 state；但存储阶段写成 `state['storage_checks'] = protocol.storage_contract(report, output)`，只有函数成功返回才赋值。函数内部 `records=[]`（144 行）和 `rejections=[]`（155 行）均是局部容器。若正例核验已完成、前几个篡改已拒绝，后续篡改却意外被接受或出现未捕获异常，那么这些已完成记录不会进入 failure 中的 state；只能留下更粗的全局 AUDIT 计数。即使把 records 传出去，若 variants 到循环全部结束才挂到 records，也仍丢失此前逐个拒绝的证据。

**具体修复合同：**

1. driver 在调用第七阶段前创建并持有 `state['storage_checks']`（或明确命名的存储阶段进度对象），显式传给函数。不要等待函数 return 才拿到容器。
2. 正例核验完成后立即追加已完成记录。进入六篡改循环前，将含 `variants` 列表的进行中记录挂到同一 driver 对象；每次得到拒绝结果，立即追加到这份共享列表，而不是只留在局部 `rejections`。
3. 将当前存储检查/变体名放进现有 `current_unit` 或 `available_partial`，并据实记录已开始/已完成数。遇到意外接受/异常时，保留前面已完成条目与当前失败位置，不把未执行变体补成通过。
4. 只有全部条件完成后才将该项标为 passed，再按原成功 schema 形成存储报告与第七阶段快照。失败进度格式可单独说明，不回写原成功 report 或旧七阶段文件。

当前已经成功的 storage-checks 和第七阶段恰好都完整保存，因此本缺口没有造成现有结果丢失。它是未实际触发的失败路径合同问题；本轮只从控制流确认，没有故障注入，也不要求为了本审计重新执行数值失败分支。

## cwd 作为运行说明边界

`protocol.py:163` 把绝对 report 路径转为相对 ROOT 路径，再交给使用当前 cwd 的 `identity` resolve。只有 cwd 为仓库根目录时，这个相对路径身份比较才对应同一文件。若在其它 cwd 运行 driver，即使 `--output-dir` 是合法绝对路径，第 28 项也可能失败。

本次原命令在根目录运行，与现有合同相容。README/正文应明确从仓库根目录运行；不要将本次“相对/绝对路径一致”扩大成任意 cwd 都可用。当前不为此新增路径实验，也不要求扩张已批准的路径契约。

## 81 / 15、13 项目标与固定旧测度

`mechanisms.py:34–54` 对固定三分支的 G=4 有序组形成 81 条；每条质量为四个旧概率之积，不是均匀 1/81。`oracle.py:6–21` 按 `n_A+n_B+n_C=4` 的 15 个计数组，以 `4!/(n_A!n_B!n_C!)` 乘旧概率幂。独立路线没有导入 mechanisms。保存库存两路权重各和为 1；每个计数组的 multiplicity 与其已存有序组数、质量之和相等；有效 token/PAD 为 1080/540。

`mechanisms.py:57–65` 明确产生 3 个结构配置×old/probe 的 6 项，加 7 个 old 点单因素诊断，共 13 项。`:77–90` 分母分别是 G、G×各回答长度、该组有效 token 总数、G×固定长度 5。`:105–107` 聚合始终用已存旧组质量；没有在 current 参数变动时重抽组或重算其测度。ratio 只在首 token 变化，确定性后续与 EOS 的 ratio 为 1、参数梯度为 0，仍贡献有效长度和可能的目标常数项。

正优势取 `min(ratio,high)*A`，负优势取 `max(ratio,low)*A`。主路线 `mechanisms.py:85` 在恰好折点保留活动侧，oracle:76–77 在恰好折点选择平台侧；本 fixture 的 old 点 ratio=1，probe 为 1.25、0.875、1，均不在所用 1.2/1.28/.8 折点，FD 小扰动也在同一区段。这种折点约定差别不改变本包任何已保存值，不应把有限固定点审查扩成所有不可微点导数唯一的声明。

oracle:58–102 从计数、二值奖励比例和分支长度独立构造目标/解析梯度；checks:130–137 对照主路线全部 13 项及每 token 明细。原保存里没有单列 13 份 oracle 聚合产物，本轮没有执行它；源码逻辑审查与本轮已有记录重聚合各自是不同证据。后者 13 项最大差异为 `2.220446049250313e-16`。固定组的 group-token mean 与 sequence-sum mean 的 G/N 倍数核对最大差异 `5.551115123125783e-17`。

## 解析关系、随机分母与教学边界

本轮六组有限比较的具体范围见 comparisons JSON。既有手推关系与保存分数一致：

| 关系 | 已保存值 |
| --- | --- |
| 真实回报梯度 g | `(3/16, -1/8)` |
| 包含自身均值 | `3g/4 = (9/64, -3/32)` |
| LOO | `g` |
| 固定长度 5 | `(9/320, -3/160)` |
| 逐回答长度均值 h | `(161/2560, -59/1280)`，`det(h,g)=1/1280` |
| 随机组 token 分母的已存精确结果 v | `(3087433/65345280, -18221/549120)`，`det(v,g)=25387/80424960` |

逐回答长度 h 仍可由 `3/4*(E[R s/L] - (1/4)E[s/L])` 得到。保存的随机分母 v 与浮点加权聚合相符、两个分量算出的 det 也相符；本轮没有另行求出这两个精确分量的完整枚举推导，不能把对照说成独立重证了所有精确分数。

源码对随机分母逐组使用 N 再取期望，没有把 `E[U/N]` 偷换成 `E[U]/E[N]`。固定组整体尺度关系不保证跨组仍是常数比例；det 方向明确为“该梯度在前，g 在后”。它只能证明这个有限例子的方向差别，不证明真实语言模型性能改善、输出长度趋势或普遍偏差大小。

`centered_score@old` 的目标值为 -0.234375，梯度却仍是 3g/4，并非错误：这里记录的是包括确定性 token 常数项的替代目标，不是 J=p(A) 或准确率。handoff:25 已说明。三结构配置也明确 beta=0、指定 std/epsilon、未集成完整 DAPO 动态过滤/dual-clip，不应在正文称作各论文训练方案的完整复现。

统计计算为 G≥2，样本方差除 G−1，epsilon 加在 std 后。展示组 ABBC 的均值 1/4、样本 std 1/2，与含自身均值和 LOO 系数一致。零 epsilon 的非同分组正缩放优势不变，正 epsilon 不精确不变；全同组在正 epsilon 下为零。长度 metadata 的全体均值 7/16、删除后 7/12、mask 身份不同于重算 baseline，未输出 mask 后 loss。

动态流账为生成 24 回答/78 token，使用 8/25、同分淘汰 12/44、合格裁余 4/9；首次批上限不足与数据耗尽分别命名，均无更新。微批 token 权重恢复 37/25，各题等权均值为 3/2；这些只比较固定元数据，没有模拟生成或真实算力成本。

## 四个 FD 坐标、缓存和真实计数口径

`oracle.py:163–194` 的 key 是整个固定 cfg 的规范 JSON；完成后保存 4 条结果并在同进程返回 deepcopy。首次 run 在 `run_lab.py:39–41` 先带 state 进入 FD，随后数值检查和保存检查使用同一缓存。没有依据运行结果增加坐标或步长。

FD 只改变 current theta；count_rows 从固定 old probabilities 取测度，优势由固定 counts/reward/epsilon 计算，长度和 mask 不随扰动变化。四坐标分别为 old/GRPO 的 z_A、z_B 与 probe/DAPO 的 z_A、z_B；每个正负各一项，共 8 目标求值。它核固定旧测度替代函数，不是移动采样分布的总导数。

保存 execution 实际计数为 81/81 ordered、15 counted、1053/1053 主路逐组求值、4/4 FD 坐标、8/8 FD 目标求值。四条保存记录都为 completed，最大原 FD 误差为 `1.470495947231143e-11`，低于固定 2e-8 门槛；analytic 与对应已存主路线分量相符。本轮只读取这些值，没有再用正负目标重算差分或执行任何 FD。

原正式进程的 `AUDIT` 从保存核验入口开始计：7 次 validate_report、4 次进入数值重建、1 次完整完成；最初直接调用 checks.numeric 不计入。两次后续 CLI 是新进程，会各重建同样 4 个坐标；因此“只有4坐标”指不同坐标集合，不能写成整个制作过程总共只做4次坐标核验。缓存不会跨进程存在。

## 25+3、六篡改和阶段保存绑定

原 report.status 为 numeric-complete，仅有 01–25；execution 只声明已完成前六阶段。storage-checks 单独记录 26–28、原 report 完整身份和第七阶段身份；本轮两文件拼接得到连续 01–28，没有回写原 report 冒充预先完成存储检查。

六篡改的实际源码与保存拒绝范围是：

| 名称 | 改动 | 拒绝范围/保存异常 |
| --- | --- | --- |
| old-probability | report 内嵌 fixture 第一个旧概率改 1/3 | 固定 fixture 内容，ValueError |
| epsilon | report 内嵌 epsilon 改 1/1000 | 固定 fixture 内容，ValueError；不是额外执行另一个 epsilon |
| valid-denominator | 第一配置第一组首 token 权重改 .99 | 数值明细重构，AssertionError；该 AAAA 组优势为0，所以这是权重明细检查，不是非零 loss 扰动 |
| dynamic-budget | generated token 78 改 77 | metadata 重构，AssertionError |
| gradient | 第一配置聚合梯度首分量改 123 | 数值聚合记录重构，AssertionError |
| source-inventory | 第一来源路径改 other/fixture.json | 完整来源身份，ValueError |

每次只是原报告的内存深拷贝；没有改正式报告、源码或 fixture 文件。它们证明这些指定字段的指定篡改会被拒绝，不证明任意篡改/安全攻击都已覆盖。三项在进入数学重建前被拒绝，正例加另外三项构成 4 次重建进入；动态预算篡改到较晚的 metadata 才失败，FD 仍复用进程缓存。第 28 项执行了既有目录拒覆盖及根 cwd 下相对/绝对 report 身份比较。

七个阶段文件本轮均核实际 SHA；其已完成阶段列表、当前阶段、实际计数、可用结果 key 集、生成来源/fixture/provenance 与原 report 相应部分相等；第七阶段 storage_checks 与 storage 文件相同。前六阶段确实把 ordered/evaluations/FD partial/metadata 容器挂到 driver state；失败时已有数值状态能由 `run_lab.py:66–72` 保存并对非有限值作带类型文本处理。阶段快照不是恢复训练 checkpoint。第七阶段已完成证据的中途持有例外见 N2。

## 身份与后续交接

本轮必要绑定比较实际核到了 numerical-freeze 的 20 个产物与 2 个依赖、report 的 6 个生成来源和 4 个 provenance，全部相符；这只是字节身份，不等于通读这些依赖正文或冻结脚本。verify_saved 自身是核验工具，未伪列为首次计算来源；run-plan 在生成前绑定六源与当时核验工具，report provenance 再绑定 run-plan。未来修复若改变生成源，应保留本时点来源关系和原包。

本轮只新增以下文件：review-plan、inspection、comparisons、本 review，以及两个 `research/grpo-independent-*.py` 只读脚本。两项维护缺口交 root 安排受审归档修复；root已通知作者暂停最终 chapter freeze。cwd 条件交 README/正文明确，不强行扩大路径支持。原报告和原设计记录未改；正式 1106 正文、README、网站、修复后新入口、真实异常保存和全部外部 CLI 行为仍未在本轮覆盖。
