# 1104 / Lab60 批准与执行范围

2026-09-20，root 在阅读完整设计后批准：39项、6个不同差分坐标、0SGD/critic/抽样。设计原文件保留待审历史状态，不回写批准；本文件记录其后的授权。

设计 freeze SHA：`b909ba0533759e7180043459152ff15118888a4f304aef5594246f2b3127c423`；主 fixture SHA：`f1685eef78aed4cffd38a7e8525056d1e1a80f250c4fdfc388a9fd5c52e28ae7`。6个设计产物/14个读取依赖已实际核验。

批准附加说明：

- 记录每次实际autograd调用数。两次等义运行分别从普通/不同cwd启动，目的只为保存/路径检查，不依表现重复。
- 变长三条各一次是人工固定批，其平均log比值可能为负，不标签成完整精确KL；真实完整序列KL另按合法概率加权。
- 第24项future log-ratio等式要求reference固定，不受current参数影响；完整期望里的直接log-current score项为零，正文与代码须说明。
- PAD哨兵有限、仅放PAD；角色和归约元数据固定；manifest不自哈希。fixture逐字节复制，不改状态字段。
- 不扩大到研究已有CG、正态矩或回溯；失败保存原版本和输出。

授权实现目录仍为 `labs/60-policy-divergence/`，研究/候选正文仍仅 `research/kl-course-*`、`research/reading/kl-course-*`。不改docs、旧实验、上游或Git，不给子代理新任务。
