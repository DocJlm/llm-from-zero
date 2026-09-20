# Systems/Apps 阅读检查点 14

日期：2026-09-19。上游 llm-cookbook 固定提交 `92440ede735a6c450228cb924a5ee488a6ae6415`。

本批 21 条记录（15 全文、6 导航），新增 15 篇独立正文：Functions/Tools/Agents 7 个 Notebook；Advanced Prompting 引言及 7 个 Notebook。另读 Functions 的简介/结语/readme 与 Gradio 的 3 个导航文件。逐篇笔记在 `systems-batch14-cookbook01–14.jsonl`。Notebook 全部文字、源码和保存文本输出已读；截断输出均分页补读。图像附件与 Panel widget 运行时未冒充已读，外链原论文未按此条计全文。

刷新结果：累计 650 条记录，229 篇独立完整正文，2671 份下载 SHA256 全通过，2362 条未完成队列，8 份已读上游未完稿。队列包含支持代码、变体及非正文角色待分类，不等独立文章数。未执行上游代码、API 或云服务。

关键编辑与实验问题：

- 函数调用篇只发调用意图，却有文字宣称回传工具完成；路由篇只执行一次，天气问题最后返回街区介绍。Agent 篇才实际补齐 AIMessage、ToolMessage、tool_call_id 和再次生成。
- 类型 schema 不等业务验证。Optional 年龄在保存 schema 仍 required，仅允许 null；str 标签不等 enum。论文抽取把 hi、网址、提示语和软件项目当论文；未做证据跨度、去重或误报漏报评测。
- 手写 Agent while True 无预算，只取第一个 tool call。Panel 返回累计 panels 又追加整个累计列表，会重复历史 UI 行；这是静态推断，未跑界面。
- 高级提示多处旧讲解未同步新保存输出：CoT 英文三路均答对 3693，仍标两路错误；ReAct 作者、价格、日期的分析引用旧结果；历史事件 June9 的核查链接却指 March1。
- 自一致性示例仅打印三个采样，没有答案抽取与投票。情绪小费条件又加“最好最详细”，无法归因；生成更长同时出现 RF 定义错误和无出处数值。
- Step-Back 化学题英文开头 B、结尾 A，提取策略影响评分；原理硬编码非自动完整流程。名人引语、论文百分比与论文机构归属需原始出处核查。
- PAL 显式 allow_dangerous_code=True，保存输出也警告任意 Python 执行。新课程若做示例需隔离、资源限制及错误程序验证，不沿用直接主机执行。
- SoT 线程池确实并发 API 请求；一次提示先骨架后展开仍顺序自回归，不能沿用并行加速论断。未计时、未计总 token，论文 2.39 倍不作此示例实测。

下一队列：Gradio 5 个教学 Notebook，然后 W&B 课程及配套；再回已读 Agent/RAG 的支持代码。附图、PDF、未固定的原论文或动态源码链接仍在缺口队列。继续通读，不等待批准。
