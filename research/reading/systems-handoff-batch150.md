# 第149–150批：协议边界、普通程序与模型调用

新增19来源，累计2427记录/599独立全文；3060下载SHA全通过；剩673=P2 249/P3 424，图片/外部依赖仍有缺口。

149：Recipe5来源全部、NetworkHealth6前端余项。Recipe三个角色串行，无数据核对便不能把“必须用真实网页”当防幻觉保证；选择prompt自带多行reason不是合法JSON，独立json.loads报Invalid control character(line4,column23)。protocol_tools.py完整30449字符两段读完：工具发现吞错误、端到端超时范围不一致，gc.collect/线程shutdown注释不证明已结束全部子任务；ANP明确概念示例。Network API流是裸UTF8 chunk而非SSE；Axios超时不自动套用fetch流。包锁仅前1800字符+全JSON结构检查，诚实记non_tutorial，未假装逐条通读106包。

150：FashionDailyDress8来源全部，6 Python AST。coordinator对象未run，真正调度是固定Python串行；CLI名为LLM建议实际simulate_llm_response模板，无模型客户端。Weather无key固定上海样例、未在返回中携带demo标记；Gradio回退仍标真实/LLM。新请求每次建Agent，页面多轮声明不代表会话记忆。代码/README都是研究观察，不把天气/饮食主题迁入书中。

证据systems-recipe-network-static-evidence.json、systems-fashion-static-evidence.json。所有上游仅静态，无npx、MCP、API、模型、Gradio执行；无营养/天气事实外部审查。继续原P2/P3。
