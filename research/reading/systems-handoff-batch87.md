# 第 87 批交接：流式协议与记忆调用链

20 条：19 全文、1 纯包标记；无新增独立正文。记录 `systems-batch87-streaming-memory-contracts.jsonl`；两项自写纯字符串反例 `systems-streaming-static-counterexamples.json`。

完成 HelloClaw 增强 LLM/Agent、4 个工具、API 全部 5 文件、FastAPI 入口、CLI 两入口、依赖及前端 5 个 API 封装。只为闭合模型事件和会话保存链路，没有扩展 UI 审计。

补齐上批未决项：网页 SSE 在 agent_finish 时显式保存会话；CLI 的 achat 消费路径没有同一保存调用。网页 done 在 achat 后续捕获/flush 前发出。基类是否另有自动保存未运行核验，因此限定为可见调用链差异。

构造反例确认：工具调用的 id/name 分片分别到达会被 start 方法空值覆盖；SSE currentEvent 在每轮 reader.read 重置，event 与 data 分包时丢事件。前者不是服务端实际分片报告，后者不是线上故障报告。工具成功的另一个边界是 ExecuteCommand 非零返回码仍返回 success，action 只取 text；未执行任何命令工具。

对本书的价值：用具体事件序列区分 token 流、工具参数流、工具执行、结束事件、后处理与持久化；文件记忆不等于权重更新、统计标签数不等于核实事实数、搜索摘要不等于原文阅读。外部 hello-agents>=1.0.0 的实际解析版本未锁定/安装，保留兼容性缺口。

累计 1858 条记录 / 592 独立完整正文；2898 下载 SHA 全通过。剩余 1240（P2=782，P3=458）。继续剩余 LLM 应用配套源码，不扩展通用前端或外部产品评审。
