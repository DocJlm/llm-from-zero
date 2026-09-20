# Lab62 N1/N2 修复与历史身份交接

2026-09-20。依 root 授权完成局部维护，原有限数学结果不变；没有新完整生成。计划先存于 `grpo-course-maintenance-plan.md`，当前六生成来源在检查前固定于 `grpo-course-maintenance-run-plan.json`，SHA256 `9d314d895c4464955dd9e4264a1da20b7da40e85f7acafcf1b334b80538fac74`。

## 已改范围

两个 CLI 在导入项目数值模块前，用非 assert 的 `if not __debug__` 明确拒绝优化模式。当前 driver 在调用存储审计前就持有 `storage_checks` 与 `available_partial` 中的 variants/实际计数。每个正例、拒绝结果及时写进共享容器；进行中的变体名位于 `current_unit`。成功阶段仍使用原 schema，finish_stage 清除 partial 标记后保存。

protocol.py、run_lab.py、verify_saved.py 的原字节分别在 `labs/62-group-relative-objectives/archived-source/cpu-formal-v1/`，三者大小与 SHA 在复制前后实核一致。旧报告只接受固定旧 run-plan 全字节身份、完整六来源与四 provenance；其中 protocol/run 核准确归档字节，其余四个数学/fixture 来源仍核未改的原路径。核验工具独立输出当前身份。新 driver 读取新维护 run-plan，当前六来源须全部匹配，不能静默复用旧计划。

旧 report、七阶段、storage-checks、原 run-plan 和原 numerical-freeze 均未修改。旧 numerical-freeze 的三条 live 源码路径现在改版，因此旧脚本的原地比较不再代表历史包完整性；新映射审计逐条核其 20 产物与 2 依赖，精确将三条原路径映射到上述三个归档，另外 19 条继续核原字节。这个映射不接受报告提供的任意路径/SHA。

## 实际检查

`research/grpo-course-maintenance-check.py` 一次执行首次通过，结果 `grpo-course-maintenance-check.json` 为 8740 字节，SHA256 `f0441aeee2d3720a79d2ca076dd2e8f8a8fb44fdcae012fc62ce83ee647ad73b`。

- 仅身份：旧 20+2 精确映射、当前六来源/新计划、六 Python AST，以及两个 guard 在项目导入前的位置通过。
- 一次正常旧报告 CLI 通过。生成身份模式为 `known-cpu-formal-v1-archived-source`；一个新进程重建同一四个固定差分坐标。原报告 SHA 仍为 `a29e018fb07f7094f7c10148747d44007ba5266938c272871a711de199e78214`。
- run/verify 两个 `-O` 入口各执行一次，均非零退出并给出明确拒绝，stdout 为空；指定新目录没有创建。两次都未导入数值模块，0 差分。
- storage 单元桩只做一次受控后续失败：正例返回、前两个变体拒绝、第三个变体触发预定 RuntimeError。保留下来的是一条完整正例、两条 variants、当前 `valid-denominator`，check 开始/完成为 2/1，variant 开始/完成为 3/2；序列化后相同。四次桩调用，真实 numeric reconstruction 计数为 0。

受控 RuntimeError 是事先设计的验证事件，不是隐藏的首次执行失败。整份维护脚本没有意外失败或事后改输入。没有重新运行 13 项目标的完整 driver 生成、没有新不同差分坐标、自动求导、优化、critic、抽样或上游执行。

当前 driver 的全新成功生成路径本次只做源码/身份核对，没有再整体执行；成功存储 schema 兼容性有代码审读支持，不能将受控存储桩说成所有异常或磁盘故障都已验证。README 限定仓库根目录、Python 3.12、正常非优化模式。

## 章节窄修订

补 Python 3.12、禁优化模式及旧来源归档说明；全部数学文字、代码块和六题答案不变。旧候选与旧 README 保存在 `grpo-course-author-snapshots/`。`research/grpo-course-revision-check.py` 一次以准确逆替换恢复旧候选字节通过；结果 `grpo-course-revision-check.json` 将最终候选与原两份作者检查绑定。这次没有重跑正文代码或公式渲染。

当前候选 `grpo-course-1106.md` 为 37893 字节，SHA256 `9ea7378a57633d2b0cf63533676f8cbe05778dcfd0891a8d981039ffc10dcf99`。原作者 194 公式/六题/唯一片段检查由精确旧快照保留；最终包不把旧检查 JSON 的章稿 SHA 改成新值。

本维护阶段全文读原 protocol/run/verify、旧 run-plan 和旧数值冻结脚本；独立审阅采用 root 转达及实际展开的 N1/N2/预算段，没有重复其脚本执行，不宣称重新通读上游论文。独立修补审查、正式网页接入和手机验收仍由 root 处理。
