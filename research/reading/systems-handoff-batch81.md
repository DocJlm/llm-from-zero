# 第81批：持久上下文与保存示例的证据

20份全文（源码、依赖、作者输出和索引），新增6个固定blob；累计1755记录、583独立全文，2882下载SHA全过，剩1343项（P2=875/P3=468）。记录systems-batch81-persistent-context-and-saved-evidence.jsonl。无打开未完文件。

NovelGenerator对本书有价值的具体对照：章节恢复筛选note_type，但保存index用type；恢复还要求title含novel_id，而实际标题只有章节名，读取路径也指向workspace根而不是chapters。另一个ProjectManager保存映射，但没有接入章节agent恢复，不能据映射存在宣布已修复。get_outline未过滤索引JSON，直接取目录首项；审核所有轮都拒绝后仍会保存末轮，全部JSON解析失败可能无response_data。均是静态代码及保存样例对照，未运行。

作者保存的同一项目大纲主角是林骁，第一章和摘要却为林澈：这是可直接观察的样例差异，不是本项目测量，也没有完整日志足以确定造成差异的调用。烟雾代码只检查目录非空，所以不能证明字数/质量/一致性通过。依赖末行requepip sts>=2.30.0也保留原样疑点，不安装上游。

历史辩论余下入口/配置/服务已读：约12次LLM请求明确；SSE发阶段整段结果不是token流；单次模型timeout、wait_for总时限与底层线程取消是不同问题。代码导入ddgs而依赖列duckduckgo-search，兼容性保留待核；CLI取消分支缺sys导入为静态发现。没有开展外部网站、业务或产品审计。

继续余下P2/P3配套材料；索引、作者示例、源码均不增加独立课程数，图片及外部依赖的检查边界继续保留。
