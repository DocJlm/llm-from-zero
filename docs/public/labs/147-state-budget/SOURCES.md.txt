# 来源与原创改动

- [TurboS固定报告](https://github.com/Tencent-Hunyuan/Hunyuan-TurboS/blob/870eadc2fd55b8426fbe7cef79bebc0e998552e8/Hunyuan-Turbos_Report.pdf)：混合状态/注意力、输出预算和精度背景；具体层序/奖励等未公开处不补造。
- [Mamba2论文v1](https://arxiv.org/abs/2405.21060v1)：结构化状态空间对偶、分块计算、头与状态维度；沿用本书此前全文阅读。
- [Mamba2历史v2.2.2](https://github.com/state-spaces/mamba/tree/8ffd905c91d207f5c0cc84fc2a2fb748655094f0)与[当前固定源码](https://github.com/state-spaces/mamba/tree/e9594ce1c732d97440f0332fdc43170a2294dbfa)：同源投影、x/B/C短卷积、delta写入、门后RMS、缓存构造。上游Apache-2.0，作者Albert Gu/Tri Dao等；本包不复制或导入上游源码。

本实验代码、数据和解释器为本书原创。common辅助、FFN/TopK结构、RoPE和缓存校验思路改编自本书原创Lab145/146，继续保留项目许可；没有复制上游完整模型、数据或权重。state_core重新实现直接乘积与顺序块间状态传递，支持精确零、padding与尾块；state_block采用expand1、不分组RMS、独立FP32 SSM策略。A_log在[0,ln16]均匀初始化，即A幅值对数均匀，明确不同于上游A幅值均匀；delta按对数均匀目标作softplus逆初始化。

完整模型的S/A/S/S、字节协议、账本DSL、固定规则教师、独立解释器、可复算证书和缓存拥有者均为原创教学选择，不冒充TurboS/T1内部实现。主控制去掉Lab146的q/k额外归一化，使用明确头维与固定RoPE；这一选择计入参数公式。闭源模型的性能及成本不能由这些小算例推出。

source-contracts.json记录本批采用源身份和实际实现差异；详细阅读与有界源执行在research/reading/hunyuan-turbos-code-v1.md。本版已接入训练、生成、检查点、独立评分和读取隔离。恢复实现沿本书Lab145/146改造：三元组问题批量、独立状态缓存、合法模式的动态预算、严格Adam状态与验证历史校验。完整三seed学习、RL、多GPU是完整扩展设计，尚非实测。

数据/协议v2补齐初始余额范围及合法合计±100，保留五份样本JSONL原字节；v1原源和包保留，避免把早期检查通过当作边界完整证明。

运行采用runtime-source-v2。校验修正前的13模块快照及真实运行保留在research/state-budget-recovery-v1/before/runtime-v1；新旧模型和训练日志一致，变化是拒绝不完整/非法恢复状态。计时为实际组件读数，未伪造成生产TTFT、GPU性能或云费用。
