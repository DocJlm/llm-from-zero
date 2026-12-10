# 同一个会话编号，在两类消息里从哪里读

固定 easy-vibe 教程有一段两轮对话。第一轮读模块，第二轮追踪调用位置。八份待核译本都以 `ClaudeSDKClient` 为小标题，代码却连续调用两次 `query`。第一轮的编号决定第二轮给 `resume` 传什么。每份译本实际对照了 15 个非空行。[逐篇笔记](easy-vibe-sdk-session-20261210.jsonl)

## 让解析器读两条消息

用自编的 `session-example` 作为编号，分别放入初始化和完成消息。对 Anthropic Python SDK 固定提交 `8411d8eae` 的解析器、类型和异常模块逐个核对 Git blob，再从临时目录导入这三份原始文件。项目版本为 0.2.190。下面是本机离线解析的结果。[固定解析器](https://github.com/anthropics/claude-agent-sdk-python/blob/8411d8eae17fd9531805be343123692d11f23b56/src/claude_agent_sdk/_internal/message_parser.py#L230) · [运行记录](easy-vibe-sdk-session-20261210.json)

| 输入事件 | 解析器给出的对象 | 从哪里取得编号 |
| --- | --- | --- |
| `system`，子类型 `init` | `SystemMessage` | `message.data["session_id"]` |
| `result`，子类型 `success` | `ResultMessage` | `message.session_id` |
| `result`，`is_error=True` | `ResultMessage` | 仍有顶层编号，`result` 可以为空 |

初始化分支按译本原样读取顶层 `message.session_id` 会产生 `AttributeError`。从 `data` 读出编号、再构造 `ClaudeAgentOptions(resume=...)`，对象保留了同一个值。缺编号的初始化消息仍能解析，读它时要检查字典里的值。缺编号的结果消息在解析阶段就触发 `MessageParseError`。因此，记录一轮运行时，可以把“取得编号”“运行结果”和“下次准备接续哪轮”分别写入记录。实际重连效果还要观察第二轮消息。[类型定义](https://github.com/anthropics/claude-agent-sdk-python/blob/8411d8eae17fd9531805be343123692d11f23b56/src/claude_agent_sdk/types.py#L1649) · [官方会话文档](https://code.claude.com/docs/en/agent-sdk/sessions)

复查使用 Python 3.11 或更新版本。从官方固定提交取[核验脚本](easy-vibe-sdk-session-20261210.py)中列出的四个文件，按原相对路径放在 `.references/agent-sdk-parser-8411d8ea/`。在教材根目录执行 `python -B -X utf8 research/reading/easy-vibe-sdk-session-20261210.py`。整个检查只读快照和构造本地对象，模型调用数为零。
