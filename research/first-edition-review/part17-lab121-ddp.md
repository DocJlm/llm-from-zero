# 1707 · 两进程检查和恢复边界（2026-12-09）

按[执行前约定](part17-lab121-plan.md)实跑。第一次失败仍在[旧目录](../../labs/121-small-lm-project/results/ddp-cpu-v1/)。以下仅涉及自写小材料上的 CPU 工程验证。公开子集两臂相同，效果研究继续停止。没有改动旧训练、旧审计和 V3 读者包。

## 先检查通信，再检查训练

同一 Windows 环境与 Python 3.13.7，NumPy 均报告 1.26.4。[探测程序](part17-lab121-probe.py)先看接口，再用全新临时文件创建单成员组，并尝试一次求和。[当前 2.9.1+cpu](part17-lab121-probe-291.json)报告可用，建组时报 unsupported gloo device。[项目内 2.7.1+cpu](part17-lab121-probe-271.json)成功。单成员组不能证明进程间通信。两套构建的局部观察不能推断所有 Windows 机器、旧失败时的具体版本或唯一原因。

2.7.1 来自 [PyTorch CPU 索引](https://download.pytorch.org/whl/cpu/torch/)，文件 torch-2.7.1+cpu-cp313-cp313-win_amd64.whl，安装时用 SHA-256 `b66f77f6f67317344ee083aa7ac4751a14395fcb38060d564bf513978d267153` 核验，在 .references 下新建可继承已装依赖的虚拟环境，仅安装该 wheel，确认 torch 路径在该环境内。未替换共享安装。这是复核条件，不建议为复现更换日常环境版本。

[准备脚本](part17-lab121-stage.py)核验 V3 的 239 项和旧清单，提取 9 份程序与配置、15 份数据阶段文件并对照仓库。只加入[启动器](../../labs/121-small-lm-project/run_cpu_pair.py)。本次从新目录运行，在 2.7.1 环境用下列方式复查。复核存档的脚本只面向本仓库中已经信任的原件。

~~~powershell
python -B -X utf8 research/first-edition-review/part17-lab121-stage.py fresh
python -E -B -X utf8 fresh/labs/121-small-lm-project/run_cpu_pair.py --output fresh/pair
python -E -B -X utf8 research/first-edition-review/part17-lab121-compare.py
~~~

第三行另读[本次保留记录](../../labs/121-small-lm-project/results/ddp-cpu-v2/)而非 fresh/pair。原始三组各有七份随运行备份的源码与约定，已逐字节核对，仓库只留一份对应源码及[摘要](../../labs/121-small-lm-project/results/ddp-cpu-v2/stage.json)。其余输出逐份复制核对。对工作目录中已有的 54 份文件再次指定相同输出位置，启动器拒绝，全部内容摘要未改变。

## 核了什么

每段两个新进程，6 个退出码全为 0。连续 4、前缀 2、恢复新增 2 步，共 512 次目标呈现，单条完整轨迹 256 次。[原审计](../../labs/121-small-lm-project/results/ddp-cpu-v2/audit.json)两次第一步逐参数检查均通过，裁剪前与合并批次参照的最大绝对差均为 2.2351741790771484e-8。两组首步用相同初始化与抽样，不能当作两个随机种子。耗时字段含验证、同步与写盘，不是吞吐基准。

[额外检查](part17-lab121-compare.py)复跑原审计，用四份自生成检查点逐项重比。第 2、4 步两条路径各九项都相等。第 2 步文件相同。第 4 步 74 个内部成员有两个字节内容不同，分别是 archive/data.pkl 与 archive/.data/serialization_id。只读 pickle 指令检查发现键名 update 的字面量写入次数从 1 变成 2。这里记录的是观察，未把整个差异归因于某个版本或单一键名。文件摘要仍要分别按自己的清单核对。

从第 2 步状态抽取下一步两次微批，逐进程等于第 3 步实录。第 4 步之后仅从随机数状态试抽，没做第 5 步训练。另用原种子重新初始化，两次都回到第 1 步的窗口。独立在内存交换两个进程状态、改变一项优化器步数，保留模型参数不动，全状态比较均能发现变化。参见[保存值与复核结果](part17-lab121-compare.json)。

## 一手资料节选

核对 PyTorch 2.7 [文件初始化](https://docs.pytorch.org/docs/2.7/distributed.html#shared-file-system-initialization)的空路径和清理条件、[DDP 的 no_sync](https://docs.pytorch.org/docs/2.7/generated/torch.nn.parallel.DistributedDataParallel.html#torch.nn.parallel.DistributedDataParallel.no_sync) 对前向范围的说明、[序列化文件结构](https://docs.pytorch.org/docs/2.7/notes/serialization.html#serialized-file-format-for-torch-save)中对象数据与独立存储的区别。另查 [2.9.1 设备工厂源码](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/csrc/distributed/c10d/GlooDeviceFactory.cpp)的异常路径及[问题讨论](https://github.com/pytorch/pytorch/issues/150381)作为排查线索。仅核相关段落，不作通读记录。无 CUDA、NCCL、跨版本恢复、变进程数恢复或质量结论。
