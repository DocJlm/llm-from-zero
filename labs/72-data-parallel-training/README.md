# Lab72：两个进程，怎样得到同一次全批更新

一个进程看见 5 个有效目标，另一个只看见 1 个。把两个进程的平均损失再平均，会让那个只看见 1 个目标的进程占一半权重。这个实验把分母写清楚，再用真正的 CPU DDP 检查完整梯度和一次更新。

固定 Linux CPU 对照已完成，原始结果在 `results/reference-linux-v1`。两例的两个 rank 都通过了全部 54 个梯度、全部 54 个更新值的比较；初值同步、正常退出和临时目录清理也通过。只读核验另在不同工作目录完成，没有新增模型或通信调用。

第一次 Windows 执行保存在 `results/reference-v1`：两份全批参照已完成，两个 worker 在 Gloo 设备初始化时失败，没有 DDP 候选数值。原包保留；不能把已有参照当作两进程通过，也不能在统计总工作量时删掉它。

## 先看模型和数据

词表是 `PAD、甲、乙、丙、丁、EOS`，共 6 项。模型先把当前词变成 4 个数，再用线性层输出 6 个下一词分数，是一个 bigram 条件模型。

三个参数依次为：

| 参数 | 形状 | 标量数 |
|---|---|---:|
| `embedding.weight` | 6×4 | 24 |
| `head.weight` | 6×4 | 24 |
| `head.bias` | 6 | 6 |
| 合计 | | 54 |

`model.py` 使用显式 Parameter 和 functional embedding/linear。初值按全局标量编号 j 写成 `(j % 7 - 3) / 16`，不先作随机初始化再覆盖。模型没有 dropout、buffer、BatchNorm 或特殊 `padding_idx`。

输入 x、目标 y 已分别写好，y 不再 shift。模型输出 `[B,3,6]`，交叉熵先把分数展为 `[-1,6]`、目标展为 `[-1]`，再把逐位置 CE 恢复为 `[B,3]`。PAD 仍是六个输出类别之一；mask=0 取消的是该位置的损失。

| rank / 微批 | x | y | 例 A 的 mask | 例 B 的 mask |
|---|---|---|---|---|
| 0 / 0 | `[1,2,3]` | `[2,3,5]` | `[1,1,1]` | `[1,1,1]` |
| 0 / 1 | `[2,4,0]` | `[4,5,0]` | `[1,1,0]` | `[1,1,0]` |
| 1 / 0 | `[0,0,0]` | `[0,0,0]` | `[0,0,0]` | `[0,0,0]` |
| 1 / 1 | `[3,0,0]` | `[5,0,0]` | `[1,0,0]` | `[0,0,0]` |

例 A 的两个 rank 分别有 5、1 个有效目标，全局 N=6；例 B 是 5、0，全局 N=5。每例都从原初值开始，使用新 SGD，学习率 0.1、无动量、无权重衰减。它们是两个独立例子，不组成连续两步训练曲线。

要先看两个 rank 的记录，可以从解压后的根目录执行：

```bash
python labs/72-data-parallel-training/run_lab.py --verify labs/72-data-parallel-training/results/reference-linux-v1
```

这条只读命令也能在 Windows 上运行。程序按生成记录中的平台核对 FileStore 地址，再检查保存的梯度和更新值。包内 `archived-source/reference-v1/run_lab.py` 保存了原 Linux 结果对应的生成源码。

## 从构造同步，到窗口结束的更新

rank 0 使用固定初值；rank 1 在 DDP 构造前将每个初值加 1/8。报告先保存这个差异，再由 `init_sync=True` 的 DDP 构造同步参数。同步后两边应该精确等于 rank 0 初值。关闭 buffer 广播不会关闭参数的构造同步；本模型本来也没有 buffer。

每例在前向之前，各 rank 从自己两个 mask 得到窗口目标数，再作一次 int64 SUM all-reduce，得到共同 N。令本微批被 mask 后的损失和为 S，rank 数 P=2，实际反向标量为：

```text
backward_loss = P * S / N
```

默认 DDP 把各 rank 梯度平均，因此最终得到所有有效目标的梯度总和除以 N。不要再除微批数 2，也不要在每个微批重新换分母。

窗口开始只清一次梯度。第一微批的 **forward 与 backward 都在 `no_sync()` 中**；第二微批正常 forward/backward，同步已经累计的完整窗口。保存所有梯度后才做一次 SGD step。

