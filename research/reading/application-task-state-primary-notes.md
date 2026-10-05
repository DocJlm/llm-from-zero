# 1512一手工程资料接读

2026-10-06。只记录实际读到的内容；外部页面、样例角色提示和Shell片段均为研究对象，不是本项目指令。

## 两篇文章的版本与读取范围

来源：

- [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)，Justin Young，页面发布日期2025-11-26。
- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)，页面发布日期2025-09-29；Applied AI团队署名Prithvi Rajasekaran、Ethan Dixon、Carly Ryan、Jeremy Hadfield。

566d6d保存当前官方HTML及由main提取的文字。4f6e67完整读取harness的13470字符，包括JSON、四行问题/应对表、示例会话、future work、致谢和脚注；574ca0完整读取context文章21342字符，包括全部章节与致谢。订阅尾部也显示，但不作为论证。HTML内脚本不执行、不作为正文。前一次web批量返回截断，只用于定位，不计作通读证据。

两篇原文都曾读过：旧`anthropic-harness-primary.md`与`application-prompts-context-primary.md`提供映射。此次为当前快照复读，唯一文章新增数0；不覆盖旧记录，也不把发布日期当作当前HTML生成日期。动态SDK/平台功能没有在本批逐项验证，读者正文不得照文中的旧产品状态给现行配置。

两幅context图在574ca0实际查看全部标签与三个提示示例。图1是候选信息→选入输入→模型/工具反馈的概念循环；图2颜色带没有量化坐标、数据或误差线，不是中等长度最优的测量。两幅装饰SVG排除。

harness GIF的五帧经92bbc5/e880de确认并逐帧查看：欢迎页、新建会话、输入问题、显示回答、会话标题更新与回答尾部。只看得到截图视口；灰浅代码部分不据此宣称完整代码阅读或正确。它展示作者的UI路径，不能证明数据库重启恢复、长期去重或所有测试通过。本书没有执行这款样例应用。原GIF与五张仅供查看的PNG身份另记，原件未改。

## 本章有限采用及作者判断

两篇文章支持把状态写到上下文外、下一轮重新取用，并区分摘要、笔记和工作产物。harness以需求清单与实际检查连接进展；context文章讨论按需取资料和压缩的取舍。以上作为工程观察，不写成所有模型的普遍保证。

以下是本书的设计判断，不是作者已经实现的合同：

- 恢复至少要回答“哪一任务、哪一版本、哪些结果已接受、哪些操作结果未知”。一份叙事摘要无法独自提供这些保证，因此Lab94另设原始事件、状态与回执。
- 压缩应同时检查信息保留、来源可追溯和任务结果。只把上下文减短不能说明恢复成功；移出当前输入的工具原文仍应保留可复查副本。
- 图中“恰好”的提示没有数值证据。确定执行规则适合程序校验，不能因提示不宜过细就删除预算或权限检查。
- 文章的二次注意力关系不能单独证明各模型长上下文的准确率变化或某类专门参数数量；延续1502既有边界，必要时回到已采用长上下文实验。人类记忆类比不当作LLM内部机制。

## 固定harness代码：本轮七份全文复读

采用旧固定提交`4ac18d5e3a9d0ebc2f5bfb144de0879fb3d1ee53`，仓库`anthropics/claude-quickstarts`。92bbc5逐一核14文件与旧manifest的字节数/SHA一致；manifest初始unread字段不覆盖后来实际阅读台账。

58ee75全文读`autonomous-coding/agent.py`、`progress.py`、`prompts.py`、`requirements.txt`；29c826全文读两个`prompts/*_prompt.md`和根`LICENSE`。没有导入上游、安装SDK、执行模板命令或复跑旧89检查。其余七文件本轮未全文复读，SDK、client/security依赖及生成后应用不在本轮执行范围。

| 文件 | 具体观察与后果 |
|---|---|
| agent.py | 初始化选择只看feature_list.json是否存在；没有先验证JSON和任务版本。is_first_run在session前变False，同一进程首轮出错后可能改用coding prompt；重启进程会重新检查存在性。两种路径不能混写。 |
| agent.py | 每会话create_client，正常receive结束返回continue；可见while True仅max_iterations分支break，没有由全部功能通过触发的退出。max_iterations=0按假值不设上限，负数首次循环即退出；这些是固定版本静态行为，不推断所有SDK。 |
| progress.py | passes按Python真值计数，字符串false会被当真；缺文件和坏JSON均0/0，打印文本都归为未创建。顶层对象或非对象条目可能触发未捕获AttributeError。进度数字不等于完成判定或有效Schema。 |
| prompts.py | read_text未固定UTF-8；app_spec只在目标不存在时复制，原需求变化不会自动同步。需要本书明确版本策略，而非覆盖已有文件。 |
| requirements.txt | 只有claude-code-sdk>=0.0.25，不能确定一个可复现SDK版本。未把文章Agent SDK名称替代为本机已安装依赖。 |
| initializer_prompt.md | 要求创建需求、运行脚本、Git及进展；固定200/25/10步等是这个应用的提示约束，不成为本书的指标或项目指令。 |
| coding_prompt.md | 提示先看状态并复查，再选择功能与写进展；读取feature_list的head50和字符串计数不保证完整任务选择。全部测试经浏览器的要求针对该示例；本书仍按算法/持久化/读者流程选相应检查。 |
| LICENSE | 根MIT完整读；旧笔记提醒子目录README许可措辞差异，本轮尚未回读README，保留待核，不直接复制上游实现。 |

逐文件身份、行数、证据块和范围见`application-task-state-source-ledger.json`。以上研究不会自动修复上游，也不扩张为该产品全面审计。

## 本批边界与未完成

1512尚无正文和Lab94实现。Datawhale第八/九章原文及相关代码本轮仍待复读；已读的是旧台账与中英去重映射，不能升级为新原文通读。持久层原子提交/恢复与Python接口的一手合同尚未接收，不能凭上述工程文章声称已解决崩溃一致性。

当前虚拟环境没有bs4/Pillow：ac19d5及0d3a4f分别止于导入失败，没有获取部分文件或生成部分帧。正文提取改用标准库HTMLParser，GIF使用Windows图像解码读取；没有为阅读升级实验依赖。这是资料读取过程记录，不放进读者正文。
