# Lab123：在新材料上比较学习助手的取证方式

本项目比较同一检索榜单的单段输入与相邻段上下文，在相同当前版本、权限规则和文本上限下记录实际材料可用性，再通过固定模型、引用审核和笔记回执完成端到端研究。CPU机制结果不能代替尚未执行的模型质量结果。

研究约定在`study-v1.json`，六组新原创材料的作者输入在`corpus-spec-v1.json`。纸桥、发芽、降温、纸船、照度与排队记录的数字均为构造教学例子，不是真实物理测量；P01/P02为开发，P03—P06为确认，作者见过全部内容。旧Lab114 B音频只作已听核的来源链校准，不进入“新材料”泛化分母。

当前完成材料与检索输入阶段：`prepared-v2/`含18张实际PNG、19份文档修订（含一份权限控制）、24题及分开的评分参考；`results/retrieval-v1/`保存24份榜单、48个实际Lab114材料包。新增六项合同检查、90段偏移/12裁剪核查、24查询的权限控制和48包复算通过。`prepared-v1/`及`results/data-intake-v1/`是首次ID兼容失败，保留原样，不作为可用材料。

确认组12道可回答题的“全部指定段落进入输入”为atomic 9/12、adjacent 11/12；全材料分别14/18与16/18，但覆盖段落数均32/36。结果、反例和限制见[材料与输入报告](DATA-AND-EVIDENCE-V1.md)。本轮模型调用为0，不能把这些数叫作答对率、引用支持率或助手整体成功率。

持久工作库阶段也已完成：48组既有输入经过作者“复录原文”候选保存与新进程重开，共97个进程；另有42项换版、撤权、引用与真实提交边界中断检查。直接只读SQLite审计核回原候选、笔记修订、回执与blob字节，全部通过。结果见[状态与恢复报告](STATE-AND-RECOVERY-V1.md)。保存控制没有回答研究题，不能将48/48计为模型或助手整体成功率。

固定处理器阶段已完成：48个当前文字投影、六组整图/数值裁剪共60输入实际预处理；三项边界控制通过。单独重建60份token序列与12份全部像素patch，最终全部一致。首次审计漏载tokenizer_config的两个新增视觉标记，失败、诊断与修后v2均保留，原运行未改。详见[处理器输入报告](PROCESSOR-EVIDENCE-V1.md)。仍未加载权重或进行模型前向。

单次受控启动已实现：Windows Job Object中挂起创建、加入后恢复、实际脚本核成员身份；13项真实进程控制、一次原模型CLI的缺权重失败与同操作只查询、一个作者缺结果恢复控制均通过。Windows原生CPU/内存字段与实际执行阶段留档。五设备配置的936个任务已冻结为计划，未运行完整模型矩阵；见[运行控制与计划](CONTROLLER-AND-PLAN-V1.md)。

批处理、每job最多两次尝试、保存重开、明确语义评审和全936清单收集已实现。18主控制+8新边界与独立OS/SQL/账目审计通过；首次相对路径错误、首双rank初始化锁争用及各源码版本保留。当前使用research-plan-v4/plan.json，936科学条件未改；详见[批处理与评审报告](BATCH-AND-REVIEW-V1.md)。作者控制不能计为模型成绩。

完整[CPU至多GPU资源指南](RESOURCE-GUIDE-V1.md)和[综合研究报告](RESEARCH-REPORT-V1.md)已完成。固定meta结构2208985600参数与独立闭式算式核回；双卡提案核了参数覆盖/共享绑定，尚无实际切分模型运行。[1709完整课程](../../docs/zh-cn/course/17-independent-research/assistant-research-project.md)、[实验页](../../docs/zh-cn/labs/assistant-research.md)和两个保存证据互动已接入；读者包提供固定依赖、真实资料与有限保存重开入口，实际站点验收范围另见research记录。

当前后端仅支持Windows；尚无全机GPU排他锁/统一吞吐窗，准备与保存未独立CPU/内存采样。指南明确后续测量规范，未填造模型性能。当前执行仍research-plan-v4，旧源与原运行保留。

下面从仓库根目录运行，使用已经具备Pillow与jsonschema的Python；示例指向本项目现有环境，不会自动安装。输出路径故意使用新的`labs/runs/`目录，已存在时程序拒绝覆盖。先查看本次保存结果即可，不必重复矩阵。

```powershell
& .venv-dense/Scripts/python.exe -X utf8 labs/123-assistant-research/test_packing_v1.py -v
& .venv-dense/Scripts/python.exe -X utf8 labs/123-assistant-research/prepare_v1.py --output labs/runs/lab123-reader-data
& .venv-dense/Scripts/python.exe -X utf8 labs/123-assistant-research/audit_data_v1.py --prepared labs/runs/lab123-reader-data --output labs/runs/lab123-reader-data-audit
& .venv-dense/Scripts/python.exe -X utf8 labs/123-assistant-research/run_retrieval_v1.py --prepared labs/runs/lab123-reader-data --output labs/runs/lab123-reader-retrieval
& .venv-dense/Scripts/python.exe -X utf8 labs/123-assistant-research/measure_evidence_v1.py --prepared labs/runs/lab123-reader-data --run labs/runs/lab123-reader-retrieval --output labs/runs/lab123-reader-measurement
& .venv-dense/Scripts/python.exe -X utf8 labs/123-assistant-research/audit_retrieval_v1.py --prepared labs/runs/lab123-reader-data --run labs/runs/lab123-reader-retrieval --measurement labs/runs/lab123-reader-measurement --output labs/runs/lab123-reader-retrieval-audit
```

