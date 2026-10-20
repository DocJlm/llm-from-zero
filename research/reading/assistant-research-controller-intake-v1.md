# 1709 / Lab123：受控单次入口、恢复与完整计划

2026-10-21，父89d2d1bf057e3d55a4aa17aef7fd5adac5f740ff，Goal active。上一轮60处理器与审计修正属于progress。本轮不重跑旧矩阵，完成Windows单次入口并冻结完整配置计划；批量rank/两次attempt协调/收集与语义审核仍是明确下一步。正式仍262+7。

## 一手读取与新实现

读取原model_cli_v3全入口、qwen_adapter_v2生成/解码、workspace_model_v2与旧Web Jobs控制。旧Web用等待后taskkill，不作为新入口的继承保证。Microsoft Learn实际读七页中Job创建/关联/继承/关闭、扩展内存字段、指派约束、基本CPU统计、THREADENTRY32、ResumeThread与CREATE_SUSPENDED/NO_WINDOW部分。七HTML快照391857B放ignored .references/assistant-controller-win32-v1，版本/URL/状态/字节SHA在manifests/assistant-controller-win32-v1.json。不新增模型论文或Datawhale全文信用。

新增windows_job、process_gate、bounded_process、timed_model_worker和controlled_model。挂起创建后加入具名Job、恢复、脚本核成员身份；默认300秒含启动，终止确认另计10秒。Windows原生CPU/内存字段、创建时间身份、原始输出与阶段事件落盘。只读查询原operation；明确归档缺结果仅在实际进程树终止后，不自动重新生成。当前Windows后端，非Windows拒绝无保护降级。

## 实际失败与验证

- 001355/617b24：第一版正常控制退出126，许可绑定外层PID而脚本PID不同，controller-v1及源码/失败原件保留。没有工作模型运行。
- 修复为CREATE_SUSPENDED→Job指派→许可→ResumeThread，脚本核Job身份；关闭启动器先派生子进程的竞态。024e9e/08cdb4新controller-v2退出0，13真实控制通过：正常、3秒超时、遗留子进程、非零退出、取消、拥有者活/死与最后句柄关闭后的子树终止、超过300上限拒绝。未声称真实模型跑满300秒。
- 32e261/57e8a8真实旧CLI经新入口退出0（探针判定），内部进程exit3、业务generation_failed；746token实际预处理后model_file_missing，权重未加载/前向未开始，只有一条local_model run/result，无candidate/note。同operation再调只查询，数据库字节不变。
- 9b57a7作者缺结果恢复退出0：authored_control只登记后睡眠；活进程时归档拒绝且DB不变，终止控制器后原operation仍started_result_missing，显式abandon后单结果，重复只读不再执行。
- 7d4c46计划生成退出0：936计划任务=900测量+36预热，五配置各180测量；主文字720、图像180。二rank72/108，四rank30/42/42/66。全部未执行完整矩阵。
- 859027另写OS/SQL/任务集合审计退出0，当前8个Job/启动进程与全部控制后代均终止；原record/blob和许可/挂起/采样、完整936唯一任务和保存条件核实。未改原数据库。
- 189ea4再次读取实测阶段与计数，额外启动器观察36236→脚本10416/parent36236，原始JSON保留。a272ab七官方HTML快照200且SHA留存。

真实缺权重受控墙钟50.5028614秒，processor构造45.148秒，组合加载/生成阶段0.361秒在查权重即失败。Job CPU用户6.734375/内核2.265625秒、PeakJobMemoryUsed1112027136B，含辅助进程与依赖，不能叫模型内存/RSS/VRAM或性能比较。

## 冻结条件与下一步

execution-protocol-v1与research-plan-v1明确CPU FP32、单GPU FP32/BF16、2/4完整副本，三个测量重复、每rank四类各一次预热、问题SHA分片、每job独立工作库、最多两次实际尝试的允许/禁止类别、质量/保存分母。当前执行单元是每请求新进程，加载每次计成本；预热只影响启动/缓存，不冒充常驻模型预热。

单次入口已实现，但两次attempt协调、rank批处理、缺rank/重复/未尝试收集、显式语义审核、保存/重开与完整资源汇总尚未接入。不要把JSON里的政策当成已运行保障。新runner加入时保留plan-v1，以新冻结源版本绑定完整入口，保持936任务与科学条件不变。使用现有processor-v1/audit-v2、旧实际数据，不重跑60/97/42/24/48矩阵。

本批注册1个真实local_model失败尝试、1个作者恢复控制，实际模型前向/权重加载/训练/ASR/GPU均0；额外真实预处理1次746token。无权重或依赖下载、代理、云费、build/browser/公开站。进程全部终止无待poll；首次失败仍保留。B已有全片人类听核沿用，不重问，短窗/词时间/TTS仍另核。

报告CONTROLLER-AND-PLAN/README命令、源码与原证据落盘，持续私有提交push。完整CPU多GPU指南、1709正文报告题解交互包/正式站及1710、家族/原文/Datawhale、整书最终公开范围不变。Inter/大chunk与历史维护约定保持。
