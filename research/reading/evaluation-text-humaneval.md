# 1403 HumanEval：有限一手阅读

状态：2026-09-21 有限范围完成并封版。完成论文 §2、§3.2 与 Appendix A 及支撑图页、官方仓库五个文本文件；这是方法接续阅读，不是 35 页论文全文或全部执行环境审计。模型、仓库导入、生成代码、评分和旧 Lab 执行均为 0。

## 1．范围和复用

本轮先读 `research/reading/evaluation-text-code-intake-design.md` 第 8 节（209–219 行）。沿其范围，只补功能正确性、pass@k、候选槽、结果分类和执行限制，不运行论文仓库、生成代码、模型或旧 Lab，不下载题集批量跑分，不审计所有沙箱与操作系统。

用 rg 查了 research/reading、research/manifests 与 `.references` 文件名。现有 1110 的 `research/reading/testtime-course-1110.md` 145–189、455–466 行已经区分固定池覆盖、iid 统计含义和实际选答，并说明重复文字按索引保留、预定样本数和逐题聚合；本次仅读这些既有段，不重跑 Lab64。检索出现过其它论文中的 HumanEval 成绩和下游评测器缓存，不等于原版 HumanEval 已通读。本次未找到官方原论文／评分函数的既有固定阅读记录，故补读官方原件；该陈述限于本次检索范围。

## 2．已定位的版本