材料渲染默认读取Windows已有微软雅黑字体；其他环境可传`--font`指定实际可用的中文字体。字体文件不分发，字节摘要和Pillow版本写入清单；更换字体或版本可能改变PNG身份。文档创建时间与packet UUID也会改变新产物身份，复跑不是与已存JSON逐字节相等的承诺。比较时以材料内容、规则和明确的来源身份为准。

所有新输出目录必须不存在。原Lab96/114源码和历史结果不修改，模型或依赖不自动下载，不产生默认云GPU费用。来源、实际运行和未完成范围保存在research记录中。

持久化部分的复跑命令如下，使用上面新生成的材料与检索目录。`run_state_diagnostics_v1.py`只对自己创建并关闭后的工作库副本执行两次进程中断；不会修改已有工作库。它测试明确的COMMIT边界，不模拟断电。已保存的当前证据无需重跑。

```powershell
& .venv-dense/Scripts/python.exe -X utf8 labs/123-assistant-research/run_state_main_v1.py --prepared labs/runs/lab123-reader-data --retrieval labs/runs/lab123-reader-retrieval --output labs/runs/lab123-reader-state
& .venv-dense/Scripts/python.exe -X utf8 labs/123-assistant-research/run_state_diagnostics_v1.py --prepared labs/runs/lab123-reader-data --output labs/runs/lab123-reader-state-diagnostics
& .venv-dense/Scripts/python.exe -X utf8 labs/123-assistant-research/audit_state_v1.py --prepared labs/runs/lab123-reader-data --retrieval labs/runs/lab123-reader-retrieval --main labs/runs/lab123-reader-state --diagnostics labs/runs/lab123-reader-state-diagnostics --output labs/runs/lab123-reader-state-audit
```

处理器命令使用事先准备并通过旧Lab114锁文件校验的固定元数据目录，不会下载缺失文件。下面沿用本项目已经存在的目录与环境；`.venv-resolution`实际复用了`.venv-dense`内的包，运行清单记录真实源码路径，不能据环境目录名认定隔离。

```powershell
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/run_processor_v1.py --prepared labs/runs/lab123-reader-data --retrieval labs/runs/lab123-reader-retrieval --state labs/runs/lab123-reader-state --model-dir .references/multimodal-resolution/qwen2-vl-code-v1/model --output labs/runs/lab123-reader-processor
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/audit_processor_v1.py --prepared labs/runs/lab123-reader-data --retrieval labs/runs/lab123-reader-retrieval --state labs/runs/lab123-reader-state --processor labs/runs/lab123-reader-processor --model-dir .references/multimodal-resolution/qwen2-vl-code-v1/model --output labs/runs/lab123-reader-processor-audit
```

下面冻结完整计划并检查当前Windows控制器，仍不启动完整模型矩阵。缺权重检查要求指定目录只含固定元数据，若已有权重会直接拒绝，避免意外加载。

```powershell
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/build_research_plan_v1.py --prepared labs/runs/lab123-reader-data --retrieval labs/runs/lab123-reader-retrieval --processor labs/runs/lab123-reader-processor --output labs/runs/lab123-reader-plan
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/probe_controller_v1.py --output labs/runs/lab123-reader-process-controls
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/probe_controlled_model_v1.py --prepared labs/runs/lab123-reader-data --retrieval labs/runs/lab123-reader-retrieval --model-dir .references/multimodal-resolution/qwen2-vl-code-v1/model --output labs/runs/lab123-reader-controlled-model
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/probe_controlled_recovery_v1.py --prepared labs/runs/lab123-reader-data --retrieval labs/runs/lab123-reader-retrieval --model-dir .references/multimodal-resolution/qwen2-vl-code-v1/model --output labs/runs/lab123-reader-controlled-recovery
& .venv-resolution/Scripts/python.exe -X utf8 labs/123-assistant-research/audit_controller_v1.py --controls labs/runs/lab123-reader-process-controls --model labs/runs/lab123-reader-controlled-model --recovery labs/runs/lab123-reader-controlled-recovery --plan labs/runs/lab123-reader-plan --output labs/runs/lab123-reader-controller-audit
```

## 解压后的有限连接检查

保留根目录labs/research结构与固定Lab96/114源码，先读START.txt和SOURCES.txt。已有Python、Pillow与jsonschema环境后运行 `python -B -X utf8 labs/123-assistant-research/reader_check_v1.py --output labs/runs/my-reader-check`。5个实际进程分别初始化、写入两种P01比较题作者候选并重开；2条未审note，0模型/分词/ASR。原资料/结果只读。参考包不含依赖、上游元数据/tokenizer/权重/字体或B音频；旧日志与batch绑定保留原身份，新研究使用新root。
