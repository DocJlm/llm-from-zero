# Systems reading checkpoint 52

新增20：10个完整Agent项目Notebook、一个扩展名为ipynb但内容是Python的入口、九配套源码。累计1443记录/546独立全文，下载2849 SHA通过；剩1653（P1=45/P2=1109/P3=499）。systems-batch52-agents01.jsonl。

对本书Agent可靠性/研究诚信的具体价值：
- ProgrammingTutor三次保存输出完整读，练习“大于threshold求平方”被下一回输入改成“正偶数”；评审混用两规则，说threshold3应[16,36]，旧题实际还应有25。不能把长评审报告当正确证明。六源码全文：AgentTool直接run，不是A2A协议；CodeRunner exec完整builtins无隔离，源码自身也警告不安全；没有运行上游。
- MeetingAction22cell完整，生成/审核/修正最多四次。静态发现剩两次时修正若需要JSON修复，会耗尽预算但仍调用最终审核；Pydantic只验证evidence非空，不证明原文支持。结构化格式检查、事实校验与预算失败可分别讲。
- RequirementClarifier13cell和tools/workflow/agents全文：无密钥明确展示内置样例，200次计时仅确定性工具，值得借鉴诚信区分。关键词出现率不是需求完整度；报告分只是八标题/非空/任一待确认词，100不能当事实质量。escape标签不解决语义注入；清history与中间产物有排错价值。
- PaperAssistant23cell无输出，摘要输入不足支持全文实验总结；outline_agent仅注释没有定义，正文宣称Reflection/PlanSolve与实际SimpleAgent不同。六检索源是真实文献入口但不证明被引陈述。
- 其余几何/股票/推荐/通用Agent均全文无输出，保留验证器、候选白名单、离线/在线边界观察，不把产品题材移入本书。MindEcho main.ipynb实为159字节Python，不能计完整NB。模板13cell明确占位，不作完成项目。
- Story NB两处硬编码API密钥样式值已看，台账不复制值、没调用；内容不进入公开教材。嵌套LLM工具调用要算真实调用成本。

全部静态阅读/版本核查，不运行API/代码，不扩产品或外部平台审计。继续剩余Agent NB与相关实现/译文差异。
