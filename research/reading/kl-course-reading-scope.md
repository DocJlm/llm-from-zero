# 1104 / Lab60 设计前实际阅读范围

2026-09-20。此记录服务课程衔接与有限实验设计，不是重复完成整套强化学习文献调查。

## 完整阅读的笔记与既有正文

| 文件 | 本次状态 | 对1104的具体用处 |
|---|---|---|
| `research/reading/trust-region-primary-kl-notes.md` | 全文 | q作为采样分布、三估计器、支持集、值与梯度、两步前缀、原研究51项边界 |
| `research/reading/trust-region-primary-trpo-notes.md` | 全文 | 只给1104保留“旧前缀与新前缀”和KL约束含义；理论证明/CG/回溯留1105，不搬进本实验 |
| `research/reading/trust-region-root-review.md` | 全文 | 已核的原文范围、博客局部近似限定与研究接收边界 |
| `research/reading/trust-region-primary-handoff.md` | 全文 | 版本身份、原始研究与当前作者责任分开 |
| `research/reading/trust-region-primary-arithmetic-design.md` | 全文 | 复用固定三事件/两步树输入；不再次运行51关系/15差分套件 |
| `docs/zh-cn/course/11-reinforcement/learning-from-scores.md` | 1–371，全文 | 新手已有策略/奖励/回合词汇，沿同一助手的问题推进 |
| `docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md` | 1–604，全文 | score、固定样本loss、reward-to-go、EOS/分母；KL依参数奖励需要补完整导数 |
| `docs/zh-cn/course/11-reinforcement/baselines-values-advantages.md` | 1–676，全文 | 不重复价值/GAE；沿统计条件与detach的区分解释KL计算图 |

最初两章合并工具输出被总预算截断，后续补读1101第301行至末尾、1102第1–250行，与先前可见正文相接；没有把工具未显示的部分直接登记全文。1103分两段完整显示。

## 既有1007/1008的有界衔接阅读

- `docs/zh-cn/course/10-finetuning/direct-preference-optimization.md`：第54–162行、第462–468行。明确已讲有限候选KL正则目标、支持集、最优分布和β在DPO梯度与固定奖励目标中的不同作用；其他内容只定位标题/关键词，不计本次全文重读。
- `docs/zh-cn/course/10-finetuning/learning-from-a-teacher.md`：第72–114行、第271–347行、第412–469行。完整阅读这些段落，接回CE/熵/KL、半梯度、学生前缀、当前token反馈与future log-ratio、资源与质量边界；其他段落只检索定位。
- `labs/59-advantage-estimators/requirements.txt`：全文一行 Torch 2.8.0，用于选择同一既有依赖，不导入或运行Lab59。

## 本次直接读的原始材料

- `.references/trust-region-primary/blog/body-extracted-v2.txt` 全部正文、公式、两表和示例代码。它是已归档官方HTML的派生文本；本次未重读HTML字节，不把原协作者的原HTML/身份调查归给自己。没有运行其中一千万次抽样。
- `.references/trust-region-primary/trpo-v5/page-003.txt` 与 `page-003.png`：物理p3整页文字与图。直接核理论下界、最大KL、Algorithm1与实际约束的接口；本次没有再次通读TRPO16页、其余证明或历史实现。

这些实际读取文件的路径、字节数和SHA记录在 `kl-course-design-freeze.json` 的 read_dependencies；它们是本次观察的来源身份，docs可能随后由root继续编辑，不把研究计划文件冻结等同于锁死正式网站正文。

## 目前执行了什么

只执行文件检索、文本读取、原页图片查看、文件身份计算与本批设计JSON解析。尚无新概率/梯度计算程序，也没有运行39项检查的任何一项、Torch前向、差分、采样或优化器。

准备过程中一次初始目录猜测 `course/10-adaptation` 不存在，随后通过rg找到 `course/10-finetuning`；一次只统计行数的 Python 内联命令因引号传递错误产生 SyntaxError，改用PowerShell统计。两者未产生数值结果或修改输入，保留此过程说明，不伪称所有工具调用首轮成功。

后续若实现，需root先接收设计；批准状态另记新文件，主输入JSON原字节保留。不依据任何运行表现换输入或预算。
