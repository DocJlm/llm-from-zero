## 同一个输入，换一层以后还得到同一个数吗

解压后，在能看到 `labs` 的目录打开终端。下面的复算用 Python 3.12 或更新版本，只需标准库，不需要联网。完整实跑的环境和命令另列在末尾。

### 先写三行研究约定

我把什么交给新对象？我用哪些输入来区分原来的权重和改动后的权重？我会保留哪些检查失败？请在看结果前先写下自己的判断。

最小例子只有两个输入和一个输出。固定基座是 (2,−1)，低秩分支的 A 是 (1,2)，B 是 0.5，缩放为 2，所以增量是 (1,2)。偏置为 0。把增量计入一次应得 (3,1)。四个输入依次是 (2,−1)、(1,0)、(0,1) 和 (3,1)。先手算一次，看看哪个输入会让你分不清增量算过几次。

### 翻回证据

- [微软仓库的保存与加载说明](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/README.md#L101-L114)将适配参数单独保存，另备基座。训练过偏置时还要按[相应选项](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/README.md#L134-L146)处理。本例固定偏置。
- [Linear 的模式切换](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py#L127-L153)决定何时写入权重。[适配器筛选函数](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/utils.py#L30-L49)决定留下哪些字段。另看 [PyTorch 2.9 的状态字典](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Module.html#torch.nn.Module.state_dict)和[加载说明](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Module.html#torch.nn.Module.load_state_dict)。
- 在 `plan.json` 中看 `grid` 和 `criterion`，再看 `results.json` 的 `groups`。每组的 `source` 是保存前的结果，`merged` 是当时的状态记录，`keys` 是整层字典的实际键。记录带有这个标记，不表示权重文件中也有它。

### 分清四种交付方式

~~~powershell
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --mode train
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --disable-merge
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --path adapter
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --path wrong
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --path dense
~~~

`selected` 给选中的条件。`initial` 是读入后第一次输出，`reference` 是只加一份增量的目标。`passes` 有五行，依次是初次前向、评估两次、训练两次。每行按输入顺序列出是否通过。`matches` 要求五次所有输出坐标都满足原容差。

- 默认的 `full` 把整层字典交给同配置、初始未合并的新 LoRA 层。默认从已合并状态保存，第四个结果为 15，目标为 10。改从训练模式保存或关掉合并后，再看它是否仍为 15。
- `adapter` 只带 A 和 B，把它们装到匹配的原基座上。程序允许缺少基座权重与偏置，并核对没有遗漏别的字段或添入意外字段。`wrong` 只把接收方基座的第一个数加 1。对照这两项，想一想接收方必须另外知道什么。
- `dense` 只取权重和偏置，加载到没有低秩分支的普通线性层。转置保存时已按逻辑方向还原。先问此时的权重里是否已含增量。

`all_counts` 是这个固定组合表的核对总数。每个路径 48 组，同一组的五次观察共享同一个接收对象。一次程序完成复算，只说明记录与各自机制能对上。里面有刻意制造的失配。

### 试试能让错误躲过去的条件

~~~powershell
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --fixture zero
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --fixture challenge --transposed --float32
~~~

`zero` 关闭了数值上的改动，不能用于排除增量重复。`challenge` 继承前一份非零方向题。看第三行输入为何会暴露前两行没有发现的差异。复算采用原协议的绝对加相对容差，先按十进制精确算式求值，转成测试精度后再判断。

### 可选的原代码实跑

记录环境为 Python 3.13.7、PyTorch 2.9.1+cpu、单线程。使用 Lab117 第 2 节说明的独立 CPU 环境。先核 [MIT 许可](https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/LICENSE.md)和 `plan.json`。程序要求全新的下载目录与输出目录。下载四份固定上游文件的命令只取源并校验。确认文件身份后，第二条才从对应的两个类与一个函数建立这次实验。

~~~powershell
python -B -X utf8 labs/117-replication-target/adapter-reload/collect.py --source my-lora-source --fetch-only
python -B -X utf8 labs/117-replication-target/adapter-reload/collect.py --source my-lora-source --out my-reload
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py --report my-reload/results.json
~~~

若环境版本不合、摘要不合或路径已存在，先查具体错误，保留原件。不要为取得一致输出修改原条件。读者可将 `my-reload` 与本书记录分开比较。压缩包只含原创脚本、构造输入、历史结果、来源与项目许可等，不含上游源码或张量文件。未做参数更新，也没有检验恢复训练或推理速度。
