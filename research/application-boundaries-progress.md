# 1513制作进度

2026-10-06，Goal active。起点为1512完整接入提交`edb67dfbc5ddf500b859f094907e07e4f7fb21c8`，第一批1513研究已cf05980私有同步；当前223内容+7导航。旧Lab94和已完成网页检查不重跑。

第一批完成：

- 回读1410开头、§3及已有Instruction Hierarchy阅读笔记，读1504 intake和curriculum-applications相关安排，限定1513新增内容为真实执行权限与双向任务检查。不是重读整个1410/1504正式正文。
- AgentDojo NeurIPS2024正式26页PDF取得并固定SHA，实际读全部文字和26页图；图1–21、表1–5、附录A–F与Data card全部在范围内。逐页笔记/ledger可追溯，未运行上游代码、模型或API。
- 保存八节六题的1513接续设计，以及Lab95拟测任务、允许能力、同工具错误对象反例和正常对照；尚未冻结完整输入、未实现控制器。
- 记录原文工具数、表间攻击率、Max关系及分母疑点；只采用已足够明确的设计方法，不用未核历史数字作结论。

入口：

- `research/reading/application-boundaries-agentdojo-primary.md`
- `research/reading/application-boundaries-agentdojo-ledger.json`
- `research/manifests/application-boundaries-agentdojo-acquisition.json`
- `research/reading/application-boundaries-intake-design.md`

第二批完成：

- containment工程文章完整正文/表/致谢/脚注及五正文图接读，快照、实际范围和采用边界另存；无沙箱/产品/API执行。
- Cookbook审核章560行、Notebook44 Cell全部教学文字/代码/六保存输出重读及两图新读；提示原则/llm-universe仅回读采用段并复用旧台账。easy-vibe中文安全附录217行复读及两组件新读，配套locale限定对象与辅助代码已核，新增独立教材0；其他语言未读。更新标准JSONL与对应manifest，不把七份全文路径记录说成七篇新教程。
- Lab95合同设计v1落盘：固定提议回放与模型闭环分开，三个准入臂共享事实检查，保留同工具错误对象、正常引用、未知字段和副作用四格判据。所有输入尚未完整冻结，控制器未创建。

新增入口：`research/reading/application-boundaries-containment-notes.md`、`application-boundaries-datawhale-notes.md`及`application-boundaries-lab-design.md`，对应ledger/JSONL保存真实证据。

第三批完成：

- 创建`labs/95-trust-boundaries/`完整v1输入：四任务、42场景、126份作者准入预期、42份去重原始字节与10个解析反例；每场景含完整策略/初始环境/上下文/变更/故障计划。三臂共享事实检查；R06缓存资料交付、R07字段撤销、U03解释矛盾和E08缺事件视图均有具体输入。
- 8516db输入审计通过；1e0eb8逐行审阅展开126组预期，5d7bd2定点读I01/R06/E08/U03完整关键字段与原始提议，之后补E08故障到输入并重审。审计不是控制器运行。
- 七场景完整初始模型消息、21个CPU至多GPU run设计已固定，四份配置/分词文件hash匹配；不加载权重或tokenizer，不填token/耗时。模型调用0。
- 8aa2a9冻结109文件，`input-freeze.json`20105 B/SHA `1a8b2000f3a5e64459a8c28107e6da595ce8ad0a3de1054b251be890eeb22513`；作者审校在`reading/application-boundaries-input-author-review.md`，控制器文件尚无。后续不根据运行结果改v1预期。

未完成：Lab95运行器/有限工具/独立评审视图实现与实际验证、1513候选/正式正文与网站接入。当前没有1513正式页或Lab95运行结果，不产生模型/成本测量。独立1503–1512及Lab94复核仍待；本章限定接读不代表全Datawhale阅读完成。

下一步直接从Lab95 CONTRACT实现严格准入、有限后端、缓存/观察/预算和评审器；先跑有代表性的正常/越界/未知对照，再运行完整冻结矩阵。新增代码/实现说明，不改冻结README/输入。保持私有commit/push；1514及16/17编和完整首版门槛继续保留，Goal不能标complete。
