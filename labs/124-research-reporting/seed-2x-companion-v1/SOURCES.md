# 来源与修改说明

本目录程序、输入和讲解由《零基础入门大模型》项目原创。六组反例接续`research/seed-21-primary-v1/arithmetic-v1.json`的教学判断，新增缺失/超时槽与独立可运行包；不复制Seed业务案例或基准数据，不把算例当上游实测。许可见随附LICENSE.md，保持项目CC-BY-NC-SA4.0。

相关定义参考：

- [Workspace-Bench v1，§4.5](https://arxiv.org/html/2605.03596v1#S4.SS5)：评分项比例与任务阈值。
- [ProgramBench v1，§3及表2](https://arxiv.org/html/2605.03546v1#S3)：全测试/至少95%测试通过的任务百分比。
- [Claw-Eval v1，§3.3–4.2](https://arxiv.org/html/2604.06132v1#S3.SS3)：平均分、至少一次与每次均通过，以及复合分数。

这些仅为指标选读。代码没有导入或执行上述仓库；阈值与安全门按本文显式合同实现，不声称重建原基准grader。固定来源的逐项阅读、矛盾和未验证范围在研究台账中另存。
