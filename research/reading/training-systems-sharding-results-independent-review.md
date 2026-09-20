# Lab73 首次结果独立只读审查

2026-09-21。对象为 `labs/73-sharded-training-state/results/reference-v1/` 的四份冻结结果，生成源已由根任务私有备份到 `a0cccb55194d761353db218fa3745119ccde4f8b`。这是一份**保存结果审读，不是第二次实验**。

结论：四份结果与当前固定生成源、冻结输入一致；保存的初值、贡献、owner 地址、52 个比较、载荷快照、一次恢复记录及成本没有发现矛盾。没有需要重跑或修改原包的问题。

本次只执行标准库文件读取、JSON 解析、SHA 和已有数字间的算术关系检查。**未调用 Lab CLI/verify、未导入 Lab 或 Torch、未新建 owner/状态、未运行 AG/RS、Adam 更新、sqrt、模型或通信。** 根任务告知首次 run 与异地 cwd 只读 verify 均退出 0；这两个退出事实归属根任务，本次没有再调用它们。此前七文件全文静态阅读范围见 `training-systems-sharding-lab-independent-review.md`，本轮不冒称再次通读上游 FSDP/ZeRO 原始资料。

## 1. 四份产物及生成身份

| 保存文件 | 字节 | SHA256 |
|---|---:|---|
| `checkpoint.json` | 5519 | `15c067d370c9a57c192878d42a3dd75efe070c8b9cd8c991f326f02c886e406b` |
| `manifest.json` | 2005 | `0670ac163e0310267ef1e76211f72b1be650795b1d691187b1a74df0b9b0f3b5` |
| `report.json` | 155361 | `b09a7f2c0de46fb3c91b1774a3d259d5fb33640506921b8421d21f0d60b9818b` |
| `progress.json` | 155361 | `b09a7f2c0de46fb3c91b1774a3d259d5fb33640506921b8421d21f0d60b9818b` |

实际核验四文件字节，report/progress 逐字节相同；manifest 的三份产物身份与实际字节相同，没有 failure.json。manifest/report complete 均为 true，最终 stage 为 complete。

按独立写出的固定九路径读取来源并核字节/SHA，未采用结果中的任意路径选择要执行的程序：五份 Python、config，以及 design.md/design.json/notes.md 均与保存来源相同。manifest、report、checkpoint 的来源映射相等；保存 fixture 与当前 config.fixture、冻结 design.json 逐字段相等。

| 生成源/合同（Lab 文件省略共同目录） | 字节 | SHA256 |
|---|---:|---|
| `run_lab.py` | 10744 | `e83626e131a55357a1a2dcd5cc67e042eb6ce282be502f25fbf106b7ba972253` |
| `mechanisms.py` | 10658 | `de767618eddb933cffacbbc5bb7a911fe9b68d0d52b34d521014aa835736b73e` |
| `reference.py` | 2703 | `49480a60f1b7fdbb5b84c4e24297bcd75d57320d3c0a3536f862beaf40d24add` |
| `checks.py` | 10995 | `cebaa3814d14d8272292482e71ce1b2a522b9ac74ef33cdf75733dcbd8ffc107` |
| `protocol.py` | 6119 | `bd154ab1573c66b2b4688e11c221d9a1eb4e257340fd36f1ffbe8c974741d9db` |
| `config.json` | 7925 | `517995412e2520fe9b370a2216ad9b885bbe7b299ff739c8cc3e61c9c5d63505` |
| `research/reading/training-systems-sharding-design.md` | 11628 | `156502acc83e61b87af75f8246ee304f81aacc760e45be9d1514597de2ef5963` |
| `research/reading/training-systems-sharding-design.json` | 4290 | `464f734272f17e2c9ec519762aee550d30c52f3e1909cd2ecdf855c228540ef8` |
| `research/reading/training-systems-sharding-notes.md` | 15470 | `5b4e00dde8bb69fa62372808217f4244ccf5e166116562adea0dd1ea29fd4b64` |

运行采用的是根任务已修订、排除 README 强制生成身份的 protocol，不是作者初交的 `60ae6822…` 版本。README 后续更新实际结果不改变本包的上述来源关系。报告保存的解释器为 Python 3.12.10；这仅是维护身份记录，不作为课程中的用户设备条件或性能结论。

