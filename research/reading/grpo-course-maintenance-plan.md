# Lab62 N1/N2 有限维护计划

2026-09-20，依据 root 已批准的修复范围，先保存计划再改实现。旧数值结果、七阶段、storage-checks、原 numerical-freeze、原 run-plan、设计和批准一律不改。

## 归档与身份

将 protocol.py、run_lab.py、verify_saved.py 的已冻结原字节逐一核大小/SHA，复制到 `labs/62-group-relative-objectives/archived-source/cpu-formal-v1/`。只接受既知的三个原身份，不从报告自报字符串推导可接受来源。旧 six-source 生成集合中只有 protocol/run 两文件改版；verify_saved 是独立核验工具。

当前两 CLI 在项目模块导入和目录操作前用非 assert 的 `if not __debug__` 拒绝优化模式。新 driver 指向新的维护 run-plan，其六来源必须与当前文件完全匹配。旧报告只通过固定旧 run-plan 身份、完整旧六来源与四 provenance 白名单，并核对两个已归档生成源原字节；另外四个数值来源继续核当前原字节。不接受未知路径、缺少来源、混合新旧来源或任意自报 SHA。

旧 numerical-freeze 的路径直指 live 文件，修补后不能声称旧原地验证器仍全通过。新增仅核身份的映射检查：旧冻结三条受改路径映射到上述三个准确归档文件，其余 17 产物与 2 依赖仍在原路径原字节；旧冻结本身也固定 SHA。保留原文件与旧检查历史，不回写。

## 存储阶段

driver 在调用 storage_contract 前就持有 storage_checks 空列表和 available_partial 中的 variants 列表及实际开始/完成计数。函数只引用这些共享容器：正例完成即追加；六变体每个开始时更新 current_unit/开始计数，每次拒绝后立即追加并记完成计数。后续意外异常由现有失败处理保存已完成记录、正在执行的名称与真实计数。

只有六变体都完成才追加第二条 passed 记录；只有全部存储步骤完成才形成第三条 passed。成功后 finish_stage 清空 partial/current_unit，保留原有成功 schema，旧阶段核验仍兼容。未完成结果不补写成通过。

## 实际验证预算

1. 一次正常新 verify_saved CLI 复核旧 cpu-formal-v1；明确新进程会重建同一四个固定 FD 坐标，不增加不同坐标，0 自动求导/训练/抽样。
2. 两次优化模式拒绝：run_lab 与 verify_saved 各一次 `-O`，须非零退出、显示明确拒绝信息，且 run_lab 的新目录不存在；guard 在数值模块导入前，0 FD、0输出目录创建。
3. 一次 storage 单元受控故障：只将 validate_report 替换为记录调用的桩；正例通过、前两变体拒绝，在第三变体注入未捕获 RuntimeError。检查 driver 共享 state 中保留第一条完成记录、前两条 variants、当前第三变体及真实开始/完成计数；序列化后内容仍在。不跑13目标、不调用数值核验、不模拟真实模型故障。
4. 额外仅做 AST、文件字节/SHA、完整来源集合与当前 run-plan 身份核对。这些不是新数值实验。

不做新的完整正式运行：数学核心与原数据未变，旧报告的一次受审重建和有限存储桩足以覆盖这次局部修改的声明范围。新 driver 的完整从头生成路径本次未重新执行，不将静态身份核验说成新生成通过。若需再执行，先另报预算。

正文/README只补非优化模式、修复边界和历史来源映射说明，不改已有数学结果。先交接实际结果与原失败/修复关系，等待 root 后续冻结指示。
