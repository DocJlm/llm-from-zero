# Lab67：计时和 Profiler 分开看一次更新

状态：**普通计时已保存，原生trace已修复并单独补采。** results/reference-v1 保留首次30更新的20条计时、完整事件/聚合行、S3/S5与原failed报告：首次导出失败，最终8类检查只完成前2类。修复经 results/export-probe-v1 的零模型单区间验证；results/trace-recovery-v1 仅从原S3补4次诊断更新，六类补采检查通过，2份原生trace已写出且S5匹配原timed-S5。累计34次更新、408个目标呈现，普通计时没有重跑。完整经过见 research/reading/training-systems-profiler-root-results.md。

模型复用Lab28的1936参数小解码器，先核原文件SHA再导入定义，不运行其main、不改旧实现。数据是固定的两种输入长度T4/T8；它们只作系统工作负载，不是能力测试集。设计和一手证据在`research/reading/training-systems-profiler-{design,notes,reading}.md`。

## 先看两个分支

每种输入从同一模型初值独立开始：

1. 先做3次更新，保存S3。S表示已经完成几次更新，T表示输入长度。
2. 连续做10次不带Profiler的更新，每次保存原始纳秒值；第二次之后另存S5，最终到S13。
3. 创建新的模型和优化器，从刚保存的S3恢复；用Profiler运行两次更新。第一步是Profiler预热，第二步才采集，对应S4→S5。
4. 窗口关闭后保存诊断分支S5，与计时分支的S5逐值比较。比较不另跑模型。

总预算固定为30次前向、反向和AdamW更新，360个目标呈现。20次提供普通计时样本，只有2次更新进入正式trace。Profiler预热也真实改变模型，已经算进预算；`p.step()`只是推进采集状态，不等于optimizer更新。本实验不调用Timer/autorange，因此没有其隐含预热或动态重复。

T4输入/标签为`[2,4]`，每次8个有效目标；T8为`[2,8]`，每次16个。输入已经shift，无PAD，执行位置数恰等于有效目标数。模型、CPU float64、先float32初始化、随机种子、AdamW与Profiler选项均在`config.json`固定。

## 固定运行入口

要求Python **3.12**、PyTorch **2.8.0+cpu**，使用现有固定环境，不升级依赖。原始结果保存在 `results/reference-v1`。下面写入新的 `results/my-first-run` 目录：

```bash
python -B -X utf8 labs/67-training-profiling/run_lab.py --output labs/67-training-profiling/results/my-first-run
```

输出目录必须不存在；程序拒绝覆盖已有结果。源码可从其他工作目录调用，但上面相对命令以仓库根为起点。没有`--device cuda`、可调seed、重复次数或超参搜索入口。

只有进入CLI执行时才导入Torch，检测`kineto_available()`及CPU活动支持。缺少支持就保存真实失败，不换成旧Profiler或伪造trace；不下载模型、不启动GPU、不自动安装。

现行导出通过 trace_export.py：先让Kineto写入ASCII临时文件，核非空及JSON事件，再由Python逐字节复制到目标路径。ASCII临时目录条件在模型运行前检查；如果系统临时目录包含非ASCII字符，需在启动Python前为TEMP/TMP选择合适目录。首次源码保存在Git提交 efe3e72；原始结果绑定其来源，新导出工具不会回写历史身份。

probe_export.py 与 recover_trace.py 是这次保存故障的固定维修记录，不是普通读者复现必需的额外训练。它们拒绝复用已存在输出目录；补采脚本只接受已核SHA的原始结果，不接受任意外部检查点，不重复生成普通计时。

## 计时边界是什么

输入、标签已在CPU内存中。普通计时从调用更新函数前到函数返回后：函数内清梯度、前向、算loss、反向、optimizer.step，随后删除命名的logits/loss局部引用并返回`None`。函数外不持有这些输出；计时内不读取loss.item。这个清理不代表参数、梯度、优化器状态也被释放。

计时包括这段Python函数里的最小阶段计数、空上下文包装和更新工作。它不包括输入创建、checkpoint复制、文件保存、打印和Profiler。第二个样本之后的S5复制虽然在计时外，仍可能影响之后的缓存条件；这里保存全部十个值，不宣称完全没有观察扰动的稳态。

数据驻留、单线程的小CPU实验不能代表真实DataLoader、磁盘、分词、网络或GPU流水。原始时间单位是ns；Profiler表与事件单位是us。摘要采用固定线性插值分位数、中位数、范围和IQR，不挑最小值，也不看结果后追加重复。总目标数除总耗时与逐步吞吐的中位数分别保存。

## Profiler看什么

诊断分支标注`update/zero_grad/forward/loss/backward/optimizer`。`record_shapes/profile_memory/with_flops`启用，stack/modules关闭。只收CPU活动；Profiler耗时不混进普通计时。

原始Chrome trace按shape各保存一份；`report.json`保留全部事件和按输入shape聚合的全部行，不只留前十。事件含thread、node、is_async、原始起止、total/self与直接父子索引。选一组合法的同步同线程父子区间，以保存字段复核`self = total − 直接子事件的total之和`。找不到合法区间就记无法完成，不制造一棵树。

total含嵌套，不能逐行相加当墙钟；avg按调用count计算。CPU memory是分配/释放归属线索，不是RSS或峰值。FLOPs只覆盖工具支持的公式估计，不据它填写MFU。这里没有开stack，所以不调用要求stack、shape、memory同时启用的memory timeline。

## 检查点与失败记录

S3、计时S5、诊断S5包含原始Tensor的独立快照：每个Tensor先detach再clone，容器递归复制，不保存随训练继续变化的浅state_dict。保存模型、非持久buffer、现有梯度、optimizer、实际使用的CPU RNG、输入/标签、步数和来源身份。新模型/优化器先构造和load，最后恢复CPU RNG，再逐值核对S3；不为核对另做前向。

程序只读取本次自己创建、并已记录SHA的内部状态文件，使用`weights_only=True`；没有读取外部pickle的命令选项。这些状态用于分支一致性，不构成任意中断点的续训产品。

每个真实更新完成后，先登记完成数和S4/S5标签，再调用`p.step()`。活动窗口内不复制S5张量；窗口结束后才保存。若回调或导出失败，已完成的更新数、原始计时值、逐行加入的事件与成功文件仍在失败报告中；不重试更新，不补跑trace。若失败阻止了S5文件产生，就如实保留缺失，不冒称所有状态已保存。普通异常可保存；强杀进程、断电或磁盘写入失败不在保证内。

## 预期产物与检查范围

正常完成时包括：

- `run-start.json`：执行前固定来源、配置、软件/OS/CPU标识与零调用状态；设备标识只在维护结果中。
- `report.json`：每阶段attempted/completed、实际位置、原始ns、摘要、完整事件/聚合行、状态比较、8类检查和异常。
- `initial-T4.pt`：两种输入共享模型初值的参考；T8构造时逐值比较模型/优化器/RNG等共同字段。
- `T4/`、`T8/`：各自`S3.pt`、`timed-S5.pt`、`profiled-S5.pt`、`trace.json`。

八类检查对应固定身份/输入、真实调用预算、采集窗口/标签、精确状态恢复与S5、self区间、原始计时摘要、完整CPU诊断、全新目录与保存身份。均使用本次已有数据和文件，不添加模型调用、自动求导探针或有限差分。

首次固定执行的真实结果见开头状态与原始报告；尚无优化收益比较。CPU的小工作负载不能据此推断GPU优化，计时波动完整保留，不追加计时追求好看的加速。
