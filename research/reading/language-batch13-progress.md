# 第五个 20 份全文检查点

累计 945 个有记录路径：684 份全文、112 重复、143 元数据、6 部分阅读。此次 20 份是 llm-algo-leetcode 02_PyTorch_Algorithms 的 07—26，逐单元阅读文字、教学源码、答案、测试和可选实验；无上游代码执行，21 的 TODO 用 AST 确认语法错误。SVG 仅图注，外链另行排队。

新增台账 language-batch13a—13i.jsonl。关键疑点：MoE 辅助损失用 top-k 重归一化概率代替全专家概率；WSD 超出总步数后学习率重新上升；GPU SFT loss mask 与 CPU 版本不一致；PPO 测试没覆盖 clip；GRPO 公式/epsilon 不一致；解码 TODO 三引号语法错误；block_size=1 分页扩容失效；Radix terminal-only 与 LCP 定义不一致且内部节点插入漏标；W8A16 测量 fp.float() 原地修改导致 FP16 输入不匹配；NF4 分位公式不能生成所给码表。详细条件均在逐条记录中。

继续 27 起，随后完成算法配套 tools、Triton/CUDA/项目和镜像差异，再补 diy 英文独立差异与 PDF/图表。任务未完成，不以此检查点结束。
