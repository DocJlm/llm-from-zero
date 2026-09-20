# 批次137–141：学术分析Agent完整源码与输入PDF

17份剩余来源完成：requirements、15份Python源码、5页sample_paper.pdf；15份Python只AST不导入执行。当前Academic Data Agent正文/源码/PDF队列清空。阅读台账systems-batch137至141，选集systems-academic-code-selection.json。固定commit b4aca1af44b7a492b4bfdec5aa100d556c65db54。

核心发现与书内价值：

- 输入context只是元数据/head5与至多2000字符背景；PDF默认前20页/最多5表，第5表后停止读后页。最大表作为主表是一种路由启发式，CSV命名cleaned不代表完成清洗。
- 控制器保存完整trace，但给LLM的是截断观察；审稿拿本轮摘要，非全部代码/数据。教学要说明摘要会丢证据。
- two-stage mandatory主要是prompt，finish没有强制阶段检查。workflow_complete只查3文件存在，不查图/非空/真实计算。文字review Accept不以artifact通过或vision Pass为硬条件。
- 工具用量/搜索状态优先模型telemetry自报，可能盖过trace；valid仅JSON字典。bool字符串false为真独立标准库例已保存。
- Python工具称isolated sandbox但实际同进程新字典exec、共享模块和完整builtins。此处仅纠正“新命名空间=隔离环境”的概念，未做安全测试。
- token fallback cl100k_base为未知模型近似；时间breakdown包含子项（review已在llm总内），不可全部相加。
- 模型裁判只改角色仍与分析员使用同一LLM。publication档位/Accept不是期刊审查或统计正确性保证；视觉只看最多3缩图与alt。

PDF核读：5物理页文字含参考条目全读；物理2–5渲染查看公式/两张图/两张表。输入是YOLOv8-BFDS水下检测论文（DOI10.1109/ACCTCS66275.2025.00215）。不扩该领域原论文检索/训练，仅核实作为Agent输入的证据。原论文**有表II消融**，旧第53批“缺消融”只能理解为当时Agent主表报告缺对应证据，不能写成原论文无消融。方法DCNv2/EffectiveSE/Concat_BiFPN与实验DSConv命名不一致，不能无实现核验就解释组件效应。七个模型的汇总行不构成某模型多次独立试验。表I Decimal算术见systems-sample-paper-metric-units.json；recall差19.114百分点，相对约23.9374%，需分清单位。

本批没有运行上游/API、邮件、模型或统计分析，没有读外部框架/论文引用；只有全文阅读、AST、独立stdlib小例与PDF原页视觉。图片细小confidence数未逐一放大，第1页未渲染但全文读。

最新2359记录/592独立全文，3028已下载SHA全通过。剩741=P2 312/P3 429，其他图片仍有缺口；全语料未完成。继续P2与必要P3。
