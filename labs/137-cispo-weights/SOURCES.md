# 来源与执行范围

- 原报告：[MiniMax‑M1 v1](https://arxiv.org/abs/2506.13585v1)，2025-06-16；本书22页文字、指定8页PNG/4图2表7式核读在research/reading/minimax-m1-primary-v1.md。论文arXiv非独占分发许可与版权声明不由代码许可替代；包内无原PDF或图。
- 发布仓库：[2abb4f45](https://github.com/MiniMax-AI/MiniMax-M1/tree/2abb4f45a9df4154b4bde024d51874bd127edcee)，HF40k2d1d1c2/80k8d1494b。本文不携带其源码、词表或模型权重；其Apache2.0声明和本文原创教学许可分别保留。
- [vLLM PR19592](https://github.com/vllm-project/vllm/pull/19592)及固定合并a24cb916提供精度边界的历史例子，未运行后端。本包toy_model是普通注意力原创模型，不能验证该GPU内核。
- [PyTorch固定版本安装说明](https://pytorch.org/get-started/previous-versions/)中2.9.1的Windows/Linux CPU命令于2026-10-23核对；requirements只需要torch，没有视觉/音频库。本批复用已安装2.9.1+cpu，没有实际执行pip安装；完整Python/PyTorch版本见运行溯源。

run.py改自本项目research/minimax-m1-primary-v1/check-cispo.py，原SHA3a8766f539728ccf74a7d9ae79373a71a3e32ae924b300f293e92cc1e8e6e43f：添加显式输出参数和不覆盖检查，数学与结果JSON不变。resource-budget.py来自同批设计预算，改为便携输出；task_data、build-data、check-data、toy_model和check-model均为本批原创。

项目教学材料按仓库LICENSE.md的CC BY-NC-SA4.0发布；便携包中全部程序为本项目原创/自有改编，不夹带上游实现。MANIFEST.json给出成员SHA和明确排除项，不是独立安全审计或整书许可审查。

标准库算术与生成的教师数据、CPU随机小模型前向/梯度/诊断更新分别标记。没有执行完整SFT/RL run、在线模型回答、DDP或GPU。旧v1模型检查与生成的随机检查点保留在完整项目证据中，未放进便携包；运行者可由check-model.py生成自己的检查点。
