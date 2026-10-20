# 1709 / Lab123：rank批处理、两次尝试、保存重开与明确评审

2026-10-21，父b3351e3e946ad0efa696eba8ec336540eec6836f，Goal active。直接读取已有HANDOFF和原工作库prepare/start/finish/save/review接口，以当前私有仓库为基线续作。没有新增论文/Datawhale通读或新网页信用。B音频既有人类听核继续沿用，不重问。

新增batch_common、run_rank、collect_batch、review_job、freeze_batch_plan；真实入口仍调用旧controlled/model_cli，不重写模型生成。每rank一个写者、每job独立库、同operation恢复、最多两个尝试位置、首次机械通过、默认保存未审、独立explicit review和完整936清单实现。计划v2/v3/v4仅更新新增源码身份，protocol/jobs/inputs/bindings逐字义一致于v1。

实际过程与证据：

- 7df451：freeze传入相对parent导致identity.relative_to失败，未创建计划。7da2df随后探针因缺计划失败，batch-v1保留源码/0检查/0执行。修绝对路径后35b9be生成v2。
- 104d11/7d0ef4：batch-v2退出0、18检查。四个主作者任务：失败前exit17→第二次机械接受并未审保存；两次exit17耗尽；作者缺权重错误不重试；首次机械接受保存。另一个rank入口1预热。共7次作者attempt启动，原数据库重开/重复回执和二次运行字节不变。
- 补评审覆盖预校验与预热质量率禁计，771372冻结plan-v3。065a10/ba3673第一双rank探针失败，5ebeae查明bootstrap SQLite零等待锁争用：一方在启动任务前失败，一方完成1预热。失败原件/模型控制和源码完整保留，未将一方成功写为并行成功。
- 修bootstrap最多等待5秒；rank锁保持非阻塞；全局目录扫描不在别的rank写入时读job元数据，元数据改由对应rank锁下核对。14f11b冻结plan-v4，科学条件未改。a4e513/3971b6新的batch-extensions-v2退出0、8检查，两拥有者时间窗实有重叠、2独立工作库/候选；无GPU运算。
- 76c2c1独立audit-batch退出0：直接查三个源码版本、936原集合/ID/分片、旧80源、8只读SQLite记录/blob/heads、14原生Job当前终止状态和失败成本算术。总10attempt、7authored run/result、6candidate、2note、2review。审核结论为unsupported，note仍原unreviewed，DB字节不改。

主作者集合完整936行为accepted2/failed2/not_attempted932，6attempt墙钟和10.099553900秒、用户CPU3.25/内核1.484375秒、最大JobMemory56958976B；修后双rank集合accepted2/not_attempted934、2attempt墙钟和5.916526300秒。它们均不是模型分数/时延、全局吞吐或显存。4个外层rank拥有者与10个内层attempt不能重复求和资源。

26项通过分属v2的18项和v4针对新增边界的8项；没有虚称当前全部26项被同一版本重跑。零新真实模型入口、分词、前向、权重、ASR、训练、GPU、依赖下载、代理或云费用。只读沿用上一阶段真实缺权重结果做分类核对。旧60processor/97状态进程/42状态控制/检索矩阵与正式222 Node/build/browser不重跑。

目前Windows所有权后端、跨主机绑定拒绝；没有GPU全机排他锁/全局协调计时或POSIX后端，prepare/save尚未独立CPU内存采样。严格评审接口本版只提交一次显式review，修订需原revision接口，不改旧回执。使用方法与真实边界详见labs/123-assistant-research/BATCH-AND-REVIEW-V1.md。

下一步完整CPU至多GPU实验/资源指南与综合报告；若补测量字段须新冻结源版本与新输出，保留v1–v4/失败历史。然后1709八节正文题解交互包/读者下载/正式站检查，再1710、模型家族、原文、Datawhale通读及全书公开验收。正式仍262+7，Goal active，仓库私有持续同步。首LF追加、历史12558B固定SHA、课程前置、implementation-log只追加、旧1607/旧80源均保持。