## 2. 初值、38 条贡献与 owner 地址

对 initial_shards、candidate 和 checkpoint.restored 的两个 owner，分别按独立列出的 E/W/b 坐标表核对：

- E：`[0,1,2,3]` 与 `[4,5,null,null]`。
- W：`[6,7]` 与 `[8,9]`。
- b：`[10,11]` 与 `[12,null]`。

每份对象都恰覆盖 13 个有效坐标，三个 padding 的 p 为零，不存 padding moments；参数本地 p 槽数为 8/8，m/v 各为 8/5。初值中每个有效 p/m/v 乘其冻结分母后等于原分子，未漏某个 owner 或尾片。起点 step=2，候选/参照/恢复与 checkpoint 均到 step=3。

逐项核 38 条保存路径贡献与冻结分子/分母，及每 rank 的 E_input+E_output、W 和 b 到 13 个逻辑梯度的关系；两 rank 贡献与参照 gradient_rows 的 rank_values 一致，每个保存 mean 满足两倍 mean 等于两项之和。候选保存梯度与该平均相同。canonical 梯度为：

```text
[0.078125, 0.109375, 0.140625, 0.171875, 0.203125, 0.234375,
 0.0, -0.046875, 0.03125, -0.078125, -0.015625, 0.046875, -0.0625]
```

这些是既有结果的关系检查，没有再生成梯度 fixture 或做模型反向。两份梯度等权平均是本实验输入合同，不证明不等 token 的语言模型损失如何归约。

JSON 中两个 E 别名的值与 E 参数相等；**JSON 相等不能恢复 Python 对象的 `is` 身份**。实际别名身份的证据仍是已审源码中的运行时 `is` 检查，以及本次读取到的原运行初态/恢复检查 passed 和 `restored_alias_is=[true,true]`。本次没有伪称自己创建新对象并重做 `is`。

## 3. 52 个比较与已保存更新中间值

遍历全部 52 比较，字段/坐标严格为 g/p/m/v 各 0–12。13 个梯度比较指向已核贡献，39 个 p/m/v 比较指向候选实际 owner 保存对象与独立参照数组，候选和参照值逐项相同。所有 saved absolute_error 为 0，allowed_error 与冻结的 `1e-12 + 1e-12*abs(reference)` 相等；没有只采信 passed 布尔值。

另外读取全部 26 行已完成更新记录（参照 13、候选 13），核旧值来自初始 canonical 状态、候选的 rank/参数/local_slot 指向正确坐标，行中 p/m/v 与最终 owner/参照数组相等。使用记录里已有的 g、旧值、新值、偏差修正值和根值检查下列**代数余量**，不调用更新函数，不求新平方根，不建立一份替代更新状态：

| 保存值间的关系 | 26 行最大绝对余量 |
|---|---:|
| `2*m_new - m_old - g` | 0 |
| `4*v_new - 3*v_old - g*g` | 0 |
| `m_hat*(1-0.5**3) - m_new` | 0 |
| `v_hat*(1-0.75**3) - v_new` | 0 |
| `saved_root*saved_root - v_hat`，同时要求 saved_root 非负 | `1.3877787807814457e-17` |
| `(p_old-p_new)*(saved_root+1/1024) - m_hat/16` | `1.9949319973733282e-17` |

余量均小于本次只读核算采用的 `1e-15`。后两项是将已保存浮点结果代回关系产生的舍入余量，不是作者 52 对比较的误差；两种数不能混用。没有新调用 sqrt，也没有增加原运行 26 次 sqrt 的实验预算。

作为具体可查位置，坐标 0 的保存梯度是 0.078125，旧 p/m/v 为 -0.75/-0.0625/0.03125；保存新 p/m/v 为 -0.7526729138649374/0.0078125/0.02496337890625。这些值同时出现于参照、owner 结果、比较和 checkpoint，关系一致。

递归检查 report 的 1130 个浮点出现位置均 finite。这里包含日志和别名中的重复出现，**不是 1130 个独立参数或新增实验检查**。

## 4. 保存的 AG/RS 内容与事件区间

五个 operation 的顺序为 root AG、child AG、child AG、child mean-RS、root mean-RS；三个 AG 的阶段为前向/前向/反向。独立写出的 packed 坐标和 `(owner, parameter, local_slot)` 地址表，与每份保存 layout 一致：root 12 槽，child 4 槽。

