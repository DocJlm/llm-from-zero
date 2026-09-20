# 系统与应用资料：第 204–205 批交接

2026-09-20。hello-agents 固定提交 b4aca1af44b7a492b4bfdec5aa100d556c65db54；仅分配的研究路径，无站点/上游运行/模型调用/服务或公开提交。

第 204 批 19 张通信图表全部按可见图面核读；第 205 批 12 张评测图表，其中 11 张已读、一张 partial。14 张透明图片以同尺寸白底副本实际查看，SHA 映射保存在 systems-image-evidence/agents-batch204-render.json 与 agents-batch205-render.json；原图不变。正文只补读引用旁文、评分定义及示例的指定范围，不重计独立教程。

本书可以借鉴的表达是把模型产生调用、程序执行、协议连接、数据与结果分开画；不能沿用以下误述：

- 单个 MCP Client 连三个 Server 的图须解释为客户端层聚合，而非实例关系；MCP 2025-06-18 架构定义逐 Client 的隔离 Server 会话。传输表将 Memory/HTTP/SSE 与 stdio/Streamable HTTP 并列，并写 HTTP 无流式，混淆标准传输、历史兼容与 SDK 测试实现。
- A2A 生命周期图的 Created/Negotiating/Accepted/InProgress/Paused 不对应所核 v0.3.0 枚举。普通和流式发送也不是每次必须连续执行的两步。接口路径应按协议版本和 transport 映射。
- ANP 图的中心发现类与后面 DID/HTTPS 描述图属于不同抽象层；没有把课堂类名当完整官方实现。服务目录只作为上游示例，没有逐个产品外部审计。
- 作者部署截图的 SUCCESS 与下方灰色“Publish to MCP Registry”应分别理解。另一截图含 key，未抄值、未调用；部署界面不证明实际工具效果。

必要协议定义只核读三个带版本的官方网页指定段落，范围和链接在 systems-agent-protocol-image-crosscheck.md，不声称全部协议/SDK读完或代表发布时最新版本。

评测图中的具体问题更影响本书：

- BFCL Multiple 表述成“调用多个不同函数”，而官方数据说明该类别为多个候选中选一个调用。完整 BFCL 也不是只有四类 AST；AST 匹配、真实执行、状态检查不同。导出 JSONL 后运行官方脚本，仍不自动保证与榜单全部条件一致。
- GAIA 玩具例表按“删冠词、列表排序”判成 7/10。固定官方 scorer.py 104 行已逐行全文读，字符串不删冠词，列表按顺序逐项比较。独立标准库小例计算应为第 1/5/6/8 项匹配，即 4/10；原脚本只读未执行，没有真实模型或数据集评分。
- GAIA 源码固定在 hf-spaces/gaia-benchmark/leaderboard@9f133d71362e77b3539f1514f31b9c101a545fec，文本/SHA 见 systems-evaluation-evidence。外部源码不混入十一仓库母集计数。
- 胜率图二分支漏平局；正文 Wins/Total 定义下全部平局的 raw win rate 是 0，“相当就约 50%”不普遍成立。四维均分可用较高流畅度掩盖数学错误；正确性 1、其余 5，均分 4 仍超过 3.5。独立反例在 systems-evaluation-image-counterexamples.json。
- AIME 原保存输出已早先审过，本批只补新截图。人工界面 approved 与“答案正确”评论并非推导证据，不重跑或重计题库审查。

详细版本/行号/限定在 systems-evaluation-image-crosscheck.md 和逐图台账。GAIA 提交截图 12-4 的长 prompt 在原像素横向截断，已看完其他可见字段，仍留 partial；没有为清零假装读到屏外文本。

审计结果：3373 批记录 / 3412 有记录路径，602 独立完整教程；3428 下载 SHA 全过，必要字段/unmapped/hash failure 均为空。6060 母集中 full_text_read 2442、non_tutorial 865、duplicate 97、partial 8、unrecorded 2648。2579 媒体尚有 2276 无逐项记录，正文已知引用下限 1447；上下文已分类 225、待分类 2354。全部旧缺口继续保留，整套阅读/整书验收尚未完成。

后续继续 LLM 基础及框架的关键教学图，再依实际上下文处理操作截图与样本图片，不把产品和业务素材扩为本书选题。
