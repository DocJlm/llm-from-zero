# 第 10 章协议图表：必要定义定点核查

2026-09-20。对应 hello-agents 固定快照第 10 章，范围是三份官方网页的指定段落，不是协议全量通读、SDK运行或产品审计。

- [MCP 2025-06-18 架构](https://modelcontextprotocol.io/specification/2025-06-18/architecture)：实际核读提取行 21–114。Host 管理多个 Client，每个 Client 与一个 Server 建立隔离会话。图 10-5 将一个 Client 连三个 Server 应说明是客户端层的聚合示意；“上下文共享”也不表示各 Server 共享完整对话。能力在初始化时协商。
- [MCP 2025-06-18 传输](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)：实际核读 25–52、69–87、158–174，定位标准传输及兼容边界。此版本标准传输是 stdio 与 Streamable HTTP，后者可用 SSE；旧 HTTP+SSE 与 SDK 内存 transport 不能混作五种同级标准。“HTTP 无流式支持”失当，断流也不等于取消。
- [A2A v0.3.0 规范](https://a2a-protocol.org/v0.3.0/specification/)：实际核读 428–478 方法映射、528–537 发现位置、1142–1144 终态规则、1232–1288 TaskState。图 10-7 的 Created/Negotiating/Accepted/InProgress/Paused 不是该版本枚举，不能原样编码；图 10-8 的接口路径亦须按 transport/version 映射。该版本推荐 agent-card.json，流式与非流式发送是不同选择，不是每次必走两步。

以上 URL 带规范版本，但未另锁网页仓库 commit；不声称是发布时最新规范。未阅读全文其余章节、外链及 SDK 源码。本书真正采用协议时仍需固定版本和对应实现。ANP 的课堂自研发现类、MCP服务目录及发布平台未做外部现状核查；图表中的“官方/热门”也不作本项目背书。
