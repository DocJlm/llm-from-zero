# 下一批从哪里接

先保全本批两个报告v1的22页阅读和原始数值，不重新给通读信用。finite-checks-v2.json是原创有限算术，不是参考实现或神经模型验证。

1. **固定采用源码与模型身份。** 论文中的mistral-src已重定向至归档mistral-inference。本批只读README1–32行，尚未固定历史commit。根据7B v0.1和Mixtral8x7B v0.1的具体发布时间/发布记录选择相应历史提交或明确标注后来的维护实现；记录来源、许可、SHA。获取模型卡与config即可，不下载权重。不要把API同名别名或v0.2/v0.3配置混入早期模型。
2. **按机制读必需路径。** GQA重复映射、绝对位置/RoPE、滑动窗口的严格边界、循环cache取回、prefill分块mask、Mixtral完整32K上下文，以及Top2/softmax/加权汇合。配置、实现与论文用词若不同，逐项留证，不猜训练缺陷。没有必要读整个推理部署生态。
3. **正式教学与实验接入。** 完成早期家族专题和两篇原文带读，连接既有attention、MoE、专家派发、量化和拒答评估章节。交互围绕“窗口/层数/cache”与“八选二/门权/负载/分母”；原创实验明确CPU可跑诊断、训练与多GPU方案。先检查既有Lab可复用范围，再决定增量文件位置，避免把有限模型当47B复现。
4. **继续现代分支。** family-queue.json保留10条实际一手来源队列；优先NeMo/2410 Ministral到Ministral3的级联蒸馏，以及Small/Medium/Large与Magistral关键演进，再延展代码、视觉、音频和专用模型。目录中的26.10 Large4只是发现，不能用它替代当前原报告/卡片通读。

Seed已有采用对账见existing-reading-map.json：未读系统论文/实现继续如实保留，但没有新采用结论时不把框架全审设置成进入下一家族的前置条件。其余家族、Datawhale逐文件与Notebook练习、全书验证和公开发布仍属于原Goal。每批继续私有commit/push，完整首版验收前不公开，不标complete。
