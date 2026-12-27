# 两张表题号完全相同，能把这张表的成绩贴到另一张表吗？

2026-12-27 核 [Hello Agents 第十二章](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/chapter12/第十二章%20智能体性能评估.md#L1475-L1512)给出的检查步骤。仓库的[许可文本](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/LICENSE.txt)为 CC BY-NC-SA 4.0。本项只记录观察和算术，不分发上游预测、轨迹或题目。

## 按题号对齐，再比较每道题的预测

[早期报告](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/code/chapter12/template_output/evaluation_reports/gaia_report_20251011_012648.md)的文件名以 012648 结束。它列了两条记录，预测、参考答案和匹配标志都在同一行。[提交说明](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/code/chapter12/template_output/evaluation_results/gaia_official/SUBMISSION_GUIDE_20251011_015731.md)的文件名以 015731 结束。说明中点名的[两行预测文件](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/code/chapter12/template_output/evaluation_results/gaia_official/gaia_level1_result_20251011_015731.jsonl)也以 015731 结束。两份 Markdown 中的样本数、智能体名和难度都相同。[之前的笔记](systems-score-sheets-20261214.jsonl)已核题号和预测，本轮继续检查两行所附文本与正文的文件读取示例。

按题号检查，各自没有重复，两个题号一一对应，**两份预测中没有一道题给出了相同的答案**。早期报告的精确匹配为 1/2，后期说明写的是 0/2。把早期表格中展示的参考值当作字符串，分别与两批预测比较，恰好也得到 1 和 0。这个复算只说明两份文件的关系。后期文件没有列出自己的参考值，无法从它证明两次用了相同的评分程序与数据版本。

- 按题号连接可以回答“哪两行在做同一题”。要追认某行的得分，还需给出实际参与评分的预测文件和版本依据。
- 若只保留“题号 → 得分”，后来把预测换掉，程序依然能连接到每一条旧得分。更有用的反例是保留同一组题号，故意交换两份预测文件，检查程序能否指出源文件已经改变。

## 一道题能通过两道检查，算式仍可能错

预测文件两行的答案都和各自所附文本的最后一行一致。第一行还有一个可以脱离外部事实独立核算的除法。把原文中的数值当作题设，距离 363,104 除以展示的速度 21.16，得到约 17,159.92。原文中间值写作 17,159.86。如果用文中给出的 42.195 和 7,180 秒直接计算速度，保留分数算到最后，得到约 17,162.95。三个值取整到千位都得到 17,000。

所以，检查“答案字段是否抄对”和“取整是否符合文中数字”都能通过，仍需另查“上一行的商算对了吗”。这里不判断引述的外部事实、原始题意和单位要求。第二行逐项列出五个条目并求和，文件本身不能证明列表完整或有实际检索记录。

## 复查方法和范围

固定版本的第 1505 行给 `open` 传入含星号的文件名。本轮在示例目录里直接打开该字面路径得到系统错误，用 `Path.glob` 才列到一份符合模式的文件。若同目录中另有一次运行，取第一份也未必是本次提交。这里依据提交说明给出的确切文件名取值。

[核查脚本](agent-predictions-20261227.py)从作者快照读四份文件，用[固定清单](../manifests/datawhalechina--hello-agents.json)核对长度和 Git 对象，并复算 SHA-256、题号集合、两列预测、文本末行和分数运算。未运行模型、调用评测服务或提交结果。两个 Markdown 产物沿用[原分类](systems-batch31-agents01.jsonl)，本次逐行复读 38 行报告、90 行说明和两行预测，正文只对照相关段落。图 12.4 横向滚动范围以外的内容仍不明，不能用示例文件替代截图外的部分。
