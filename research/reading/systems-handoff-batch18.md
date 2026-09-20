# 第18批交接：从GPU Notebook追到运行与证据契约

2026-09-19，固定 hello-gpu `9abf09618682c9c65ad5dfe288ceb9fa06a8e315`。

20条记录在 `systems-batch18-gpu01–03.jsonl`：10份完整实现/runner/解析源码，3份依赖配置，3份激活脚本（其中2份字节重复），4份历史实验元数据/摘要（CSV与JSON同源重复）。17条full_text_read、3条duplicate，均不计独立教程。累计730条记录，251篇独立正文。新增61份固定提交HIP/Bash/配置/CSV，下载后Git blob SHA核验，2734份累计SHA256均通过。未执行上游脚本、安装包或GPU计算。

关键审校结论：

- 第6章`kernel_strided`是32个元素内置换，并非跨越更大区域；其默认stride32不互质，注释所说公平合并访存比较不成立。输出语义也改成置换。tail CPU参考可越界、参数无范围检查、fabs NaN漏检，均静态发现。
- 第8章HIP每版本NaN哨兵、全量finite检查、参数约束和正确的偶数median比早章完整；不能泛称所有上游代码有NaN误判。Triton却复用同一output且t1前不重新毒化，某些漏写可沿用t0正确值。周期4096输入也有覆盖盲点。
- Notebook调用的摘要器有严格三源七实现/参数/finitepositive/sourcehash校验，收窄了“仅退出码”的疑点；profile完整仍只要求各实现对应CSV中有名称含vector_add的行，资源字段可全部unavailable。完整性保证须描述准确。
- `profile_all.sh`自身默认skip而非自动direct，Notebook才调用resolver并选择direct。bundle resolver根据共环境假设填版本，未实际查询bundle版本；release line匹配也不等ABI成功。
- 当前章节源码指纹`cf4e107e427f83021066b09692947419e1970d28bc097fcedeaa9d5b180facf6`不同历史manifest的`5e2e42f864fb7d519df4f88cf30eb8d40f195bd52a9a9d1d0df5618c8ec874fe`。历史seed20260719、各profile6dispatch与当前默认seed20260716/10repeat不同；原始logs/profiles未进入固定Git树，仅保存摘要。
- JSON与CSV字段经数据读取核对一致，只算同源一份证据。三激活脚本字节相同，已去重，未增加独立正文数。

继续：GPU reduction/softmax/attention等教学实现及同步修复说明，随后应用系统剩余正文。公式和计数器相关硬件解释仍需官方资料，静态审查不冒充GPU复现。
