# 神经阶段配置与运行边界

2026-10-26，继承AMENDMENTS_01，不修改旧数据或旧验收。

- **实现入口**：新增neural_train_cli.py、neural_infer.py，独立score_cli.py保持。原设计伪CLI不改写成已经执行的命令；NEURAL_GUIDE列实际接口。
- **神经回合**：模型生成一份路线建议，在STOP或预算结束后评分。两种训练奖励用同一停止规则；不因完整奖励知道错误边就提前删除它的后缀。原有限环境可立即拒绝非法行走，两接口的严格成功一致，生成成本不能混报。
- **架构与输入**：82个预声明输入符号，动作11种、decoder另有BOS/PAD。64宽、2+2层、4头、FF256、dropout0；actor261003/critic260353。输入最长122<256，实际最大预算18<64，先锁配置再跑。
- **训练配置**：诊断SFT actorLR3e-4；PPO1e-4、critic2e-4，线性warmup2后按总12步余弦衰减；AdamW weight_decay.01、gradclip1、batch4/micro1。PPO每个新rollout用2次更新，critic另warmup2。value权重.5、entropy.01、正例NLL0、无KL、优势不白化。完整CPU计划SFT1000/PPO500、global32/micro2、warmup50/每50步验证、value warmup50、三seed17/29/43；21配置仅计划未运行。
- **value来源**：复制共同SFT骨干并用独立零值头，再从固定actor采样MC预热。与VAPO的奖励模型初始化不同，不能借用作者的消融结论当本实验预期收益。全零奖励也保留真实结果。
- **恢复**：5步停点包含PPO第三个rollout的第一遍，恢复第6步不重新采样。CPU-only，保存默认CPU RNG及实际使用的Python/独立Torch生成器；未用NumPy随机采样，不声称保存CUDA状态。
- **故障**：core-v1 PPO在步10临时文件替换时WinError32，已提交步9；core-v2漏检组恢复到步12临时文件时WinError5，已提交步11。完整临时状态均可读，全部真实计算据此记账。有限重试修复后core-v3三组均成功，前两轮的重复计算不算新增训练预算或三seed。
- **未完成**：动态组过滤、事件调度、实际版本续生成、完整CPU三seed/GPU/DDP及正式站点。当前实验核心可执行但整书与Lab157正式验收均未完成。
