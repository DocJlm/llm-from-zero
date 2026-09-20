# 第 103 批：Agent 核心调用与执行控制

已全文读取 hello-agents 固定提交内 `YYHDBL-HelloCodeAgentCli` 的 20 份文件：入口、core 七个文件、四类 Agent 与 agents 入口、工具基类/注册表/链/异步执行器、三个辅助模块。新增 19 条辅助源码全文及 1 条非教程入口记录；并非 20 篇独立教程。

逐文件范围在 `systems-batch103-agent-core-and-control-flow.jsonl`。20 份原始源码 AST 通过；未导入或执行上游。社区项目副本不能被当作第八章外部 `hello_agents` 安装包的对应实现。

主要教学价值：

- 配置字段需要沿调用链追踪：保存 kwargs、声明历史上限，均不代表实际传递或执行。
- SimpleAgent 的流式方法没有工具循环；字符串工具标记碰到 JSON 数组会提前截断。工具对象与函数注册也走不同路径。
- 反思的停止词是子串判断，否定句同样可包含该词。自我反思不等于测试通过。
- ReAct 兼容 Markdown 的正则会在 `**Action:**` 后留下 `**`；MCP 展开构造抽象 Tool 与本地基类不一致；重复动作在执行后计数。
- 异步执行器收集的是未调度的协程，逐个 await 时仍按次提交线程池；辅助函数却使用未实现的异步上下文协议。工具异常转字符串后，上层“success”统计可能只是函数返回成功。

`systems-agent-control-static-examples.json` 保存独立 stdlib 正则、否定句、协程事件顺序反例。它们只验证该小段语言规则，未冒充整个 Agent 的运行结果。固定 manifest 中缺少入口引用的 version.py 和 calculator.py，已记录为打包缺口，不向外扩张安装调查。

累计 2038 条记录、592 篇独立全文；2945 份 SHA 全过。余 1061 条（P2 605、P3 456）。下一批继续这份副本的上下文构建和记忆/RAG 数据流；不改网站和共享环境。
