# MCP 与 Agent SDK 的定点核查

2026-09-19，只核对以下官方文档段落，未声称整个文档体系通读或实际运行SDK。

- [MCP reference](https://code.claude.com/docs/en/mcp)：项目级配置在根目录 `.mcp.json`；远程传输配置用 `type`；环境展开支持 `${VAR}` 与 `${VAR:-default}`。读了工具返回的传输/配置/状态段落及项目范围、环境展开段落。文章还包含许多未读小节。
- [SDK permissions](https://code.claude.com/docs/en/agent-sdk/permissions)：读 allowedTools、dontAsk、disallowedTools 和 bypassPermissions 段落。`allowed_tools` 为预批准清单；配 `bypassPermissions` 不会把未列工具排除。上游教程的“只读”示例不能保证只读。

对应 Datawhale 全文笔记在 easy-vibe-root-25.jsonl。上述当前文档是修订线索；撰写本书实际示例时还须固定SDK版本并做针对性验证。
