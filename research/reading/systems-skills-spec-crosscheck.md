# Agent Skills 附录的格式与历史核查

核查日期 2026-09-19。原教程：Hello-Agents `b4aca1af44b7a492b4bfdec5aa100d556c65db54`，`Extra-Chapter/Extra05-AgentSkills解读.md`，839 行文字/代码/表格已完整阅读，6 张图片像素未读。

本次浏览并读完 [Agent Skills 格式规范](https://agentskills.io/specification) 返回的全部文字、字段表与例子，以及 [Anthropic 首发工程文章](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) 返回的全部正文。图像仅有替代文字，未检查像素，未沿全部外链阅读/安装。网页无固定提交，因此记核查日，不冒称固定历史版本。

规范定点结论：

- 必需字段是 name、description。其他标准字段列有 license、compatibility、metadata、实验性的 allowed-tools。教程使用 `allowed_tools` 数组，并把它解释成权限白名单，不能直接作为通用标准。规范将 `allowed-tools` 描述为预批准工具，且实现支持不同；它不构成跨宿主的权限隔离保证。
- author、version 等附加信息宜按规范放 metadata；不能把教程的顶层 version/required_context/tags 当所有宿主支持的标准字段。
- 规范的约 100 token 与小于 5000 token 是设计估计/建议，不是教程宣称的统一实测值。实际上下文成本取决于清单、加载器和被读资源；没有普遍降低 90% 的保证。
- Anthropic 文章署日 2025-10-16，2025-12-18 更新为开放标准；这与教程“2025 年初进一步提出”的时间表不同。
- 官方文章强调评测、观察触发和脚本/引用的区分，也说明第三方内容的执行风险。外部代码可避免逐 token 生成计算，但正确性仍取决于代码、输入和环境，不能直接承诺消除错误。

其余未核结论：教程中 Playwright MCP 初始 16k→500 token 社区数字缺具体配置和原始日志；2025 数百技能、Google Function Packages、OpenAI 2025-03 Context Profiles 等说法没有在此取得原始出处。不收为已证事实。MCP 是否一次装载全部 schema 属客户端设计，不能当协议的必然限制；安装路径也应按宿主文档固定验证。