- 原论文：[Evaluating Large Language Models Trained on Code](https://arxiv.org/abs/2107.03374v2)，Mark Chen 等 58 位作者；官方页显示 v1 为 2021-07-07，选定 v2 为 2021-07-14 17:16:02 UTC。PDF 共 35 页。已下载并逐页提取文字仅用于定位，下载／提取不计通读。
- 作者仓库：[openai/human-eval](https://github.com/openai/human-eval)，本轮从官方 GitHub 页面嵌入的 `currentOid` 固定为 `6d43fb980f9fee3c892a914eda09951f772ad10d`。后续 raw 文件均以该 SHA 获取，不把 master 当不可变版本。
- 固定 commit 官方页面另核 `oid` 与提交时刻 2025-01-17 09:30:12 −08:00（17:30:12 UTC），它是合并提交。该地址的 `.patch` 头部是被合入的 `37c4dd…`，不将它替换为所采用树的 SHA。
- 2021 年论文与 2025 年仓库快照分别固定；没有声称此快照逐字等于论文实验当时执行的代码。
- GitHub commits API 遇公共 IP 速率限制，未用其失败结果伪造 commit 元数据；改用官方仓库页面与固定 commit 的原件。没有 clone 全库或获取任务数据。

## 3．实际阅读与来源定位

固定 README 1–115、`human_eval/evaluation.py` 1–105、`human_eval/evaluate_functional_correctness.py` 1–28、`human_eval/data.py` 1–49、`human_eval/execution.py` 1–241 行全部读完。这是五个小文件的完整阅读，不是整个仓库。

论文核心范围为 §2.1 功能正确性（跨物理页 2–3）、§2.2 HumanEval 与 §2.3 执行环境（页 4）、§3.2 的方法／提示与采样条件（页 4）、Appendix A 的全部估计讨论与证明（页 19）。实际读了这四页的全部提取文字，并逐张看了整页 PNG：因此也读到页 2 的引言续段和图 1、页 4 的 §3 开头／§3.1／§3.3 开头，以及页 19 的参考文献尾段和 Appendix B 引言。没有继续读 B 的样例页或其余附录，没有读引用论文。页 3 图 2 的三份代码只能从图像完整读出，已经查看；不是仅根据提取文字记录“读过代码”。

| 原件 | 实读范围与完整函数 | 直接定位 |
| --- | --- | --- |
| 论文 v2 | 上述四页，图 1、2、3、13 与式 (1)、Appendix A 推导 | [固定 PDF](https://arxiv.org/pdf/2107.03374v2) |
| README | 1–115，含运行前提、JSONL 例、结果说明、内存不足提示 | [固定 README](https://github.com/openai/human-eval/blob/6d43fb980f9fee3c892a914eda09951f772ad10d/README.md) |
| evaluation.py | `estimate_pass_at_k` 13–36（含内函数 22–28）；`evaluate_functional_correctness` 39–105（含 `combine_results` 93–99） | [估计与聚合](https://github.com/openai/human-eval/blob/6d43fb980f9fee3c892a914eda09951f772ad10d/human_eval/evaluation.py#L13-L105) |
| execution.py | `unsafe_execute` 12–60；`check_correctness` 63–91；`time_limit` 95–104；`swallow_io` 108–113；`create_tempdir` 117–120；异常类、读禁止流类、stdin 重定向类 123–145；`chdir` 149–160；`reliability_guard` 163–241 | [执行与分类](https://github.com/openai/human-eval/blob/6d43fb980f9fee3c892a914eda09951f772ad10d/human_eval/execution.py#L12-L241) |
| data.py | `read_problems` 11–12、`stream_jsonl` 15–29、`write_jsonl` 32–49，以及文件根路径定义 | [读写协议](https://github.com/openai/human-eval/blob/6d43fb980f9fee3c892a914eda09951f772ad10d/human_eval/data.py) |
| CLI | `entry_point` 8–21、`main` 24–25、顶层退出调用 28 | [CLI](https://github.com/openai/human-eval/blob/6d43fb980f9fee3c892a914eda09951f772ad10d/human_eval/evaluate_functional_correctness.py) |

PDF 实际 1,885,177 B，SHA256 `ebae72ea0e8a5eb2ecbccdb985aec6cc1254a7c4d29e6d4de7866db1e66c4855`。各原件、提取页、实际查看图与未读页的身份和状态分别见 manifest／ledger；没有把缓存中全部 35 份文本记作已读。

## 4．候选池、测试与分母

- 仓库一条输入是 `task_id` 加不含 prompt 的 `completion`。候选编号按同题输入出现顺序产生，不按文字去重。异步完成顺序随后按题内编号排序，写回时再沿输入顺序关联。
- 每题样本数分别进入 pass@k，最终是题间算术平均。某个 k 只有全部题的返回样本数都至少为 k 才输出；不是跳过不足题目后偷偷换分母。
- README 的 Python≥3.7 与示例安装是历史运行说明，不是本轮已安装或已执行。示例分数也不属于本书结果。
- README 简写三类执行结果；实际函数输出、上层异常与记录缺失有不同范围，见第 6 节。不能把启动失败、记录缺失、非法 JSON 都归为已完成测试的错误候选。

原论文的任务是根据函数签名和 docstring 补完 Python 函数。§2.1 用“是否通过指定单元测试”定义本协议的功能正确性；这比文本相似度更直接触及行为，但不是证明在所有输入上正确。§2.2 的原版 164 题、每题平均 7.7 个测试属于论文数据集描述；本轮没有下载或逐题审查数据集，也不能将手写原题的历史防污染动机改写成今天仍未曝光。

代码按 `prompt + completion + test + check(entry_point)` 拼接检查程序（execution 27–34）。`completion` 不是包含 prompt 的完整聊天回答，也没有通用 Markdown 围栏抽取器。1403 原创题可以先说清接收哪一段文本及其行为要求，不应将字符串与参考不同直接判作函数错误。

### 一个可用于本书的解释例子

假定题目要求“返回列表元素之和”：循环累加与调用求和函数可能文字不同但行为一致。空列表、负数、零等测试揭示不同边界，有限测试仍不能证明所有输入上的等价。这是本书纸面讲解，不是本轮运行了两段程序，也不是 HumanEval 原题。

若预先约定同题取若干候选，每条要有稳定题号和槽号。重复文字仍是不同生成槽；已有失败结果不能删掉后只在好看的候选上算覆盖。尚未收到或未能评价的槽则要单列未知：官方 harness 并没有完整的生成计划与缺失槽账，不能替本书补上这一合同。本书应分别报告计划／收到／完成评价，只有采用统计量的前提满足后才汇总。未知结果不能在没有约定的情况下冒充程序失败或通过。

## 5．pass@k：能覆盖，不表示会选中

对同题已评价的 $n$ 个候选，$c$ 个通过，固定 $1\le k\le n$：

$$
\widehat{\mathrm{pass@}k}=1-\frac{\binom{n-c}{k}}{\binom nk}.
$$

$n$ 是同题候选槽数，$c$ 是其中通过指定测试的数量，$k$ 是要考虑的尝试预算。若 $n-c<k$，没有全失败的 $k$ 索引子集，值为 1。其余情形可按源码图 3 的乘积形式计算，避免显式构造大组合数。原始 helper 不负责验证所有非法参数，调用层才用 `(total >= k).all()` 筛掉样本不足的 k；不能把 helper 的提前返回 1 搬成“k>n 自动全通过”。课程可为自己的有限函数定义明确输入校验，不冒充上游已有检查。

固定池的组合式是精确子集覆盖比例。若候选本身来自固定题、固定解码协议的独立同分布抽样，单次通过概率为 $p$，则 $c\sim\mathrm{Binom}(n,p)$，该式的期望为 $1-(1-p)^k$。Appendix A 以二项分布求和给出证明：组合系数比与 $\binom ni$ 相乘后变为 $\binom{n-k}{i}$，提出 $(1-p)^k$ 后剩余二项概率和为 1。正文 1110 已有索引子集指示量的另一种讲法，这里继承，不新增概率程序或枚举。

图 13 对照的 $1-(1-c/n)^k$ 是将样本比例塞入独立式的 plug-in 估计，有有限样本偏差；“一致”与“有限样本无偏”不是同义词。图的横轴印作 `Number of samples (k)`，但图例固定 k，正文变量及曲线说明讨论改变原样本数 n；本书应沿正文明确区分 n 与 k，不照抄该轴符号。本轮没有重算图或从图猜置信区间定义。

还须分清两种“至少一个”：评测器事后知道哪些通过，才计算候选覆盖；部署时只用某个选择规则取一条，仍可能选错。图 1 将平均对数概率排序与使用测试结果的 oracle 排序分开，足以支持这一概念差异，不需要在 1403 重列旧模型成绩。原论文 §3.2 的提示结构、停止字符串与 top-p=0.95 是原实验采样协议；不由评分仓库自动实施，也不据此编出每个 k 的完整温度设定。

## 6．实际结果分类和执行限制

| 已读路径 | 实际行为 | 1403 可以与不可以怎么说 |
| --- | --- | --- |
| `unsafe_execute` 36–55 | 正常完成检查追加 `passed`；捕获 `TimeoutException` 追加 `timed out`；捕获其它 `BaseException` 追加 `failed: {异常文字}` | README 的 `failed` 是类别概括，源码结果并非固定只含裸字符串 `failed`。语法、断言和运行异常可进入这一分支，但不能据异常字符串证明全部输入上的数学错误。 |
| `check_correctness` 74–90 | 创建进程并等待 timeout+1；仍存活则 kill；共享列表为空也补 `timed out`；`passed` 仅为结果字符串等于 `passed` | 空结果还可能来自子进程启动后在受保护区域外退出，故 `timed out` 不总是测得执行确实超时。进程创建等父层异常本身没有统一结果包装。 |
| `evaluate_functional_correctness` 62–76 | 读输入并提交 future；对 future 调用 `.result()`；全部收集后才聚合与写结果 | 无效 JSON、未知 task_id 或 future 异常可以向上抛出。它没有本书式逐阶段失败报告和预先计划的缺失槽状态。 |
| 同文件 78–103 | 所有返回 `passed` 布尔值都计入 n，只有 true 计 c；每题先算，再跨题 mean；原输入顺序写回 | 不能删除 timeout/failed 后再把剩余候选数叫原采样预算；不能将被遗漏的任务偷偷排除后声称同一套题通过率。任务覆盖检查是 assert，不是完整 schema 校验。 |
| `data.py` 15–49 | 跳过空白行；JSON 解析；默认 `wb` 写出 | 原脚本不承诺输出拒覆盖或失败时保留所有部分结果。执行函数 docstring 的 `.jsonl.gz` 与实际 101 行 `.jsonl` 不同，引用实际路径即可。 |

**已报告的 README／源码差异。** README 23–28 说执行调用被注释；所选固定 SHA 的 execution.py 50 却是实际启用的 `exec(check_program, exec_globals)`，邻近 48–49 行的“取消注释”注释也未同步。因此本书不能让读者依据 README 误以为当前文件默认不执行。此处只读发现并通知 root／章节作者，没有导入、取消注释或运行任何代码。

**保护包装不等于论文隔离环境。** §2.3 描述作者使用 gVisor 与 eBPF 网络规则的环境。所读 Python `reliability_guard` 自己明确不构成安全沙箱；它将若干函数置空、限制部分调用，不能据此推出生产级隔离。默认 `unsafe_execute` 调用 guard 时未传内存上限，因此不能把可选的 rlimit 分支称为默认固定内存配额。`time_limit` 使用 SIGALRM/setitimer，结合进程启动与包装也不能仅凭 README 的 Python 版本要求保证任意操作系统兼容。本轮没有验证 Windows/Linux 运行，也没有查 gVisor/eBPF 部署代码或做安全实验。

README 的内存不足条目还提醒：环境资源问题会让本来可能正确的程序失败。可教读者区分“在指定环境和测试下未通过”与“算法在所有正常环境都错”，不需要把 1403 扩成沙箱建设课程。

## 7．交接与未覆盖项

可直接供 1403 使用的是：文本不同与行为不同的区分、有限测试覆盖边界、n/c/k 与逐题平均、槽号保留、覆盖率与选择成功率、失败／未知与环境条件分层，以及上述固定版本源码与 README 差异。无需为课程重新跑 HumanEval。

未覆盖：论文其它实验／安全影响章节和附录全文、完整 164 题测试设计、被引论文、生成模型与温度扫描、依赖解析／安装、操作系统与容器安全证明、下游评测框架、所有失败注入。缓存提取与文件身份检查只处理字节／文本，没有执行候选、评分函数、采样、统计估计、模型或旧报告重算。研究目标在本限定范围内完成；这些未覆盖项不伪装成已验证能力。
