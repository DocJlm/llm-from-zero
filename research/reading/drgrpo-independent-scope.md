# Dr. GRPO 独立审读实际范围

日期：2026-09-20。只对已冻结包定点审读。这里的“全文”仅指表内对应文件或页，不把另一个代理的全文阅读算作本次阅读。

## 研究入口

完整读：`drgrpo-primary-handoff.md`、`drgrpo-primary-notes.md`、`drgrpo-primary-freeze.json`、`drgrpo-primary-check-design.md`、`research/drgrpo-primary-check.py`、`drgrpo-primary-check-results.json`、`drgrpo-primary-check-review.md`、`research/manifests/drgrpo-primary-dependencies.json`。

原 acquisition、record-reading、freeze 等工具和主 reading-ledger 只核冻结 SHA，没有全部语义阅读；不据此给它们记全文已读。原 freeze 全部 15 产品 + 56 来源的 71 个文件，SHA 和字节数均匹配。这是身份核验，阅读范围仍以本页为准。

## 原论文

固定 [arXiv:2503.20783v2](https://arxiv.org/abs/2503.20783v2)，2025-10-06；归档 PDF 为 `.references/drgrpo-primary/paper/source.pdf`，SHA `98243d51297f011fb5baad8a70a972d061ffbef618f1d7cfc10deea37c5887d0`。物理页与印刷页在本次所读部分一致。

| 页 | 实际材料 | 阅读状态与观察 |
|---|---|---|
| 2 | `page-002.txt`、`detail-02.png` | 整页文字和高分辨率图；Figure2 显示 0.2 和 38.2，核资源数字与结论边界。没有把本次未看的普通 page-002.png 算成另一遍阅读。 |
| 3 | `page-003.txt/png` | 整页；Figure3 的模板条件、answering/pass@8/self-reflection 口径，避免把检测到文字视为机制证明。 |
| 4 | `page-004.txt/png` | 整页；Table1 各行，greedy、3000 token 条件；准确率来自论文报告。 |
| 5 | `page-005.txt/png` | 整页；序列 MDP、终止条件、KL 设置、PPO/GRPO Eq1–3。 |
| 6 | `page-006.txt/png` | 整页；Figure4、Listing1，逐回答分母、batch token 分母和固定 MAX_TOKENS 三种口径。 |
| 7 | `page-007.txt:40–64` | 只读设置段与脚注/相邻结果起始，不看该页 PNG，不登记整页；Math-Verify、Qwen2.5-1.5B、R1 模板、MATH 训练与五项评测。此前检索命中两行只是定位。 |
| 13 | `page-013.txt/png` | 整页；Eq4–6 的 baseline/score 推导，含自身均值与严格等号的条件。 |
| 14 | `page-014.txt/png` | 整页；G/(G−1) 修正、Table4、3k/8k 不同预算。 |
| 15 | `page-015.txt/png` | 整页；附录 C 的 3k 混合数据、Figure8/9、三次独立运行均值和标准差。 |
| 19 | `page-019.txt/png` | 整页；Table6 配方和 QA judge prompt，核资源/优化器条件。 |

总计 9 个完整页 TXT+图，另 p7 一段。其余 11 页没有本次全文阅读（其中 p7 仅部分）。源 freeze 中其他页、arXiv HTML 和备用抽取文本被核身份不等于本次已读。

## 代码与依赖

来源目录 `.references/drgrpo-primary/code/`。作者 commit：`dfca49dd460ee7cc8e4a5a162c876a7fd6993b87`。源码文件 SHA 见独立 freeze 的 `primary_items`，这些值同时逐一与原 freeze 实核。

| 文件 | 实际范围 | 阅读观察 |
|---|---|---|
| `README.md` | 1–260，全文 | 当前 Oat/vLLM 安装版本、1.5B 示例、模板与资源；不是原论文每次运行的历史锁文件。 |
| `pyproject.toml` | 1–65，全文 | 项目依赖与 Math-Verify 未精确锁版本；未安装。 |
| `train_zero_math.py` | 1–413，全文 | 默认 verifier、截断与 mask、Dr.GRPO 固定长度聚合、组均值/std、与父类的分工。 |
| `evaluate_model.py` | 1–246，全文 | 独立评测 fast=False、采样默认值、逐回答/逐题/任务均值；非 pass@k。 |
| `oat/utils/ops.py` | 1–48/85 | masked_sum 和 masked_mean 的常数/随机分母；后 37 行未读。 |
| `oat/algorithms/ppo.py` | 336–574/713 | 组优势、旧 logprob、混排、PPO loss 聚合及优化调用；底层多卡实现未追。 |
| `understand_r1_zero/math_grader.py` | 974–1077/1077 | 具体 reward 入口与 fast 分支、boxed/answer-tag 约束；前部符号解析细节未读。 |
| `oat-pypi.json` | 仅 name/version/对应 wheel 发布时间与 digest 字段 | wheel 发布于 2025-06-03T05:21:03.779650Z；未全文阅读项目说明。 |

四个文本文件全文、三个代码文件部分、一个元数据文件指定字段。不声称阅读整个 Oat wheel、整个判分器或训练器继承树。LICENSE 本次只核身份，作者先前读过不等于本次读过。

## 实际执行与未执行

- 执行原 freeze 的只读字节/SHA 校验，共 71 个文件；本次独立 freeze 会再次核同一固定身份。
- 纸笔重新展开一般 G 的交叉项、九种有序对及两个表格平均数，给出中间分数，逐项与原保存结果比较。
- 原检查程序和 17 项结果都已读，没有再次运行。新增数值程序检查数为 0；不是把原 17 项改名为新的独立执行结果。
- 新脚本仅处理本批 SHA/字节身份与拒覆盖冻结，不涉及数值实验。
- 0 次训练、0 次抽样、0 次上游导入/安装、0 次模型/API 调用、0 次权重下载。没有 GPU 速度、完整多卡归一化或语言模型质量主张。