空微批照常算有限 logits 和逐位置 CE，再乘全零 mask。这样得到的零损失仍连接三个参数。例 B 的空 rank 也必须走完两次前后向；最后同步后，它获得的是共同全局梯度，不能要求这时仍然全零。

源码另写了全组 N=0 时共同跳过的分支。固定 A/B 都不会进入它，因此本次没有第三个运行例。

## 怎样得到参照

父进程先把四行合在 `[4,3]` 里。每例只做一次模型前向，按全批 mask 独立计数，反向 `全部损失和 / 全部有效目标数`，再做一次 SGD 更新。

参照与 DDP 共享被比较的模型，但参照不用 DDP、通信、no_sync 或 rank 损失缩放助手。它不从候选报告抄 N。

两 rank 分别与参照比较全部 54 个梯度、全部 54 个更新值，容差固定为：

```text
abs(candidate - reference) <= 1e-12 + 1e-10 * abs(reference)
```

所有数必须有限。不能用只比较 rank 0、一个梯度范数或一个 loss 标量代替完整坐标。初值同步使用精确相等，不用上面的梯度容差放宽。

## 运行与只读核验

运行环境固定为 Python 3.12、PyTorch `2.8.0+cpu`，Gloo 后端。算子内线程和 inter-op 线程均为 1，实际版本、平台和线程设置记录在结果中。源码存在或 `is_gloo_available()` 为真，都不证明本次连接已经成功；Windows 的分布式支持仍需按实际结果确认。

这份固定版本优先在Linux CPU环境运行。可以新建隔离环境后安装官方CPU包：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu
```

若已有环境，先核其Python与Torch版本，不必覆盖别的项目。Windows可使用已有WSL中的Linux环境；固定2.8所用Gloo源码在MSVC分支关闭了UV传输，单有Gloo接口存在并不足够。FileStore只负责进程会合，不能补上没有编进包的传输实现。对应来源与首次失败的完整记录见 `research/reading/training-systems-ddp-linux-execution-addendum.md`。

从仓库根目录运行，输出目录必须不存在：

```bash
python labs/72-data-parallel-training/run_lab.py --output labs/72-data-parallel-training/results/my-run
```

入口先保存来源和配置，先完成两例全批参照，再用标准库 spawn 只启动一组两个 worker。两个 worker 顺序执行 A、B，每例重新构造 DDP/模型/优化器。失败保留已完成工作，不自动重试，也不改为 world_size=1。

只读已保存结果：

```bash
python labs/72-data-parallel-training/run_lab.py --verify labs/72-data-parallel-training/results/my-run
```

这个入口的顶层依赖都是标准库；只读模式不导入 Torch 或 `model.py`，不启动 worker，不执行前后向、通信或恢复训练。它核 JSON/SHA、来源、参数形状、loss 的已存 CE 加权关系、全部梯度/更新对照、次数、退出状态和同步边界的检查点。它不重新求 CE，也不把保存核验称作新的独立训练。

从同一操作系统的其它工作目录使用时，传脚本和结果目录的绝对路径即可。来源固定相对脚本所在仓库读取，不从结果目录加载 Python。结果包含该系统的 FileStore 路径和 URI；这份核验器没有把跨系统路径转换当作验证目标。不要使用 `-O`；入口会在数值工作之前明确拒绝。

## 已保存结果怎么看

先看 `results/reference-linux-v1/run.json`：`validation.actual_completed` 给出实际次数，`validation.comparisons` 分别列出两例、两个 rank、梯度和更新值的全坐标比较。下面把两个 rank 的最大误差合在一起列出；数值来自保存包，没有重跑取更小的差异。

| 案例 | 有效目标数 | 梯度最大绝对差 | 更新值最大绝对差 |
|---|---|---:|---:|
| A | 5、1 | 2.082e-17 | 8.810e-20 |
| B | 5、0 | 6.939e-18 | 8.132e-20 |

再打开 `rank-1-B_empty_rank.json`：两个微批的 `backward_loss` 都为零，第一微批后的梯度也为零；第二微批同步后，`gradients` 与完整全批参照一致。这能具体说明“没有本地有效目标”和“没有参与全局更新”为什么不能画等号。`initial_before_ddp` 与 `initial_after_ddp` 则展示构造同步的变化。

一次成功运行实际为 10F/10B/6step、22 次有效目标呈现、48 个 CE 位置。加上首次失败前已完成的参照，制作阶段两次尝试累计 12F/12B/8step、33 次有效目标呈现、72 个 CE 位置。没有追加恢复训练或性能测试。

## 连接和超时怎样处理

父进程在 ASCII 临时目录中创建本次专用子目录，让两个 worker 使用其中**尚不存在**的 FileStore 文件。Windows 本地文件 URI 形如 `file:///C:/.../store`，与固定 PyTorch 文档格式一致。结果记录完整 URI 和创建前不存在的条件。此实现不使用 TCPStore，不尝试 libuv，也不以换端口循环来掩盖失败。

