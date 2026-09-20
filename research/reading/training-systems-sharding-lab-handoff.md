# Lab73 静态实现交接

2026-09-21。作者也是原1211研究/设计作者，非独立复核者。7份Lab文件与作者检查已完成，现停写；根任务负责独立设计/代码复核、私有备份及首次执行。没有Git、正文、冻结研究修改，没有创建实际结果。

## 文件与职责

- `labs/73-sharded-training-state/config.json`：完整冻结fixture，已静态核与design.json相同。
- `mechanisms.py`：两owner状态、真实tied对象、分片/AG/mean-RS、载荷事件、一次owner更新及checkpoint对象转换。
- `reference.py`：独立canonical全量梯度/Adam参照，未复用候选寻址/更新helper。
- `checks.py`：固定独立坐标oracle及8组检查，52个核心数值对照从实际owner状态取值。
- `protocol.py`：固定路径/3合同SHA、JSON及字节身份、0机制只读verify。
- `run_lab.py`：一次固定运行的阶段、预算、异常中间值保存与最终完成标记；普通模式guard不依赖assert。
- `README.md`：读者步骤、固定梯度与13唯一参数解释、预期而非结果、排错及真实FSDP条件边界。

源码7文件的最终字节/SHA和精确静态检查范围在 `training-systems-sharding-lab-author-check.md`。核心入口run_lab SHA256 `e83626e131a55357a1a2dcd5cc67e042eb6ce282be502f25fbf106b7ba972253`；mechanisms `de767618eddb933cffacbbc5bb7a911fe9b68d0d52b34d521014aa835736b73e`；config `517995412e2520fe9b370a2216ad9b885bbe7b299ff739c8cc3e61c9c5d63505`。

## 已实际做与尚未做

实际仅文件读取/写作、5源码AST解析/静态节点检查、JSON结构与冻结fixture相等性、文件SHA；这些检查使用单独的标准库读取脚本，没有import任何Lab模块，没有Lab CLI/smoke，没有数值/机制/更新/sqrt/神经网络/通信/实验worker/计时/故障注入。当前无results和`__pycache__`。来源/配置一致与AST通过不等于程序运行正确。

计划正常完成量严格为：13唯一参数/38给定贡献；3逻辑AG、2mean-RS；候选13与参照13坐标更新/26sqrt；52核心数值对；checkpoint写1次读1次；8检查组。0真实F/B和通信。输入step2是给定状态而非两次已有训练；载荷192/144基线与352/304峰值是明确模型的手算预期，不能填入实测列。恢复后不再更新。

## 可供根任务首次执行的命令

以下命令**本作者未运行**，只有根任务完成复核/备份后才进入首次执行范围：

```bash
python labs/73-sharded-training-state/run_lab.py run --output labs/73-sharded-training-state/results/reference-v1
```

若该目录已存在，程序拒覆盖；使用新的明确目录并保留原结果，不删除旧目录来伪装首次运行。一次正常完成包含checkpoint、report、最终progress及最后写的manifest。失败留failure/progress、实际attempt/completed、完成与未完成行，不自动重试。

后续如需只读核验，可执行：

```bash
python labs/73-sharded-training-state/run_lab.py verify --result labs/73-sharded-training-state/results/reference-v1
```

该路径不导入机制/参照、不调用更新或sqrt。异地cwd用脚本/结果绝对路径即可，源身份始终脚本相对解析。只读verify不能代替原数值对照的独立正确性复核。报告I/O与状态checkpoint往返计数分开，不以换cwd再跑机制证明路径兼容。

## 独立复核建议范围

优先静态看：候选与参照独立性、有效坐标和padding/来源地址、E别名的真实`is`、默认root保持/child释放后的三个AG、RS双buffer阶段、实际owner p/m/v比较、保存时完整共享sink，以及verify只读取固定文件/绑定源码而不执行结果里的代码。另核最终manifest出现前写入失败不会被当成功。无需增加随机fixture、浮点参数扫描、通用故障矩阵或额外GPU实验。

本实现故意没有真实PyTorch/FSDP、GPU、多进程、offload或DCP；它们保留在已封研究的条件化设计，不能从本模拟推出真实性能、真实设备峰值、改变world size或下一步训练轨迹恢复。
