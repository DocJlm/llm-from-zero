# 1104 / Lab60 设计交接

2026-09-20，待 root 审定。完成教学结构、明确输入、计算图、有限检查和保存合同；没有新实验执行或结果。

请先审：

1. `research/reading/kl-course-outline.md`：1104从同一学习助手的一批旧回答讲起，基本层解释三套分布/熵/KL/估计，深入层解释分布导数/前缀/聚合；六题逐题解答安排。TRPO证明、CG、回溯和PPO clip留1105。
2. `research/reading/kl-course-lab60-design.md`：39项具名检查，6坐标差分，0 SGD/critic/随机，保留新失败目录。完整生成与验证路径、角色/dtype/归约/software/source元数据已固定。
3. `research/reading/kl-course-lab60-fixture.json`：固定三事件old/current/reference、奖励β缩放、已核两步树、合法变长三事件与右PAD；未运行任何候选性能。
4. `research/reading/kl-course-reading-scope.md`：完整/部分阅读和实际工具范围。

当前 `labs/60-policy-divergence/README.md` 仅说明未实现状态；没有实验Python、输出或依赖安装。设计freeze只冻结研究设计产物，README供未来实施时更新，未把这个可更新的状态文件设成永久来源。

本次预计新增的教学价值是：同一KL前向值在两种计算图下不同；直接k1/k3如何补score项；完整序列KL为什么需要future项；同批总token均值与逐回合长度平均如何分开。研究已有正态矩、方差大反例、TRPO求解不再跑；必要结论引用已读研究并清楚归属。

冻结核验：

```powershell
.venv/Scripts/python.exe -B -X utf8 research/kl-course-design-freeze.py --verify
```

此命令只检查设计产物身份，不执行实验。可加 `--verify-dependencies` 核当下正式正文/原材料是否仍与本次阅读时一致；正文可能继续由root编辑，依赖变化应触发重新检查对应衔接，而不改写本次阅读历史。

等待root批准具体设计，再新增Lab60实现与1104正文中的新数值结果。正文稿路径为 `research/reading/kl-course-1104.md`。批准记录另存，主fixture原字节不修改。
