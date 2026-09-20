# 1204—1206 原始资料接收记录

2026-09-20。接收 Profiler 研究以及 Mixed Precision Training、Training Deep Nets with Sublinear Memory Cost 两篇论文的阅读产物。本批没有执行模型、Profiler、Timer、GPU 或训练；Lab67 的静态实现另行推进。

## 接收与直接阅读范围

root 全文阅读 Profiler 的 acquisition、reading、notes、design、handoff；最终 design 为 13023 bytes，SHA256 f266cbe03893bda73967f6a497e9b4562156f6c9959542904acaa43e9c46793e。另直接核读固定 2.8 源码 timer.py 265—290、torch/profiler/profiler.py 446—511、autograd/profiler_util.py 553—639，分别对应 Timer 隐含预热、schedule 状态和事件 self/total。完整 API 采用范围由协作者的 reading 记录承担，不冒称 root 再次通读这些整文件。

root 全文阅读 precision-recompute 的 reading、notes、teaching-design、handoff；acquisition/freeze 用于来源和身份核验。另直接阅读 Mixed Precision Training v3 的第 3 页 TXT/PNG，以及 Sublinear Memory v2 的第 5 页 TXT/PNG。两篇共 24 页的正文、图表和附录通读由协作者完成，详见对应 reading；root 本次只直接复核上述两页，不重复登记全篇通读。

## 有限复核结果

- Profiler 交接表 4 份产物、acquisition 中 10 份缓存：字节数及 SHA256 全部匹配。
- Precision/recompute freeze 中 5 份产物、52 份缓存/派生文件：字节数及 SHA256 全部匹配。freeze 自身 SHA256 为 3dcfa903c64c07f499b6ea0179892a72a87bfcfea680c07a402ef3f244579a36。
- 核验程序只用标准库读取文件、JSON 和哈希，不导入 Torch，不重做论文图表或实验。首次工具脚本在 JavaScript 解析阶段因反引号冲突未执行，改用字符码构造后只读核验成功；没有模型重试。
- 论文原页确认：FP32 主权重与 FP16 副本会使权重本身由 4 增至 6 bytes/参数；总训练内存下降依赖激活份额。论文关于小于最小正数就归零的概括不作为精确舍入规则，正文须说明中点和舍入模式。
- 重计算原页 Algorithm 1 保存分段入口，反向时重建本段局部前向值。式 (1) 的 O(k+n/k) 是分段特征存储量级；不能当含参数、优化器、workspace 的设备峰值。递归 O(log n) 保存方案与一次额外前向的平方根方案分开讲。

## 实施边界

Lab67 继续采用固定 T4/T8 两种输入，合计 30 次更新、360 个目标呈现。正常计时与 Profiler 诊断分开，从 S3 恢复，诊断 S5 与已有计时 S5 比较，不加数值前向。独立设计审查提出的三个具体合同已转交实现作者：独立复制快照并在加载后恢复 RNG；真实更新完成先登记计数、再推进采集，导出失败不重复更新；保存同步父/直接子事件的原始时间、线程和设备归属，供只读核查。活动窗口内不为进度登记复制 checkpoint。

现代 autocast、GradScaler、非重入 checkpoint 的固定 2.8 接口研究另在进行，尚未接收。不用两篇历史论文替代这些现代接口合同。1204—1206 正式教材和相应实验结果尚未完成。本批先私有 push 阅读产物，仍不公开半成品站点。
