# 第26批：后训练作业与英文数据/评测章

累计1543唯一记录路径：897 full_text_read、375 duplicate、270 non_tutorial、1 partial。新增5路径：两份CS336作业PDF（38页推理RL、19页SFT/DPO安全补充）、DIY英文数据工程与评测章（约9.9万字符）、遗漏的英文README入口（按维护内容计）。台账 language-batch26a 至26e.jsonl。所有固定提交不变。

两份PDF均阅读全文、代码、推导与参考文献，并查看全部57页渲染；英文两章全部文字与嵌入代码已读，但图片仅路径/图注及外链入口未视读。没有执行训练、CUDA、模型API或作业测试。

需要用于正文审校的新发现：
- DPO补充p18把隐式奖励比较写成policy概率比较，遗漏reference；应比较chosen/rejected各自的log-policy减log-reference。p12/p13还存在baseline与SFT提示模板混杂。
- GRPO主作业p21式29采样期望写pi_theta，算法却是pi_theta_old；状态baseline无偏证明不能直接套含本样本的组均值，更不能套std归一化。clip不是KL或概率比硬约束。
- 主作业p30整数tensor开启requires_grad会报错，constant_normalizer参数名与前面normalize_constant不一致；p19上升方向的正号pg_loss与普通优化器下降需要解释。
- 数据工程英文正文的DSIR玩具代码仅算目标概率，没有p/q比率或重采样；FastText padding与合法hash桶0冲突且无masked mean，使同一句预测受batch最长句影响；Python hash跨进程不稳定。CCNet玩具把英文distilgpt2用于中文比较，PPL过滤结论不成立。
- 评测章把一些MMLU介绍链接到MMLU-Pro，榜单和价格缺固定日期；跨tokenizer困惑度不能直接排序，SWE数据集版本及subset必须明示。

当前正文/PDF队列为15路径：DIY英文10章、4份PDF，base PDF（仅原先1—4页partial）。英文README原被机械队列排除，本次单独检查unread后补齐。额外媒体和外链仍有缺口，不能据已读路径数量称所有资料通读完成。ledger总数与清单匹配数量不同，因为先前已有清单外配套资料记录，汇报沿用ledger唯一repository/path口径。
