# Lab96命令与对象映射（设计）

命令名llm-study尚未实现。以下规定待实现语法，README在运行验收后才给实际可运行教程。每个命令共享同一应用服务函数和输入Schema，不复制一套更宽松的校验。

| 命令 | 输入/默认 | 结果 |
|---|---|---|
| init --workspace DIR | 新目录，默认包内资料/Policy/Config；已有数据库拒覆盖 | 初始化清单、版本与有效配置身份 |
| task create --workspace DIR --title TEXT [--task-id ID] [--operation-id ID] | 缺ID由CLI生成；构造TaskCreate | Task及其持久操作身份 |
| ask --workspace DIR --task ID --query TEXT [--top-k N] [--request-id ID] [--generate] | 默认extract、默认集合来自Config；构造AskRequest | 同步等待实际AttemptView；不把状态打印成虚构逐字输出 |
| replay --workspace DIR --task ID --fixture ID [--request-id ID] | 明确重放；从选定作者原件取绑定问题/集合/top_k | 标示replay_fixture的AttemptView |
| show --workspace DIR --attempt ID [--artifact ID] [--after-seq N] | 只读，当前scope过滤 | AttemptView；可选择一个原体，事件分页 |
| history --workspace DIR --task ID [--limit N] [--cursor TEXT] | 只读，limit默认20，最大100 | AttemptPage |
| tasks --workspace DIR [--limit N] [--cursor TEXT] | 当前owner | TaskPage |
| notes --workspace DIR [--limit N] [--cursor TEXT] | 当前owner且按当前scope显示摘要 | NotePage |
| note show --workspace DIR --note ID | 只读 | NoteView |
| note save --workspace DIR --input JSON_FILE | SaveRequest全文，操作ID由调用者保留 | Receipt |
| review --workspace DIR --input JSON_FILE | ReviewRequest全文 | Review；同事务生成操作Receipt |
| operation --workspace DIR --id ID | 原ID查询，只读 | Receipt |
| recompute --workspace DIR --attempt ID [--request-id ID] | 明确新extract尝试，复制问题/集合/top_k，移除fixture_id | 新AttemptView，parent_attempt_id绑定原尝试 |
| corpus import --workspace DIR --input JSON_FILE | 可信操作者CorpusImport，带预期index摘要 | Receipt与新索引身份；整体事务 |
| policy update --workspace DIR --input JSON_FILE | 可信操作者PolicyUpdate，revision CAS | Receipt |
| config model --workspace DIR --input JSON_FILE（或--profile PROFILE_FILE） | 完整ModelConfigure或由CLI读取当前摘要组装；--disable可设null | Receipt；只改可信配置，不试调用模型 |
| serve --workspace DIR [--port N] | 持writer锁，绑定127.0.0.1 | 实际本地地址/令牌说明，直到用户退出 |
| doctor --workspace DIR | 包内清单、Schema、资料/DB版本和有效配置检查 | DoctorReport；不调用模型、不下载权重 |

统一--json仅改变输出形态。正常交互默认人可读摘要，仍给出实际ID和草稿/审核/保存状态。标准输出中的诊断不作为业务成功依据；退出0表示该命令的合同完成，失败非0，模型length/unknown不冒称成功答案。

读命令可与serve并行，写命令在另一writer持锁时workspace_busy；不要偷偷代理到一个未验证的服务。服务内的取消由页面/API发往所连接的那个服务，另一个CLI不能根据历史PID终止进程。取消已终止尝试返回already_terminal，不修改旧记录。

只接受符合语法的ID和有上限的数字。JSON_FILE由明确的本地操作者指定，API不继承任意路径权限。分页cursor是应用返回的base64url编码有限JSON键，不含SQL；仅解码已规定的排序键并用参数化查询。无请求时不得通过doctor偷偷测试收费/模型服务。取得当前配置摘要的status/doctor信息不包含启动令牌；修改model profile用明确的本地配置操作，不在网页问答夹带地址。

对同一owner，列表按created_at_us、主ID降序，cursor精确保存上一页末尾二元键。notes按note_id当前修订列摘要；被遮盖的笔记不显示正文或旧标题。事件按seq升序，after_seq为0–10000，每次最多128；next_event_seq和events_complete让前端继续读，不能静默截成“全部事件”。

Config.app_port是默认端口；serve的显式覆盖只改变本次监听，status.frontend_binding记录实际地址，不伪装成已持久改配置。尝试config_sha256指已保存的处理配置；status.config_sha256可供可信配置CAS使用，不能用前台令牌替代。
