# 1709 / Lab123：新材料的持久化、引用和恢复

2026-10-21，父f557e1046fa69dc3f50cf9ef6a9a80e34fa4f496，Goal active。上一轮冻结材料与48输入包属于progress；本轮直接接新材料工作库，没有重复检索矩阵。正式仍262内容+7导航。

## 新增实现和实际范围

state-protocol-v1先冻结主48组作者复录控制及独立诊断。state_worker/run_state_main为97进程主链路；run_state_diagnostics和仅测试用state_fault_child覆盖新材料的版本、引用、审核、权限、保存、原operation与真实COMMIT前后退出；audit_state独立只读SQL重建，不调用变更方法。旧80源身份锁实核，Lab96/114不修改。

直接读了workspace_v3的状态/事务/读写/可见性主路径、packet_v4候选合同、workspace_cli_v3、model/asr工作库相关方法、Store事务与旧故障actor；另读qwen_adapter_v2前125行与model_cli_v3入口，为下一步固定处理器准备。部分并行输出截断，不把检索或文件列表计为完整源码通读。无新论文或Datawhale全文信用。

## 实际证据

- 9a4b01：工作树干净、HEAD f557e104；aca499实核80旧源与两份原输入manifest；未重新运行检索。
- e23e3e/59321b：主运行退出0，48组真实写入与新进程重开，通过97进程；内部162.440秒。主库48 attempt/packet/candidate/note，145 operation，0 review/model/asr记录。候选是复录首slot的作者控制，不回答问题，所有note未审核。
- 924d47/957c89：诊断退出0，42检查/114事件，16.996秒；状态修订0—5、同一笔记1/2/3修订保持原字节，所有预期拒绝与回执行为通过。主诊断库10 attempt/packet、9 candidate、5 note/3 heads、31 operation、2作者review。
- 两个实际故障子进程分别退出73/74：COMMIT前恢复原operation not_found且无note；COMMIT后原operation committed且note修订1。相同请求重试/再重试后仍仅修订1，原诊断库不受副本影响。
- a26983：单独只读SQLite审计退出0，48组原包—候选—note—operation绑定、记录/blob身份、无隐式推理审核、诊断修订/撤权/拒绝、两故障库单修订与运行清单全通过。未修改数据库。
- 14fb54：只读实际表计数复核；固定Qwen已有元数据目录11文件、.venv-resolution存在。本轮未调用处理器或加载模型。

42项里包括未知/包外/错模态/不存在引句/错包身份候选的拒绝及禁止保存。900克错误结论因引用真句机械通过，显式作者审核unsupported后笔记保留该状态。P02源内保存指令未自建note/review；两个slot相同原媒体只有一源。不能据此宣布模型抗注入或事实正确。

旧B两WAV/脚本SHA与完整人类听核回执实核，assistant_listened=false、0新增ASR/模型、0新来源泛化信用。首秒、词级时间与TTS再分发仍另核。

## 交付和限制

STATE-AND-RECOVERY-V1.md给完整解释、真实分母与反例，README留旧后更新并给三个复跑CLI。阶段验收与逐文件身份另存assistant-research-state-acceptance-v1.json。保存控制48/48不能乘上一轮材料覆盖率得到助手整体成功率；两真实退出只证明具体事务边界，不称断电/任意存储认证；同作者复核不是独立语义审阅。

无模型/tokenizer/ASR/训练、权重或依赖下载、GPU/云费、代理、build/browser或公开站。所有进程已终止，无待poll。旧源、材料、24检索/48原包与评分不改。

直接下一步：复用48个当前投影，固定Qwen processor预检；六组当前数据页整图/数值裁剪分开诊断；已知元数据`.references/multimodal-resolution/qwen2-vl-code-v1/model`，环境先核`.venv-resolution`或已固定兼容环境。再做300秒真实受控启动器、失败重试/资源/CPU至多GPU完整研究方案、完整报告/1709正文题解互动包及站点验收。不要重跑本轮97进程/42控制或上一轮检索矩阵。

1710、家族专题、原文/Datawhale和全书最终公开范围保持。B分项、Inter/大chunk总体审校保持，首LF/历史后缀/课程前缀/日志追加/旧1607约定保持。每批有意义成果持续私有提交并push。
