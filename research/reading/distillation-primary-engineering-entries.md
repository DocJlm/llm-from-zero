# 2025/2026蒸馏工程资料：已核入口与待读范围

检索/入口核实日期：2026-09-20。以下仅补充后续调查入口，**不属于本包三篇全文论文和所选TRL实现的已读主证据**。网页可能继续改动，采用时应再冻结并通读正文、图表和配套代码。

| 入口 | 当前实际阅读状态 | 后续值得核查的问题 |
|---|---|---|
| [Thinking Machines：On-Policy Distillation](https://thinkingmachines.ai/blog/on-policy-distillation/) | 官方网址可达；标题、Kevin Lu署名、2025-10-27日期已核。保存完整HTML快照，但只读入口及搜索返回的部分正文；未逐图/未通读，不能因下载了HTML而记全文。搜索结果另外显示June2026模型替换说明，采用配方前必须回核新旧实验/代码身份。 | token级logprob反馈、stopgrad/score-function与GKD半梯度的区别；“便宜9—30×/50—100×”各自分母、是否计teacher生成和已有SFT；引用结果是否含外推；不同LoRA/rank与context条件；知识更新后行为恢复评测。 |
| [Tinker官方：Model Distillation recipe](https://tinker-docs.thinkingmachines.ai/cookbook/recipes/distillation/) | 搜索确认官方文档入口，读到简介片段；未通读、未固定cookbook提交、没有执行/支付API训练。 | 原始2025实验与2026可用模型切换；按采样token logprobs的损失怎样估计；discount future KL的默认与可选项。 |
| [Tinker官方：SDFT](https://tinker-docs.thinkingmachines.ai/cookbook/recipes/sdft/) | 官方页可达，搜索片段确认其定位是对2026研究“Self-Distillation Enables Continual Learning”的实现；本轮只读入口/概要及目录，未通读其算法、数表或原论文。页面发布日期本轮未核，不把2026研究年份当网站初发日。 | 教师看到gold而学生看不到的不同条件；同参数角色、冻结方式；文档标题下“paper做什么”和“Tinker实现什么”有专门区分，必须独立核其近似而非只抄公式。 |
| [HuggingFaceH4：Unlocking On-Policy Distillation for Any Model Family](https://huggingface.co/spaces/HuggingFaceH4/on-policy-distillation) | 官方团队Space入口可达、标题已核；具体文章/图表没有全文阅读，文章精确版本/日期待核。 | 跨tokenizer/跨模型家族如何对齐，避免直接按token ID作KL；工程配方成本与原始GKD假设有哪些变化。 |

本包不引用这些入口中的速度或性能数字为已核结论，不将它们写成新课程或Lab，也不将Tinker文档当成GKD原论文闭源源码。仅保存的Thinking Machines HTML身份在source acquisition manifest中；其余入口只在本记录保留URL与真实状态，没有暗示已固定全站内容。