每个进程组操作的超时为 60 秒。父进程在启动第一个 worker 前开始共同 120 秒截止；两份参照已经完成，其成本另保留。等待第二个 worker 时使用剩余时间，不重新给它 120 秒。

超过截止时只终止本次父进程持有的 worker。终止/回收另有共同 5 秒清理宽限，必要的 kill/回收再有共同 5 秒；这是有限故障清理，不是重新给模型计算预算。没有无限 join 或失败后的附加 barrier，也不按端口扫描、杀其它进程。

仅当自己的 worker 已退出，父进程才清理自己创建的 FileStore 文件和空目录。先核绝对父目录、专用名称与精确文件名，拒绝符号链接；不递归删除。发现意外文件或仍有存活 worker 时保留并报错。时间只管理截止，不产生吞吐或通信带宽成绩。

## 每个调用都计入预算

| 范围 | F | B | SGD step | 有效目标呈现 |
|---|---:|---:|---:|---:|
| A：两 rank | 4 | 4 | 2 | 6 |
| A：全批参照 | 1 | 1 | 1 | 6 |
| B：两 rank | 4 | 4 | 2 | 5 |
| B：全批参照 | 1 | 1 | 1 | 5 |
| 合计 | 10 | 10 | 6 | 22 |

物理 CE 位置共 48：候选 24、参照 24。22 是包含参照重复的有效目标呈现数，不是 22 个不同训练样本。6 次 step 分布在两个参照和四份 DDP 副本上，不是一个模型连续更新六步。

DDP 构造共四个 rank 侧调用，显式分母 SUM 也有四个 rank 侧调用、两次组归约。构造的形状检查/广播及 Reducer 内部操作另有来源，不能由这几个应用计数推出实际网络包数或 bucket 数。

没有额外热身、模型验证循环、差分、随机数据、Sampler、性能测量、故障注入或恢复后的追加训练。临时目录唯一名称只用于文件管理；模型初始化不抽随机数，并记录构造前后 CPU RNG 身份是否保持。

## 保存内容与普通失败

`model.py` 负责模型、CE 形状和独立数字快照；`run_lab.py` 负责有限执行与只读核验；`config.json` 保存全部固定输入和预算。

一个成功包包括：

- 原 config 与 `sources.json`：两个源码、config 和五份研究合同的路径、字节和 SHA。README 是解释文档，不列为生成代码。
- `reference-progress.json`、`rank-0-progress.json`、`rank-1-progress.json`：各自的阶段、attempted/completed、已完成例和当前例数值。
- 每个角色各两份完成例 JSON：初值、CE、mask、反向标量、完整梯度、更新参数和明确为空的 SGD 动量状态；这些完成文件不覆盖。
- `run.json`：连接、启动/退出、清理、全坐标差值摘要和最终状态。
- `artifacts.json`：成功包的文件身份。

前向、反向和 step 边界分开记 attempted/completed。completed 表示函数已经正常返回，不等于其后快照或全组检查必然成功。step 抛错也不能证明它完全没有改过任何权重，所以不会直接重试。

参数、梯度、CE 与 loss 都转成独立 Python 数字再记录，后来的原地 step 不会反写旧数组。普通异常尽量保留已完成阶段；没返回的局部变量、磁盘故障或强制终止不承诺完整保存。如果启动失败，已经消耗的参照 2F/2B/2step 仍计入。

两 rank 各两例、全部参照、完整坐标和身份、正常退出与清理共同满足才标 complete。自带清单与文件一起被改时，互相比 SHA 不是外部抗篡改证明；这些身份记录服务可追溯的实验，不替代数学对照。

完成同步更新后的 JSON 检查点能描述本例状态，但本实验没有执行恢复训练，也没有验证任意 DDP 中间窗口、随机数据流或复杂优化器续训。它只回答固定目标下两进程与全批更新是否一致；GPU速度、通信重叠和训练质量需另有实验。
