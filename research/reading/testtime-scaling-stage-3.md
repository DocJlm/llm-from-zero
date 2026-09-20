# 2408.03314v1 阅读阶段三：物理页 17—24

逐页完整 TXT+PNG 阅读完成，包含参考文献全部条目；读到参考文献不表示阅读全文被引资料。实际图 10—13 全部面板和图注已看。25—37 页待读。

| 页 | 实际观察 |
|---|---|
| 17 | 参考文献[2]—[12]；PaLM2 技术报告是基座入口，PRM/搜索源包括 Cobbe、AlphaMath、AlphaZero-like tree-search。没有本论文代码链接。 |
| 18 | [13]—[28]；MATH、Chinchilla、不能自然自纠正、Let's Verify Step by Step、Recursive Introspection 等关联定位，不把引用链当作本次已读证据。 |
| 19 | [29]—[42]；Beyond Chinchilla-Optimal 为推理成本近似来源，ReST/self-training 是可能后续结合方向。Llama2 被引用来说明固定数据量扩参数做法，不是本实验模型。 |
| 20 | [43]—[51]；Math-Shepherd 对应 MC 过程标签，Tree of Thoughts 对应搜索，Quiet-STaR 作为另一类推理计算路线。本页是文献清单末页。 |
| 21 | 附录 A 相关工作全读：工具/潜在 thought token 非本次实验范围。附录 B 引到 majority 比例消融。附录 C 再明确预测难度是 2048 样本 PRM 最终分均值，不是直接让模型读题给难度。 |
| 22 | 图 10 majority 比例扫参：easy 基本对比例不敏感，不能把 verifier 情况的偏顺序规律无条件套上来。C 明言成本 extremely costly/生产有问题但未计。D：PRM 软 MC 值 BCE、AdamW lr3e−5/b128/dropout.05/betas(.9,.95)，训练题随机留10%选最低val loss；每题16条解、每步16个rollout，过滤不可解析终答。 |
| 23 | 图 11 revision 与图 12 search 的预测难度分组全部看。PRM 明确用于 revision 的难度估计（不因此推断它也负责 revision 链内选解）。不声称 oracle 与预测 bin 成员相同。 |
| 24 | 依换行切步骤。图 13 last/min/prod/ORM/majority 消融：last 总体最佳，原因与软 return 标签有关是合理解释而非因果证明；拿每步成功概率连乘不等于解正确率，因为其语义是重叠后续成功率，并非独立事件。PRM 最后步比 ORM 强，作者提出表征学习解释但留待未来验证。 |

目前已核的复现条件缺口：论文没有给此处 PRM 总 step/epoch、精确训练题ID、完整数据/模型权重/代码；保留未知，不能据 batch 和 lr 推造训练量。尚需读后续 I/J/K 等附录。
