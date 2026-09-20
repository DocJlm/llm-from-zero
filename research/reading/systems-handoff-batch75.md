# 第75批：上下文与多Agent编排的教学代码

20份全文：chapter6的AgentScope/AutoGen说明、AutoGen/CAMEL/LangGraph实现；chapter9两说明、01–06、maintainer及6样例文件。累计1635记录/566独立全文；2871 SHA全过；余1463（P2=991/P3=472）。记录systems-batch75-context-and-orchestration.jsonl，无打开未完文件。

对本书价值：上下文字符串、历史list、外部笔记、working MemoryTool不是一回事；01/02记忆代码已注释。三天各sleep1秒、一周后同进程立即复盘，跨会话另建实例共用笔记目录，不是实际多日运行证据。maintainer统计重扫近10条会重复累计，get_stats又不返回被demo使用的tool_calls；数字不可当可靠实测。

NoteTool返回契约在示例03中按文本ID处理、04/maintainer只认JSON，实际外部库未在本批锁定，不把矛盾直接判为某个版本已运行失败。AutoGen角色职责写“执行测试”但没配置自动代码执行/测试；result非空或TERMINATE不代表验收通过。LangGraph取前三摘要而非原网页，且每问新thread_id；内存checkpointer不代表跨进程恢复。

全为静态阅读，未运行上游/API/终端演示（含拒绝危险命令的示例也仅阅读）。下一批继续chapter6剩余游戏控制/输出schema，以明确格式约束和真正状态转移的关系；再转社区相关教程正文。保留其他P2/P3、未读图片/PDF及外部未固定库缺口。
