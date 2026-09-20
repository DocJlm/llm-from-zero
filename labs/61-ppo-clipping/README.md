# Lab61：PPO 究竟截断了哪一部分

用两个共享参数控制三个问题的 A/B 概率，枚举完整六个事件。固定旧 logprob 和优势，在三个事先规定的当前参数位置核对 PPO-Clip。三位置是函数检查点，不是训练过程。

这里检查正负优势、裁剪平台、共享参数仍能改变平台位置的概率，以及“越界比例”和“平台比例”的区别。输入按 [2,4] 摆放，含两个 PAD；两行只是存储块，不是两条轨迹，有效分母为 6。

## 运行

在仓库根目录执行；Python 3.12、PyTorch 2.8.0，CPU、float64、单线程。

```bash
python labs/61-ppo-clipping/run_lab.py --output-dir labs/61-ppo-clipping/outputs/my-run
python labs/61-ppo-clipping/verify_saved.py labs/61-ppo-clipping/outputs/my-run
```

输出目录必须尚不存在，程序拒绝覆盖。run_lab.py 执行一次固定检查；verify_saved.py 用标准库重建公式和核对保存来源，不执行自动求导或训练。

只核对已有参考报告：

```bash
python labs/61-ppo-clipping/verify_saved.py labs/61-ppo-clipping/outputs/cpu-formal-v1
```

参考运行通过 32 项具名检查：5 次自动求导、6 个固定差分坐标，0 次 SGD、critic 拟合、rollout 抽样。中心差分与解析梯度最大绝对误差约 9.67e-11。每次独立保存验证会重算同一组 6 个差分坐标，不产生新训练结果。

## 文件与检查边界

- fixture.json：预先批准的全部输入、预算和参数位置。
- mechanisms.py：PyTorch 张量计算；旧 logprob 和优势停止梯度。
- oracle.py：独立标准库 Bernoulli 与分段公式。
- checks.py：数值断言；protocol.py：完整来源、配置、预算和保存合同。
- run_lab.py：唯一数值运行入口；verify_saved.py：唯一保存核验入口。
- outputs/cpu-formal-v1：首次正式运行的报告与存储检查。

32 项中含 9 项存储合同检查。数值部分包括正负分段、非折点梯度、固定旧采样分布、PAD 分母、参考分布与旧分布的不同角色。折点只核左右斜率，不把自动求导选择的一条子梯度当唯一数学导数。

cpu-formal-v1 的数值报告保持原字节。其生成时保存验证工具有一个相对路径问题，后经同名入口修复；旧工具原字节在 archived-source/cpu-formal-v1/verify_saved.py，仅用于来源核对，不是第二个运行入口。现行工具严格核对已知旧身份及归档，只在内存中映射这一个工具身份，其余六个数值来源和原报告绑定不变；输出分别列出生成来源与当前核验工具身份。首次路径失败和修复复核记录保存在 research/reading/ppo-course-*。

这不是完整 PPO 训练器，没有价值网络、优化器、环境或语言模型权重。完整六事件枚举能精确核公式，但不包含真实 rollout 的采样误差，也不能据此推断大模型训练稳定性或任务成绩。
