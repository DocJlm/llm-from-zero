# 第 11 编基础研究交接

2026-09-20，`rl_foundations_primary` → root。限定任务已完成，等待 root 内容审阅；未改 docs、labs、README、Git、部署或他人分配路径。

## 完成范围

- Williams1992 REINFORCE 原论文28页全文、两份附录；关键17页PNG核对。PDF SHA `f033dd17e83c246e1ba908b01772a8dc79df51c6451ced1eb5292edc833ee4d3`。
- PPO arXiv1707.06347v2，2017-08-28，12页全部原图，正文、附录A/B、全部6图6表；第12页49行表格又对照plain文本。PDF SHA `e78feadadbdbb0b601b3c2bcc81404722cd431a489b307545f9b7bea1e8c4f5b`。
- OpenAI Spinning Up固定commit `038665d62d569055401d91856abb287263096178`；2个实现文件、2个官方文档、LICENSE，共5文件1,246行全文。仅解释baseline/return/advantage/clip/KL/终止语义相关实现，没有跑上游训练或审计整个依赖栈。
- 原创有限空间检查27组全部通过；10个中心差分坐标，h=1e-6，容差2e-8，最大已观察误差约1.64533e-10。数值先写入设计文档才运行，无随机训练结果。

## 可直接使用的内容

`rl-foundations-primary-paper-notes.md`：两动作直觉→score推导→baseline条件→轨迹/因果性→旧数据与比率→PPO分段clip→KL对象→GAE有限式与终止→原文证据和局限。

`rl-foundations-primary-page-ledger.md`：每页真实观察、实际图像范围、代码全文范围。正文读取与下载清单没有混用。

`rl-foundations-primary-code-notes.md`：固定源码行号和公式对照，涵盖shape、stop-grad数据、actor/value分离、entropy仅记日志、clip fraction与零梯度比例不同、KL早停非投影、terminal/epoch重合优先级。

`rl-foundations-primary-teaching-outline.md`：供1101–1103优先写作的三组顺序建议，未强定 root 正式编号。讲解可先启动，不需要先把全部RL论文读完。

## 最值得保留的反例

1. p=1/4，奖励(3,1)，期望梯度3/8；baseline取0、1.5、10均保持期望，方差分别75/64、3/16、675/64。scalar最小方差baseline2.5不等于平均奖励1.5。
2. 两个独立样本用含自身的batch平均奖励做baseline，期望梯度变成3/16；leave-one-out为3/8。这是有限例子，不能当作GRPO全分析。
3. 两步概率树完整回报、reward-to-go、状态baseline的梯度都为(5/9,1/4,1/4)，与直接枚举目标的差分一致。
4. 完整路径比率能恢复新策略回报11/6；只改最后动作比率得到5/3，旧状态分布仍在。
5. PPO ε=.2，同一旧策略和优势下，新p=.6与.99都取得surrogate .2；后者ratio为1.98/.02、KL(old||new)=1.61446。clip没有硬约束ratio。
6. 单个采样log比率KL估计可负，完整KL仍非负；old与reference是两种不同对象。
7. 两步γ=.9、λ=.8的GAE+V并不等于SpinningUp独立计算的return target；真正terminal和预算截断不能混为一谈。

## 有界疑点与未完成项

- **GAE、TRPO原论文未通读**；现代RLHF、RLVR、GRPO另需原文。没有把PPO内的引用当作已经读过。
- PPO表2的末期tie只有1个，表6四舍五入的Pong20.7/20.7和Venture0/0/0可见2组相同显示值；未取得未舍入数据，不确认原因、不自行改作者统计。
- SpinningUp主循环若环境done恰与epoch尾部重合，仍按epoch_ended条件bootstrap；只确认分支事实，没有环境运行或性能影响估计。原创教学实现应先定义终止语义。
- 本研究不是2017基准复现，不包含语言模型PPO训练，不代表整编或首版验收。

## 文件与复核

本包只有 `research/rl-foundations-primary-*`、`research/reading/rl-foundations-primary-*`、`research/manifests/rl-foundations-primary-*`。原始快照另在 `.references/rl-foundations-primary/`，不提交。

运行算术：`.venv/Scripts/python.exe -B -X utf8 research/rl-foundations-primary-arithmetic.py`（默认JSON到stdout）；`--output 新文件路径`拒绝覆盖。结果文件 `research/reading/rl-foundations-primary-arithmetic.json` SHA为 `6d26845afd85dfb8e6a4e8c7f1484e1a6df6e48fa43f8aab12ac64a1b972e3ce`。

来源/产品完整身份以 `research/reading/rl-foundations-primary-freeze.json` 为准；用 `.venv/Scripts/python.exe -B -X utf8 research/rl-foundations-primary-freeze.py --verify` 逐项检查。本文只交接实际范围；root仍需审阅后纳入章节。
