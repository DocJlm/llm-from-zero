# 从一条报错追到十个测试名

本批在[先前的 500 题比较](claude-repairs.md)上补充测试日志、评分过程和两个独立下载包。第十编同时增加带有反例的标签与合并权重练习。课程、专题数量没有增加。

## 测试状态与历史输出

[第十四编代码评分](../../docs/zh-cn/course/14-evaluation-reliability/scoring-text-and-code.md)和[复查带读](../../docs/zh-cn/papers/swe-test-scope.md#scored-line)都能到达 [Lab165 的十项清单](../../docs/zh-cn/labs/repair-submissions.md#ten-names)。Pylint 的真实记录是一次导入失败导致十个指定名字没有各自状态。另七种输入用来观察评分器在缺失、跳过、报错、预期失败等条件下怎样处理分子和分母。全部跳过时返回 1 是一个特定实现的空组行为，页面明确标注为构造对照。

[Claude 专题](../../docs/zh-cn/models/claude-repairs.md#remote-image)从同一张修复表与回归表追到远程图片读取错误。读者可查四份提交的行号，也能分别核对[14 组构造输入](../reading/swe-grading-20261211.md)、[八对历史记录](../reading/swe-output-20261211.md)与[44 个组合](../reading/swe-omissions-20261211.md)。本次没有调用 Claude、执行候选补丁或启动项目测试。

[评分实验包](scoring-evidence-bundle.json)含 15 个文件，31,910 字节。普通版和分包各从浏览器下载一份，逐件核散列并解压。只用标准库时，分别检查八个选项，逐项比较日志的十格、计分的十格、三栏数量、有效分母和判定。另从空缓存取得 79 份文件，共 3,159,476 字节，包括题集与提交 12 份、评分源码及许可 5 份、历史输出和报告 16 份、排除题号的记录 46 份。两项历史 404 只用原先观测，没有当作空报告。禁止联网后复算，所有结果相符。缺缓存、评分源码损坏、测试输出损坏及 Parquet 损坏均被拒绝。

## 标签少一项与权重多加一次

[聊天模板](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md#lost-target)先让读者检查首个标签有没有负责预测它的分数行。[双轮对话](../../docs/zh-cn/course/10-finetuning/small-sft-training.md#two-replies)接着要求数两段答案。[LoRA 保存练习](../../docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md#reload-once)把同一个对象的二次合并与新对象的重复加载分开。参考观察源于[微调练习原件与本书 Lab53、54 的对照](../reading/algo-sft-20261211.md)。

[恢复练习包](shift-reload-bundle.json)含 12 个文件，27,012 字节。两种构建的下载均用五个宽度和三个缩放系数重算。默认输入下，未合并和正确恢复都输出 6，错误重复叠加输出 4。系数为零时三者同为 8，故另保留非零对照。原实验 CPU 输入复查了两层中间值和最终输出，最大绝对差均为零，二次追加被拒绝。训练集 12 条单轮 52 项，12 条双轮 113 项，其中第一轮 57、第二轮 56。计数仅覆盖固定数据的一轮读取。

## 本地站点检查

- [普通版](scoring-evidence-build.json)为 `f3d09f264`，[分包预演](scoring-evidence-stage.json)始于 `d927d8df3`。两者的 docs、labs 对象相同，站点输入无差异。[618 项测试](scoring-evidence-test.json)全部通过。两次构建均提示压缩后存在大于 500 kB 的块。分包检查初次载入了旧审校模块的批次名，输入一致性检查立即停止。调整导入顺序并在调用前核对当前批次后，从头重跑成功。
- [浏览器](scoring-evidence.js)在 320、390、1280 像素下走过六条新增连接和一条从实验返回带读的链接。分别检查正文 16、19、22 像素时的布局、键盘选择、展开答案、手机实际下载、搜索和书签。三次回到解释 507 至 508 行的段落，纵坐标差均为零。另查看普通版三幅截图，分别显示首项跳过、全部跳过和真实记录。[普通结果](scoring-evidence-ordinary-browser.json)与[分包结果](scoring-evidence-staged-browser.json)含相同的画面散列、运行记录及计数。
- [可达性](scoring-evidence-routes.json)从 180 节课接到 102 个模型页、144 篇带读、109 个实验页和一份资源指南，共 536 篇正文。加七个导航页共 543 页。[来源展示](scoring-evidence-sources.json)重新检查渲染结果，沿用上轮 410 个模型来源与 142 个带读地址的响应。新增正文中的测试文件则有独立的下载与校验记录。
- 初次读取本地普通检索块时出现连接重置。保持原有检查，重新完整执行成功。[普通索引](scoring-evidence-index.json)与[本地分包索引](scoring-evidence-pages.json)均为 182 块、9,374 个检索文档，586 条查询前 16 名逐位相同。新增的七个查询都把目标段落排在第一位。
- [普通站下载](../reader-archive-audit-v1/production-downloads.json)从 272 页取回 168 个 ZIP，1,003 份 Markdown 或许可文件中 728 条相对引用没有缺件。[分包](scoring-evidence-staged.json)中 139 个站内 ZIP 与 29 个待发附件均有对照。站点 6,165 个文件，共 759,958,733 字节。检查 12,536 条正文内链、9,696 个页内定位、20,381 处公式。[课程翻页](scoring-evidence-pagers.json)正反各 179 对，跨越 16 个编界。

[实验检查程序](scoring-evidence.py)和网页只运行在本地。仓库与站点公开仍取决于[首版清单](../first-edition-remaining-20261021.md)的完整核验。
