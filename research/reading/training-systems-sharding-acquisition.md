# 1211 分片研究：获取与去重

2026-09-20开始，2026-09-21封版。最新阶段：ZeRO v3的24页全文/图表/末尾AE配置表，固定FSDP2教程411行/内嵌代码/三幅图已实际读完；采用的固定源码选段、协作offload/checkpoint范围及一套2片逻辑fixture设计已完成。实际范围见reading.md，完整边界见handoff。本包没有实施实验或撰写正式章节。

最初获取时点仅完成入口、去重、版本选择及PDF下载，尚未全文阅读；以下获取记录保留该时点顺序，不将下载日期误作已读日期。

## 范围与预算

只服务 1211：ZeRO 的训练状态账、FSDP2 参数聚集/释放与梯度 reduce-scatter、层时序峰值、共享参数、CPU offload 与保存边界。原始算法、DeepSpeed 产品、FSDP1 和 FSDP2 分开；不开展三种框架实现审计。不写课程章节或 Lab，不安装依赖。

本轮实际模型/机制/通信/训练/benchmark 调用预算为 **0**。允许获取、PDF 文字提取/渲染、源码文本读取与文件身份检查。未来实验仅设计一个 2 或 4 分片固定逻辑 fixture、独立全量参照和一次状态往返；必须先写明精确预算再由后续任务决定是否实施，本轮不执行该设计。

## 已有资料去重

- 完整读课程规划的 1211 段（141–149 行）、TS-F/统一范围（189–204 行）及来源队列相应段（220–231 行）。没有重新全文阅读整份课程规划。
- `training-systems-course-planning.md` 52/64 行只记 FSDP2 部分搜索片段和 ZeRO 入口，不是原论文/教程全文记录。本轮检索 `research/reading` 与 `research/manifests` 的精确论文 ID、题名、FSDP_tutorial 和 fully_shard，未发现可直接继承为 ZeRO 原论文全文的新包；这不是宣称已逐个审查所有缓存。
- 继承 `language-batch31b.jsonl` 中 CS336 Spring2025 assignment2 v1.0.4 的既有全文记录，采用其中优化器分片、全量参照和内存口径的教学问题；不将作业引文视作 ZeRO 阅读。`language-batch11l.jsonl` 的 Datawhale DDP 实现记录也不能证明 FSDP/ZeRO。
- 读取 `systems-handoff-batch203.md`：ZeRO-3 图表同时改 offload 和 batch，不能作为纯 stage 对照；继承其已读图表判断，没有本轮再看原图。读取 `smollm-playbook-notes.md` 69–79 行：保留状态/通信/保存分账，以及当时 Nanotron 不支持的 ZeRO3 候选不能算已跑。未重读整个 Playbook 或 Datawhale 产品教程。

## 固定来源选择与获取状态

1. **ZeRO 原论文 v3**：`https://arxiv.org/pdf/1910.02054v3`，2020-05-13，标题 *ZeRO: Memory Optimizations Toward Training Trillion Parameter Models*。官方摘要页表明 v1 已 withdrawn，故不采用 v1 作正文基准。已下载 779206 B，SHA256 `c531734c7d9ee647fda9b4f0e1a6abd6d58ad34e862bc945451b09032be3167e`；全文、图表、附录实际阅读随后单列。
2. **FSDP2 官方教程**：采用 PyTorch tutorials 文件在 2.8 发布附近的固定提交 `b5637fab3b5a7a0d5687ca8c865b9045428e03f0`（官方历史页显示 2025-07-24）。读取目标为该提交的 `intermediate_source/FSDP_tutorial.rst` 全文和全部内嵌代码；引用的完整示例只在实际采用时再固定并记录。当前在线教程为更新版本入口，不能直接当 2.8 文本。
3. **FSDP2 固定实现**：PyTorch 2.8 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`。主研究读 `_fully_shard.py` 必要合同与参数生命周期；协作子范围读取最多六个文件的 offload/checkpoint 所需完整方法。所有逐段阅读与未读行分别登记，不把下载整个文件标成全文读。

GitHub API 的历史查询一次返回 403 rate limit；已改用官方 GitHub 文件历史 HTML 获取固定提交，没有改用第三方转述。`v2.8.0` tutorials raw 标签入口返回 404，未把它作为来源。PDF 提取尝试 bundled `fitz` 时模块不存在；仅探测失败，未安装，随后使用已有 pypdf/Poppler。上述失败不计为阅读。

所有上游字节仅存 `.references/training-systems-sharding/`，不提交。冻结时将给实际产物/源文件 SHA 和完整已读边界。