逐槽检查保存 AG 输出来自正确 canonical 初始 p（padding 为零），两个 owner 合计 40 个 AG 输出槽。RS 两份输入的 32 个槽与保存的对应 rank 梯度一致；16 个输出槽满足 `2*output=input_rank0+input_rank1`，并落在其 owner 应收坐标，padding 输出为零。这只是查看已有输入/输出之间的等式，没有重新执行集合操作或构造新的 AG/RS 结果。

34 条事件包含 20 次声明分配和 14 次声明释放，剩下六项为两个 owner 的分片参数/m/v 基线。对每个 storage_id 记录其分配位置与释放位置，再用“分配发生在快照前、释放尚未发生”的区间条件核 12 个快照的活跃集合；**没有调用 PayloadLedger 或按作者机制重新模拟一次执行**。每个快照无重复 ID，槽数×8 与保存的逐 owner 字节值相同。

| 保存阶段 | 事件游标 | rank0 B | rank1 B |
|---|---:|---:|---:|
| sharded_initial | 6 | 192 | 144 |
| root_ag_forward | 8 | 288 | 240 |
| child_ag_forward | 10 | 320 | 272 |
| child_forward_released | 12 | 288 | 240 |
| child_ag_backward | 14 | 320 | 272 |
| child_backward_released | 16 | 288 | 240 |
| child_rs_input_and_output | 20 | 336 | 288 |
| child_gradient_retained | 22 | 304 | 256 |
| root_backward_released | 24 | 208 | 160 |
| root_rs_input_and_output | 28 | 352 | 304 |
| root_gradient_retained | 30 | 256 | 208 |
| step_complete_gradients_released | 34 | 192 | 144 |

这与设计的 root 保留、child 释放/重新聚集，以及 root RS 时 child 梯度仍在的关系一致。峰值 352/304 B 得到已有事件与快照支持，含义仍然只是这个假设载荷账；它不是 Python RSS、CUDA allocated/reserved、FSDP2 显存上界或真实网络成本。

## 5. checkpoint、阶段和预算

实际 checkpoint 字节身份与报告的 written_identity/read_identity 相同。其 JSON 与 saved_state、loaded_state、reexported_state 完全相等；39 个有效 p/m/v 值逐项回指候选 owner，对应 indices、参数 specs、两 owner 顺序、world_size=2、step=3、更新超参和来源均一致。恢复记录的三个 padding 为零、m/v 长度正确、梯度 buffer 为空。

原报告的 roundtrip_equal/complete 为 true。以上支持原运行在更新并释放梯度后的一次固定同布局 JSON 往返；本次读取文件不构成第二次逻辑恢复实验。没有下一次更新轨迹、换 world_size、DCP 或 offload 证据。

八组 checks 均 passed，逐一查看 362 个 details 的通过状态；52 对数值比较另已逐值核对。22 个 stage 都 complete；实际阶段顺序是 checkpoint 第 7 组先执行，再核最终预算第 6 组，没有漏记保存成本。

| 原报告操作 | attempted | completed |
|---|---:|---:|
| 逻辑 all_gather | 3 | 3 |
| 逻辑 mean_reduce_scatter | 2 | 2 |
| 参照坐标更新 | 13 | 13 |
| 候选坐标更新 | 13 | 13 |
| sqrt | 26 | 26 |
| 数值 checkpoint 写入 | 1 | 1 |
| 数值 checkpoint 读回 | 1 | 1 |

原报告 zero_work 的模型前向、模型反向、Torch、真实通信、worker 和计时均为 0，与静态源码范围一致。本次审读新增上述机制调用也均为 0；只读 JSON/SHA/算术检查没有改写原成本。

## 范围与交接

完整解析四份结果，核以上实际采用字段与数值关系；既有源码独立性、调用路径和失败保存的静态依据继承本人已完成的代码审查。本轮没有故障注入，成功结果不能证明任意磁盘故障都能保存；也没有运行真实 FSDP/优化器或测量硬件。

本轮唯一新增文件是本审查记录。四份结果、九份生成源/合同、作者记录和原独立代码审查均未修改。可将本记录连同既有结果按真实“首次运行完成、独立结果审读无阻塞”状态备份；不需要为本审查再运行一次实验。
