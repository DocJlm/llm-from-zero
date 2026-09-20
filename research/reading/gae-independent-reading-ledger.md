# 本轮真实读取范围

2026-09-20。身份详见同包 freeze；全文、局部、解析核对分别记录。审读中一次大合并工具输出发生截断，随后按候选 1—150、151—390、391—565、566—659 行分段补读；最终候选无未读段落。

| 文件/资料 | 本轮实际范围 | 具体观察 |
|---|---|---|
| `research/reading/gae-course-1103.md` | 全文 659 行，frontmatter、全部公式、两完整 Python 块、两 CLI 块、六详解 | Q/V/A 衔接完整；有限 lambda、双 mask、gamma 两种目标与 detach 条件正确；附录号和 loss 梯度措辞需修 |
| `labs/59-advantage-estimators/mechanisms.py` | 全文 148 行 | no_grad GAE、固定 tree、Fraction 基线、边界/PAD、actor/shared/compute 全读；CPU 固定输入机制，不扩为通用训练库 |
| `labs/59-advantage-estimators/oracle.py` | 全文 130 行 | 独立闭式 tree、显式有限和/混合、固定批次 score、标准库差分；不导入 mechanisms |
| `labs/59-advantage-estimators/checks.py` | 全文 57 行 | 44 标签覆盖范围与代码一致；本轮不调用 check，不复跑整套 |
| `labs/59-advantage-estimators/run_lab.py` | 全文 50 行 | 输出目录 exist_ok=False；正式计算后才检查；设计 SHA 固定；v2 失败才补 partial_results 保存 |
| `labs/59-advantage-estimators/verify_saved.py` | 全文 31 行；AST 实执行第 16—25 行四次 | 完整路径/provenance 清单/runtime 元数据校验不足；后半段静态数据依赖分析 |
| `labs/59-advantage-estimators/fixture.json` | 全文 | 与设计/批准逐项对照：18 tree 设置、六边界、固定八轨迹、右侧 PAD、预算与容差 |
| `labs/59-advantage-estimators/requirements.txt` | 全文，1 行 | torch==2.8.0；没有新安装 |
| `labs/59-advantage-estimators/README.md` | 全文 71 行 | run/verify 命令与 argparse、相对目录路径一致；明确 PAD 与回合分母不同；v1 缺数组边界如实 |
| `research/reading/gae-course-lab59-design.md` | 全文 | 固定概率/奖励/预设已知关系与未知执行结果，80 标签上限，三 backward/0 SGD |
| `research/reading/gae-course-lab59-approval.md` | 全文 | padding 是运行前单独获批，原设计未回写 |
| `research/reading/gae-course-execution.md` | 全文 | 失败/修复/成功时序、两正式尝试和正文代码重放区别 |
| `research/reading/gae-course-handoff.md` | 全文 | 作者自验与 root 正式接入/独立审校分开；数值与身份可追溯 |
| `research/reading/gae-course-freeze.json` | 全文；26 产品 + 1 依赖程序 SHA 核对 | 没有把身份核验称作再次读全部依赖 |
| `research/reading/gae-course-chapter-check.json` | 全文 | 两代码块 SHA/stdout、17 项转录与 CLI 记录；未重跑代码 |
| `research/reading/gae-course-math-check.json` | 全文 | 作者 188 公式/6 答案/2 Python 块计数；本轮不再做渲染 |
| `outputs/cpu-formal-v2/report.json` | 全文件 JSON 解析；人工核结构/来源/环境/验证摘要，程序核四基线与九行表、保存 actor 累加；不是人工全文逐值阅读 | 数字转录相符，源身份相符；未复核每条 tree 中间数组的全部 oracle |
| `outputs/cpu-formal-v1/failure.json` | 全文 | 无 partial_results；精度断言值与固定容差可复算 |
| `outputs/cpu-formal-v1/sources/` 五文件 | 全文件身份比较；mechanisms/run_lab 的完整新旧 diff 阅读；其余三文件字节与已全文阅读当前版相同，按去重复用 | 唯一数值生成修补为 child float64；runner 仅补失败记录 |
| `.references/gae-primary/paper/page-012.txt` | 局部：末 55 行，FAQ A.1/A.2、B 标题及 Proposition 1 证明开头 | 附录 A/B 定位直接支持正文修订 |
| `.references/gae-primary/paper/page-013.txt` | 局部：首 15 行，证明续段 | 与 p12 的证明标题连贯；提取文字排版乱处沿用先前研究已经视觉核过的阅读，不新冒记 PNG |
| `research/reading/gae-primary-freeze.json` | 本轮只身份依赖核对；原论文全文属先前本人已交接研究任务 | 不把先前完整 14 页阅读再重复计入本轮全文 |

未重新读 Williams 全文、原论文 14 页全部图表、历史 modular_rl 源码、Lab58 作者全部资料；对应结论依照既有冻结研究并以本章实际用到的公式作局部核查。也没有运行作者 chapter-check、freeze 脚本、数学渲染工具或完整 verify_saved。

新增标准库脚本和设计均为本轮原创，结果一次运行完成。实际新增数值差分只有共享标量例两种目标各一个中心差分；不把 18 项标签内的每个数再统计成训练实验。
