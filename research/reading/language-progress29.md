# 第29批：GPU编程与分布式英文对照

新增两篇完整文字及内嵌代码：71698+121738=193436字符，language-batch29a/b.jsonl。所有正文均按连续范围实际阅读；约79张编号图仅路径图注与文中解读，未视读。无上游代码执行、外链论文阅读或性能实测。

累计1551唯一ledger路径：905 full_text_read、375 duplicate、270 non_tutorial、1 partial。剩DIY2英文（推理、LeCun）+4PDF，另base PDF，共7项文字/PDF。其他图片/外链仍独立缺口。

新发现：
- CUDA GELU使用未定义x，Triton GELU以exp商构造tanh会inf/inf；Triton GEMM缺A/B/C边界mask。
- 性能文字将benchmark返回的毫秒说成秒，多处把已在GPU的数据操作说成CPU/GPU搬运；CUDA_LAUNCH_BLOCKING调试状态沿用污染对比。
- ReduceScatter bandwidth以output bytes计算后又除worldsize，低估N倍；四卡70对277的差异可能就是公式问题，不能归因硬件优化。
- 手写DP漏zero_grad，TP/PP仅forward且通信不提供完整autograd；尚不能视作完整训练实验。
- PP bubble公式、1F1B收益、ZeroBubble/DualPipe归属、SP/CP解释及34sbh/t理论下界等需纠正；固定8TP最优与设备带宽叙述条件不足。

继续推理与LeCun英文，随后assignment1、systems双语、alignment README等PDF，再base长PDF及媒体补读。固定提交未变，未修改网站或发布。
