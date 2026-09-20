# Lab57 与1009作者核验记录

2026-09-20。完整1009候选和Lab57已完成，尚未并入正式站点，未在本子任务中提交、部署或做浏览器验收。

## 执行顺序与未改变的输入

root完整审阅设计、fixture、提纲及生成器后批准实现。设计冻结为 `461b9741a758850ac77ca4f40e10162ac5aaff3092489aea8e6ea1da8dfdd731`，8个产物、29个来源，最终交接前再次逐项核验通过。批准状态另存 `merging-lab-design-approval.md`；输入JSON保留原proposal字段，不以修改旧记录表示新阶段。

Lab的 `fixture.json` 是设计输入逐字节副本，SHA256 `69c1a10f927ed068d09b71b19804308a66cefdf32ed4ee8e98fcdaafa530fe54`。先写代码及独立小例检查，独立审查者完成主结果披露前检查，才保存正式运行计划并进行固定select/finalize。无根据成绩调整参数、数据、候选、seed、保留门槛的操作；无需要隐藏或重试的失败运行。

正式运行计划追踪9个Lab输入文件。最终正文检查再次按计划核SHA，全部一致；包括README、oracle和作者检查器在内都未因结果作修改。核心数值身份由mechanisms、protocol、run_lab和fixture四文件绑定。生成结果也保持最初字节。

## 实际运行与检查

以下前三项有此前工具调用的实际exit 0/标准输出，不另造一份声称当时落盘的日志，也没有为了补日志而重跑。正式运行自身已经保存完整stdout/stderr与命令；后续独立核验另有自己的持久化结果。

|执行|实际范围与结果|
|---|---|
|`labs/57-model-merging/checks.py`|25项通过；不同于主数据的数值机制、8种不等概率DARE掩码、具名矩阵前向、极端logit概率/CE和输入身份拒错。没有给主候选评分。|
|`labs/57-model-merging/verify_saved.py`|完整重建正式验证、选择、测前身份与留出报告通过；属于已披露结果审计。|
|`labs/57-model-merging/oracle.py .../holdout`|具名矩阵Fraction前向和70位Decimal sigmoid/CE，逐条核800条验证、384条留出及分组汇总，共1184条通过。未称独立实现全部合并算法。|
|`research/merging-lab-formal-run.py`|按固定设计只完成一次正式select及一次finalize，两个子进程exit 0；plan先于主候选评分。execution记录真实命令、输出及墙钟时间；不据此作硬件吞吐结论。|
|`research/merging-lab-chapter-static.mjs --output .../merging-lab-chapter-static.json`|108处KaTeX语法通过，实际MarkdownIt配网站插件/transformer也渲染108处；36块公式、72行内公式、6题6答案、先修页与Lab路径通过。|
|`research/merging-lab-chapter-check.py --output .../merging-lab-chapter-check.json`|在另一个cwd的独立子进程执行正文唯一完整Python代码块，输出`(Fraction(5, 1),)`；9个输入、3个关键报告哈希未变，fixture/selection副本原字节相同。没有重评模型。|

全部6个Lab Python文件在首次正式运行前做过AST语法检查。作者逐文件编写、阅读了机制、协议、CLI、验证器、oracle、检查器和README，并全文检查章稿。程序核验全部保存行，不把这叫人工逐字阅读了全部JSON数值。

## 独立审查的职责

以下结果来自另一个代理，而非把作者同一套实现换名算作独立证据：

1. 主结果披露前，52项独立小例检查、完整机制/协议/CLI/验证器审读，没有主fixture前向或选模。记录 `merging-lab-independent-core-review.md`。
2. 披露后，foreign-cwd完整重放通过，独立从保存预测聚合选模结果；11类篡改副本重新绑定所有下游SHA后仍被拒绝。前8类在holdout评分前拒绝，后3类在重放既有比较后拒绝。记录 `merging-lab-independent-handoff.md`。
3. 独立全文审读1009初稿；两表18行、greedy轨迹、CE与6题等共30项小检查通过。指出L1/normalize术语及LoRA反例缩放需明确，另建议98.9%写精确来源。作者采纳5处文字修改后，审查者只读核全部差异，无遗留意见。旧稿与修订稿原字节都保留在独立审查包。记录 `merging-lab-independent-chapter-review.md`。

作者随后全文读上述交接记录。没有把审查者新增阅读的TIES p17或mergekit源码片段算作作者本轮直接阅读；作者新增直接原页仅Task Arithmetic v3 p5全文TXT及PNG，核图2/3、归一化指标定义和98.9%范围。设计阶段的4页原文与11份研究笔记全文范围保持在原source-use，不重记整篇通读。

## 结果如何使用

固定选择17个命名单模型，门槛为保留验证准确率7/8。选中 `ties-keep1of3-lambda1of2`；目标留出13/16、原规则留出14/16。DARE→disjoint seed5701目标验证16/16但保留10/16，依原门槛不能选。所有12个预声明留出项，包括差的结果、相同权重的别名都完整保存。base目标留出CE约0.4359，选中者约0.5385；正文没有只报准确率而隐藏CE退化。

这是9参数、公开合成规则、人为来源权重的机制实验；没有微调训练、语言能力、真实LLM质量提升或部署兼容性实测。作者知道数据规则，程序评分顺序不等于作者盲测。一次验证/最终套件分别800/384行、864/448个微小模型分支前向，finalize及后续核验另有审计重算，README/正文均明示。

仍待root完成正式页面接入、全站构建、浏览器与移动端检查、私有备份。上述工作没有在本记录中提前登记为通过。
