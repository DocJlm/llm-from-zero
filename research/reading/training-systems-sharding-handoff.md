# 1211 分片研究交接

2026-09-21封版。研究于2026-09-20开始。本次只完成1210正式稿局部回核及1211限定研究/预设计；没有撰写1211章节，没有Lab或实验结果。到此停止写入，交根任务接收。

## 已完成范围

- **1210局部回核已关闭C1/C2**：候选原字节保留，本次曾审的正式 `data-parallel-training.md` 版本SHA256为 `c33c8341585736135298e1ba6d7f5b4d764b9cc01fe824cf9f630b6e7c8e52ae`。该差异只去维护注释并补逐位置CE有限、0不能清除NaN/Inf、microbatches必须可重复遍历list/tuple；数学/控制流未变。记录在既有获准的 `training-systems-ddp-course-independent-review.md`，SHA256 `e00fdba2472f54a1c4818cc6474cd160ceaea767326ea8e68424efcd9f092a9a`。未进行网站验收。最终只读身份检查发现根任务已后续扩写正式页为51828 B、SHA256 `68274e1616f575729a74bab372fd4b9cd55cd3f902238b9bb25cc771e040469b`；本回核不包含这些后续修改，没有将新版本冒称已审。
- **ZeRO v3完整原文**：24页文字与24张整页渲染均逐页读完，含图1–8、表1–10、参考文献及末尾AE配置表。没有把参考文献链接也算全文。PDF SHA256 `c531734c7d9ee647fda9b4f0e1a6abd6d58ad34e862bc945451b09032be3167e`。
- **固定FSDP2教程完整采用范围**：tutorials commit `b5637fab3b5a7a0d5687ca8c865b9045428e03f0` 的411行正文/全部内嵌代码/三幅图。外链example脚本未读、未运行；当前在线更新版只作入口。
- **PyTorch2.8定点源码**：commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`。主研究的6文件实际选段，以及协作代理6文件/2官方文档条目范围分别记在reading与offload-checkpoint-notes；交叉文件复用快照。两者并集是9个源码文件，不声称全库/所有文件全文读完。
- **一套2片预设计**：13个唯一参数、E的两条共享使用路径、3个padding槽、两种有效片长度、root保留/child重聚、一组预给梯度、一次Adam状态更新和一次同布局JSON往返。只有设计，没有生成任何数值结果。

## 后续写作必须保留的条件

1. 原论文ZeRO-100B实测是stage2加ZeRO-R；三阶段算法分析、今天DeepSpeed、FSDP1、FSDP2不能合并成一个产品事实。16Psi状态账依赖原论文FP16参数/梯度加FP32 master/moments假设，不是所有混合精度的常数。
2. 默认FSDP2 root前向后保留参数，非root默认释放；按组AG与预取/通信缓冲区会影响瞬时峰值。理想持久状态除P不是显存峰值。AG/RS的每rank发送、收发总和、dtype与时间口径分别标明。
3. 默认梯度数学平均仍需正确全局有效目标缩放。底层AVG与SUM/前后除法取决于路径，不能把所有实现写成一条无条件SUM调用。
4. 两个名字共享一个Parameter只计一份状态，梯度合并使用贡献；本设计将别名放同一root组，不验证任意跨组tied参数。
5. CPUOffloadPolicy与StateDictOptions.cpu_offload不同；H2D/D2H、pinning、等待和CPU step均有代价。参数全量聚集仍可能占设备空间，不凭此承诺更快。
6. 固定教程两处全量保存代码的文件写入在rank判断外，不能直接复制为可靠同路径写入：所有rank参与收集与单writer落盘要分开。全量CPU字典仅rank0最终持有，不等于只有rank0参与或没有临时设备全量。
7. 协作源码阅读发现未初始化optimizer的get helper可能临时step建状态，不能作为无副作用观测；组合set_state_dict对非root空模型字典还有optim_only路由边界。笔记标为静态路径分析，未构造运行失败。后续只采用已明确的独立模型加载合同或具体程序验证后的组合。

## 实验预设计预算与证据限度

正常完成的未来上限：独立参照13坐标更新+候选owner合计13坐标更新，26次sqrt；3次逻辑AG、2次平均RS；52个梯度/状态数值对；一次39个p/m/v值及元数据的checkpoint写入/读取；8组检查。没有真实forward/backward、模型、通信、进程、GPU、benchmark或故障注入。失败时登记attempt/completed和已完成组；只读verify不重做机制。

352/304 B是设计明确分配/释放模型下的**手算逻辑载荷预期**，排除了Python对象/fixture/reference与真实FSDP的额外copy/stream/allocator/激活，不是设备测量。step2是手定状态起点，未声称已经训练两步。保存后只核同布局数值与别名，不执行下一步，因此不证明真实训练轨迹恢复、DCP重分片或换world size恢复。

协作代理只读核了design.md与JSON上述布局/预算/时序，未发现实质矛盾。主研究仅解析JSON确认结构，读取文件字节/哈希并核清单；没有为审计运行设计数值。没有宣称AST/import、Torch测试或多GPU可用性检查通过。

## 交付文件与身份

所有研究产物在 `research/reading/training-systems-sharding-*`：acquisition、reading、notes、offload-checkpoint-notes、design.md、design.json、sources.json、本handoff以及freeze.json。freeze不自包含；列其余8份产物、69份缓存及6份继承/规划依赖的字节/SHA。sources.json为缓存的来源/派生关系及实际阅读指向，不把缓存数量当全文阅读数量。

缓存全部在 `.references/training-systems-sharding/`，不提交：PDF、派生页图/文本、固定教程/三图、9源码、2文档HTML/所选条目文本、解析工具和2份版本发现HTML。9源码与两文档只是已说明采用范围；台账精确到行。root接收时可只读核全部身份，不需为读取台账再跑任何机制。

## 未做及后续责任

没有新读/审完整DeepSpeed或FSDP1、HSDP、TP/PP/EP、编译/量化扩展、DTensor底层、DCP planner/存储实现、异步保存、NVMe offload或故障恢复。课程规划提到的异步完成边界和NVMe可在后续真正采用时少量补读；本包不为填满规划而虚构这些来源已读。CPU模拟也未实现，更没有真实FSDP/多GPU结果。

真实来源范围足以支持当前核心状态账、层时序、tied身份、CPU卸载与同步保存边界；后续实施应先审设计并固定代码/输入预算，再唯一执行。本次没有Git、发布、网站或其他路径修改；根任务负责私有备份及是否进入章节/实施。
