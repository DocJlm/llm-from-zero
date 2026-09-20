# Lab57 独立审校交接

2026-09-20。审查者 `/root/olmo_lab_review/llama2_appendix`。只新增获分配的独立审校文件；未修改 Lab、设计、正式运行产物、旧冻结或正文，未提交。

## 可采纳结论

未发现当前数学核心、固定选择协议或保存验证的阻断问题。分两个有清楚时间和权限边界的阶段完成：

- **主结果披露前**：另选数值的 52 项标准库检查通过；全文静态阅读机制、协议、CLI、保存验证器。没有主 fixture 候选前向、评分、排名或留出评价。见 `merging-lab-independent-core-review.md` 与 `merging-lab-independent-core-results.json`。
- **作者固定 select/finalize 完成并授权后**：在不同 cwd 重放已披露保存报告成功；独立从保存的逐样本预测汇总验证分项，按声明顺序和门槛得到原赢家；11 个有意损坏的副本均被拒绝。原正式产物和 5 个相关 Lab 源文件的 SHA 前后完全一致。见 `merging-lab-independent-saved-results.json`。

两阶段都未改变配方、种子、候选集合、门槛或数据。保存重算不是新的独立测试，不为已经观察的成绩增加统计证据。

## 披露后实际核验

验证记录 25 条；选择名单 17 项；留出比较 12 项。保留门槛 `7/8`，按逐样本记录重算后，声明规则仍选择 `ties-keep1of3-lambda1of2`，目标验证宏准确率 `13/16`。这是核原选择的可复算性，未根据留出成绩换赢家，也未评估任何新参数。

保存字节链：

|文件|SHA256|
|---|---|
|原 validation/selection 与 holdout/selection，相同字节|`51f2533ba3b674bab9a9a428f00299153d189c828f31be047e270b19f978dd53`|
|holdout/started|`114df3dd242f8a0e993ab7a974475f17c7eb3548dc8033552753bbb5eac7d84d`|
|holdout/holdout|`86b5ab291cab69b99f356b8cb35ac9d62aa2c90f5a7fed51fb5751f939d73de4`|

完整重放实际调用 25 次 validation 候选评分与 12 次 holdout 候选评分。这里计的是候选评分函数调用，每次含两个任务的 32 行，不是单个模型前向数。

篡改范围包括来源 origin、来源多余键、完整均值参数、DARE 掩码、插入禁止参与选择的 seed、greedy 分数 alias、缺失 gate 选中权重身份、错误 gate 源 SHA、留出逐行 logit、留出汇总 CE、留出多余根键。

每例都重新写合法 JSON，并重新绑定 selection → started → holdout 的下游文件 SHA，再调用完整验证器。拒绝因此不只是碰巧发现旧哈希。前 8 类在任何 holdout 评分前拒绝；后 3 类重放 12 条已披露比较后发现具体字段不符。逐项修改路径、修改前后值、实际异常和调用数完整保存在结果 JSON。临时副本位于授权 research 前缀内，清理前检查解析后路径仍在该目录；原正式文件未写入。

此前 helper `validate_models` 单独接受 origin 改写及额外键的观察，现已通过完整保存路径的反例确认其**不是外部接受漏洞**。设计输入整文件 SHA 与保存报告完整重建提供了外部约束，不需要修改 Lab。

## 文本提醒处理情况

之前提醒“864/448 是一次 validation/holdout 评分账，finalize/verify_saved 另有重算”，已实际读到 README 中的明确说明。此建议已经解决。README 对人为来源、公开合成规则、TIES 教学平票与精确保留规则、DARE 论文恢复和现代工具默认的区别也均明确。

## 真实阅读与执行范围

首阶段范围及 5 个实际原文物理页详见 core-review；该冻结包 4 个产物、20 个来源身份已创建及独立 `--verify` 核对。**没有把全论文或上游代码登记为本次全文阅读。**

披露后新增本人全文阅读：`merging-lab-formal-run-plan.json`、`merging-lab-formal-run-execution.json`、正式 `started.json`、Lab57 README、本人 saved-check 脚本及完整输出。正式 selection/holdout 的全部字段由程序解析和完整重放比对；人工查看 selection/greedy 全部内容、报告键与 base 的两任务逐行记录，**没有冒记手工逐行读完所有 1184 条记录**。

实际执行：

```powershell
.venv/Scripts/python.exe -B -X utf8 research/merging-lab-independent-core-check.py --output research/reading/merging-lab-independent-core-results.json
.venv/Scripts/python.exe -B -X utf8 research/merging-lab-independent-core-freeze.py
.venv/Scripts/python.exe -B -X utf8 research/merging-lab-independent-core-freeze.py --verify
.venv/Scripts/python.exe -B -X utf8 research/merging-lab-independent-saved-check.py --output research/reading/merging-lab-independent-saved-results.json
```

均 exit 0。核查脚本不覆盖既有输出；日后重跑须另取名字并保留旧结果。没有实际训练、模型下载或 GPU/API 运行。

未检查：作者 oracle/checks 的全源码及其全部运行结果、1009 完整正文/六题、站点或浏览器。该审校不能替代它们。作者正在完成的这些工作留给相应交接，不在此提前登记为通过。

## 冻结入口

第一阶段：`research/reading/merging-lab-independent-core-freeze.json`，SHA256 `b85a65a76d8a2de8dd053a35d0956d19d43b4072e6803fd3bf2118d835e8f096`。

完整本轮交接：`research/reading/merging-lab-independent-freeze.json`，包括第二阶段独立产物、第一阶段冻结身份和正式保存文件；SHA 由对应生成/验证脚本打印，不将自引用 SHA 写入自身。
