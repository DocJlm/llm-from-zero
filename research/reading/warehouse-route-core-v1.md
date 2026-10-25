# Lab157神经实现采用与真实运行记录

2026-10-26；父b3c03373。新增原创神经数据编码、encoder-decoder、独立critic、SFT/PPO、CPU状态恢复与项目外推理。沿用Seed/VAPO/DAPO已读记录；0新论文全文、0Datawhale信用、0上游模型权重或依赖安装。

## 本轮实际核读

Context7固定`/pytorch/pytorch/v2.9.1`，返回serialization.rst和modules.rst相关选段：state_dict保存、torch.load weights_only范围及默认行为。它没有返回所需Transformer mask定义，第二次查询的functorch示例不采用。没有把查询结果称为整篇文档通读。

核当前安装的PyTorch2.9.1+cpu源码，并在.references/warehouse-route-core-v1保留原字节：transformer.py第185–250行、319–338行；random.py第1–31行。前者确认Transformer布尔mask的True表示禁止注意，与SDPA的布尔口径相反；batch_first、key_padding形状与嵌套张量开关；Encoder复制层初始参数相同，原创模型对每个矩阵重新随机初始化。后者明确默认RNG get/set仅CPU，不把本CPU状态恢复泛化为GPU恢复。

内部复用参考为Lab156 reservation_model.py开头模型/因果mask与末尾token分母、reservation_train.py开头sampler/学习率/验证；只用于本项目一致性，不给新的外部阅读信用。新Lab不导入Lab156，旧文件均未改。

## 预注册与诊断

preregistration.json在训练前保存参数、词表、所有完整/诊断输入长度、21完整CPU配置及算法差异。原完整数据2816/诊断40子集保持。最大输入122，actor261003/critic260353。12机制测试检查未来泄漏、padding、5/8动作的全局token梯度、采样RNG/概率重算、MC/GAE、裁剪符号、critic warmup不改actor、配置/状态与总预算。另4项故障注入只模拟原子重命名边界，不作为实际Windows故障重现次数。

最终core-v3三模式各连续12与新进程5+7全状态相等，SFT353、两PPO633个张量叶。PPO第5步保存behavior_version4、epochs_done1；第6步复用原样本。3个完成检查点项目外复开0新前向/更新，12类坏checkpoint拒绝。

验证三组0/8；测试8+两OOD各4均0/16。PPO每组含warmup真实采样32条、181动作；漏检奖励有2个错误正例，完整奖励0正例，独立评分复核全部轨迹。只说明该漏检会误发奖励，不能说短训练已学会reward hacking或有规划收益。

项目外12成员包：3个模型，6个Python模块，README/许可/manifest；原ID与改ID共6个外部推理进程，每个16题，另有项目内3×16题，共144模型输入行。输入不含真值；推理模块没有环境/训练器/生成器/评分器导入。评分器单独执行/使用，固定分母保持。

## 故障记录不是空白

diagnostics-v1失败于WinError32原子替换；已有步9和完整临时步10。diagnostics-v2失败于WinError5；漏检split已有步11和完整临时步12。两组均为终态exit1后才检查，并未因等待超时重启。原文件属性Archive，没有ReadOnly；未知哪个读者占用，不猜成杀毒原因、不修改权限。加入有限重试，core-v3成功。旧源码快照和失败状态/进程日志保留，实际额外计算进入execution-summary，不补造丢失日志。

后续仍需事件/实际队列、完整运行与报告层、正式页面和站点验收，再继续其它Seed家族分支与全书范围。
