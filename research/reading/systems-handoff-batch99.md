# 第99批交接：协议演示与验证边界

20份hello-agents主线配套源码全文：chapter6 AutoGen输出、chapter7五种测试、chapter10前14份协议例子。systems-batch99-protocol-demo-boundaries.jsonl。全部AST通过；仅另用stdlib字符串验证“加上”替换顺序与edit多行截断，证据systems-protocol-static-examples.json。未运行上游或协议服务。

对本书价值：test命名多数只是打印结果，无答案/工具轨迹断言；反思代码Agent甚至未实际run。A2A示例中research/sources/专家回复是固定模板，编辑恒approved，不能当研究质量验证；本地skills调用未走网络。协商例子第二方只返回proposal，主函数两次手动调用而非闭环协商。MCP的Memory/默认服务器是框架便利接口，协议定义需独立固定版本核实；不重复root的MCP权限审校。

累计1998记录/592独立完整正文，2945下载SHA均过；余1101（P2=645/P3=456）。下一批chapter10剩余9份，再chapter8记忆/RAG。继续只研究。
