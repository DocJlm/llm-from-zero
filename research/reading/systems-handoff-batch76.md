# 第76批：结构化动作与学习效果声明

20份全文：AgentScope游戏5源码，4社区教程README，LearningAgent的11专家/计划/测验/摘要/存储源码。累计1655记录/570独立全文，2871 SHA全部通过，余1443（P2=971/P3=472）。记录systems-batch76-learning-and-structured-actions.jsonl；无打开未完文件。

本书价值：动态Literal、数值范围能检查结构，但不自动验证动作条件、实际能力或校准置信度。游戏里自由target、None弃票计数、随机后备动作说明评测要区分模型输出与控制程序行为，不扩成游戏产品审计。

LearningAgent的论文专家只提PDF前3页/向模型送1000字符，仓库专家只读README/给模型2000字符，二者都未使用LLM返回，固定8周/4周和难度。搜索学习资源是固定字符串；计划类继承ReAct但run是固定函数流程。测验继续入口始终给2项history，next函数len<3退回首题，因此此入口不按成绩自适应；XX%掌握度没有量表。摘要压缩20%/30%仅提示，没有测量约束。这些具体反例用于解释证据和评测，不直接变本书业务案例。

关联既读：ProgrammingTutor源码/NB及PaperAssistant NB第52批，Academic-Data-Agent NB第53批，不重复计数。LearningAgent manifest缺config.py与tests，相关依赖/覆盖率声明保留上游缺口。无执行上游/模型/网络/文件写入用户home，没把任何默认数值视实测。

剩余P2/P3持续。优先补LearningAgent主协调源码以确认会话真正保存链，再推进其他独立README；图片、PDF原页、外部完整框架不计本批已读。
