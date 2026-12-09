# 1707 · Lab 121 双进程复核计划（2026-12-09，执行前）

要检验的是两次各走两步、中途换进程，能否接上连续四步的训练。先把「接口可见」「通信可用」「梯度正确」「断点等价」分开取证。

## 冻结哪一份

- 保留[第一次尝试](../../labs/121-small-lm-project/results/ddp-cpu-v1/commands.json)。两个进程在建组时报错 `makeDeviceForHostname(): unsupported gloo device`，当次完成 0 步。按[原清单](../../labs/121-small-lm-project/results/ddp-cpu-v1/before-execution-sources.json)查 15 项，其中 13 项与当前文件相同。另两项的旧字节在[工程模式加入前的留档](../small-lm-project-public-intake-v1/distributed-before-engineering-mode/)，分别是训练入口与分布式约定。不能从今天安装的包倒推当时运行环境。
- 本次从[读者包 V3](../../docs/public/labs/121-small-lm-project/small-lm-project-v3.zip)另解一份，SHA-256 为 `168be0607723379ccff09e309a1bce5ecc380f27daaea26958e476ec102b7f6f`。不改包内训练与审计代码。记录新启动器、实际用到的代码和输入摘要。只读作者自写材料，prepared 清单 SHA-256 为 `f3b7fe1047af8dae67f0858385d2f6d6922b88e63ed5e7f26f4bacfa1d88765f`。公开材料两臂训练流相同，继续停止效果研究。
- 分别探测当前 Windows CPU 环境与项目内单独安装的 2.7.1+cpu。使用新临时文件、单成员 Gloo 组和一次求和。若某环境失败，保存失败点，不在该环境用单进程训练冒充 DDP。若有可用环境，用通过探测的构建做下列检查。构建间差别只能作为兼容性观察。

## 什么算通过

沿用[分布式约定](../../labs/121-small-lm-project/distributed-contract-v1.json)。只运行 cpu_ddp_check、engineering、retain、种子 17。每个阶段新建两个 CPU 进程与一个全新的 file rendezvous，任何阶段失败即停止，保留退出状态。两进程各读 2 个窗口，每窗 8 个预测目标，累积 2 次，每步 64 个目标。分别连续 4 步、从头 2 步、读回带外校验过的第 2 步再走 2 步。三段实际预算共 8 步、512 次目标呈现，单条完整轨迹 4 步、256 次。重复呈现不增加独立样本数。

1. 第一步裁剪前，用同批窗口拼成单进程参照，逐参数比较，绝对容差 2e-6、相对容差 2e-5。仍用旧代码中的判据。
2. 运行原审计，另核对四个新检查点的摘要、步数、逐进程状态与来源，比较两条路径第 2、4 步的模型、优化器、训练与验证历史、各进程随机数状态。下一组窗口也要对得上。文件摘要用于确认读回哪份文件，数值等价用状态逐项判断。
3. 不读旧权重，不做 GPU、吞吐、成本、弹性恢复或研究质量结论。保存的日志只作这组配置的证据。若失败，后续另起目录，不覆盖。
