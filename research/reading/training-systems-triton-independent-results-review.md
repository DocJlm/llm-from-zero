# Lab69 首次固定结果：独立只读审查

2026-09-20。结论：已保存的五文件、来源身份、预算和必要地址/所有权记录相互一致，未发现阻断问题。本轮没有执行作者CLI、候选、reference、`math.exp`或任何Torch/Triton/GPU代码；这是保存结果的独立核对，不是第二次机制运行。

## 五文件与来源

读取目录 `labs/69-kernel-tiles/results/reference-v1/`，实际仅以下五文件；逐份读取字节并算SHA：

| 文件 | 字节 | SHA256 |
|---|---:|---|
| run-start.json | 3,107 | 0d212d5dfb673bd8ce4e335d70fb2bcbb703eeb4cefb7f692be17a65fc0a95ff |
| V.json | 6,856 | cdd8d9363db260b9de171e1dae994672fe8d853397d1c5593cb8b2884a3ae77a |
| S.json | 11,400 | ea13a19e5f300f7bfb26898cc9e5e1050115a2b977bd8adcdd5c2cbe772f6028 |
| M.json | 54,257 | 8cd3b200282242bf2dabda7c170c3588d938d7ae3b634cd368db0614d1b06b5b |
| report.json | 93,120 | 2bf2de9abe77f183a2b0da0724aa3dfe78e1f304bc5a8315ec61f8fedf994603 |

report的saved_files四条与实际文件长度/SHA逐项一致；report自身SHA从外部读取计算，不要求其自含哈希。run-start与report中的schema、scope、address_unit、config、lineage、environment全部相同；V/S/M单文件与report.groups对应对象完整相同。

报告中的6条lineage路径都重新读当前准确字节核过：四源run_lab.py `78f7a9…b015c`、mechanisms.py `55e32f…5548d`、config.json `5192e8…0ee7c`、README.md `38555e…59fa`；冻结设计 `5036fa…1615a`；研究freeze `5af35ec89bf98b4eccf80b3891722825264756c7b4c29c9fe2d18f440b8a3059`。均与保存身份一致。config对象也与固定JSON一致。本审查不重新展开整个上游研究freeze，那个范围不是本次运行来源核对的必要条件。

## 完成状态和预算

实际读取report为complete=true、stage=complete、error=null、completed_groups=[V,S,M]。三个组各自complete=true/stage=complete，candidate与reference均attempted=completed=1。

读取的总账为3组开始并完成、3候选、3参照、63个有效输出；math.exp attempted=completed=30，candidate与reference分别15。它来自首次运行保存的调用计数，不是本审查再次发生了这些调用。

27个具名检查均为true：V 5项、S 11项、M 11项。名称与前轮已审源码的预期一致，涵盖解析/稠密参照、唯一输出、padding/行归约、尾组映射/K尾部及逻辑坐标关系。本轮还直接比较了每个组的output与保存reference，63项全部相等；这里是两份已存数值的比较，没有重新计算独立数学输出。

## 必要地址与所有权数据

用只读标准库处理JSON逐条核以下关系，没有导入实验模块：

- 三组writes_per_output全为1；stores地址各自恰好覆盖0–12、0–14、0–34。每条存储value与对应output元素相同。
- V共26条实际读取。每条地址等于8×program+lane，value与保存x/y中相应地址的值一致。没有把13–15的潜在lane当成实际输入访问。
- S共15条读取。逐条核address=8×row+col、col<5、value等于保存dense_rows对应元素；行遍历为[0,2,1]。9个无效lane的reduction_value均为字符串`-inf`，valid=false，对应指数槽均为0。没有读取物理填充123456。
- M共108条A/B实际读取。用独立列明的六块顺序[(0,0),(1,0),(0,1),(1,1),(2,0),(2,1)]核program和lane对应的raw/wrapped行列、A地址3×row+k、B地址7×k+col；k全在0–2，读取value与保存输入一致。
- M每program的K起点为[0,2]；日志中所有valid_k=false的值为0。C写入地址为7×row+col，(row//2,col//4)与该program的固定块所有权一致。35条合法store，48个输出lane中13个无效，加载环绕没有授权越界写回。

S保存首行[0.2,0.2,0.2,0.2,0.2]；后两行相同，为[0.011656230956039605, 0.03168492079612427, 0.0861285444362687, 0.23412165725273662, 0.6364086465588308]，保存row_sums为[1.0,1.0,1.0]。这些是读取原始数值，不是新exp或新归约输出；独立检查没有为增加成功次数重跑softmax。

## 限制与交接

根报告首次命令退出0；本审查没有独立观察该进程，只检查已保存的完成状态与身份。没有动态重做拒覆盖、foreign-cwd、错误注入或失败落盘，不把静态异常路径与一次成功运行扩大成所有故障都能恢复的保证。

本包只能支持固定CPU索引、mask、归约、矩阵分块的结果。没有GPU编译、并行竞争、反向传播、速度、真实DRAM字节或显存峰值证据。四源与五输出保持原字节；如README之后补实际结果，须由root保留原README来源映射，不能回写这些原报告身份。

审查完成，无需重跑。后续1208写作在单独授权路径进行。

审查完成后的时序补记：root随后告知README仅将“尚无结果”改为实际结果摘要，并把示例输出目录改为my-first-run。上文四源准确字节核对发生在这次文档修订之前；原执行README身份仍为38555e…59fa，并保留在执行报告与提交e932962中。不能拿之后的README判原执行身份失败。本审查未因此重新运行实验，也不声称已经独立逐字核了新的README修订。
