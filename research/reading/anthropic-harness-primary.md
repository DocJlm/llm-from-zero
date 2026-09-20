# 长期 Agent 原文与源码

- 原文：[Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)，Justin Young，2025-11-26。2026-09-19全文读到脚注，包括表格与代码；配图像素未查看。
- 作者把环境初始化与后续增量开发分开，使用功能清单、进展文件和Git保留状态，并要求从实际用户流程验收。脚注明确两类agent主要是初始提示不同，工具和运行框架相同。文章是Web开发工程观察，没有给完整对照统计；JSON优于Markdown及向科研推广的结论仍有条件，原文也保留多代理效果未定的问题。
- 配套目录固定提交 `4ac18d5e3a9d0ebc2f5bfb144de0879fb3d1ee53`，14文件全部已读，其中11份教学正文/源码、3份许可/依赖/忽略配置。逐文件Git blob SHA和SHA256已核对。manifest仅覆盖该子目录及根许可，不是整仓库通读。
- `requirements.txt`实际是 `claude-code-sdk>=0.0.25`，未锁版本；`.gitignore`只排generations与logs。根MIT与子README许可措辞不一致，不直接复制上游实现。
- 89个上游纯解析测试通过，额外边界输出见 `anthropic-harness-boundary-checks.json`；没有启动SDK、联网模型调用、生成应用或实际执行被检查的Shell字符串。
- 分析重点见 `anthropic-harness-code.jsonl`：进度统计的类型错误、完成退出缺失、初始化失败衔接、命令白名单边界。不能把这些检查写成完整harness复现。
