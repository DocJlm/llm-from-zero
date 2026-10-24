# Lab151真实CPU训练、生成与恢复

2026-10-24，父dd3ddd5b，Goal active。原核心数据/模型保留；只新增运行模块、派生视图与结果，并更新有before快照的三份说明。正式337内容+7导航不变，其他模型家族、Datawhale和公开验收未缩小。

视图将原统一truth分成train2412/val318/test399条，原图片不复制。离线preparer才读全真值；训练与验证分别读本split单步，生成只读公开请求及其源图，评分才读测试真值。13检查覆盖真实open与3越界拒绝，不宣称OS沙箱。

三组均完成6步连续和2+4恢复，完整payload精确相同；text254个保存张量/49Adam参数状态，clean与noisy各257/50。Python、NumPy、Torch、epsilon/time/eta和数据游标均入状态。每组27坏状态拒绝，实际本地执行36次优化更新、72次backward和108次Editor前向；这是重复运行的物理总量，各模型最长仍6步。

生成比较13个恢复用例，拒绝29坏状态。text/clean的full-cache最大误差约9.54e−7/7.15e−7，导出PNG相同；同算法恢复的完整状态、原始张量与PNG精确。真实链第一步输出供第二步，正确中间图对照的第二请求逐条配对，rollout未读取gold中间图。采用矩阵685个Editor入口，另有源码配对修订前的32个预试入口；本地生成总717，训练加生成总825。包外重复执行另记，不能混成更长训练。

generation-check-v1因raw_file_sha比较终止：容器根名不同，但pickle、storage与其余成员内容一致。已保留原源/日志，检查器改为逐个验证各文件hash、规范化ZIP成员、tensor与PNG；采样代码未为这项问题改动。原父进程终态后，generation-check-v2复用完成作业并只补未执行项。

文件评分15反例通过；初版故意损坏pt触发weights-only解析器IndexError，已局部转换为无效输出并完整重验。18主要请求合法18，编辑、保持、对象、标签、整图成功全0；8个cached输出是重复执行对照。两幅实际图已经查看，所有神经结果仍是噪声，不能称编辑成功。

新增外部核查仅3条部分阅读：官方2.9 DDP与serialization采用段，以及安装2.9.1 writer构造器21行。HTML下载403保留；固定官方GitHub d38164a545b4a4e4e0cf73ce67173f70574890b6快照成功。范围和观察见preserve-edits-runtime-files-v1.jsonl；无整文件通读或Datawhale增量信用。

完整fresh包外运行状态与逐产物核对以preserve-edits-recovery-v1/package-workflow-check.json为准。直接下一按adoption-next.md接图像四正式页/两交互与阅读验收，再所有既定范围。无新GPU/推理API/下载权重/安装/代理/费用。
