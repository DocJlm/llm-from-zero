# 第82批：结构化反馈的失败边界

20条：16份全文代码/配置，4个3字节空白包文件。累计1775记录、583独立全文；2883下载SHA全过，剩1323（P2=855/P3=468）。记录systems-batch82-structured-feedback-state.jsonl，无打开未完正文。

SentenceExpand后端已完整读。Evaluator在JSON解析失败时直接说语法正确并返回True；自动演示生成会话的语法正确也是硬编码，没有evaluator参与。自动同步入口解析JSON，但prompt明确要求非JSON分隔符；流式入口按分隔符解析，缺项仍done并可回退原句。不能用这些字段计算学习效果或语法准确率。

手动路径start显示的问题没存进状态，用户提交后重新生成另一个问题给裁判；is_correct不控制阶段推进。自动SSE完成也没有写回SessionStore，后端get仍会是旧状态；进程字典不是持久记忆。读到的依赖给hello-agents 0.2.4–0.2.9范围，外部ToolAware/model_id接口没有独立安装验证。

ColumnWriter配置、树模型和入口也全文读：评分75/60为人为配置，非已校准质量线；count_words实际字符len；from_dict默认score0却needs_revisionFalse，是否被编排覆盖将在后续全文中核查，当前不提前称全链路故障。

全部是静态源码阅读，无上游脚本/API/服务执行。应用案例只用于LLM调用、状态、评测与错误处理的课程内容，不扩大UI或业务审计。继续ColumnWriter核心和剩余P2/P3。
