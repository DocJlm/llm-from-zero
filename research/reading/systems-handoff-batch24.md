# 第24批：Phi4 GRPO与Qwen3-VL完整教学流程

2026-09-19，20份记录保存 systems-batch24-self01–04.jsonl：9篇完整独立文章、2份完整Notebook、8份配套代码/配置、1份近重复文章映射。累计850条/292篇独立全文。新增固定提交requirements已通过git blob与SHA256，下载总2735；无上游执行，图片/widget未审阅。

- Phi4 GRPO正文584行、Notebook17cell和完整100步表/所有保存文本输出均已读。仅Exact相同的97段Extracted重复Response去重，HTML表保留所有数值转TSV读完。派生文本置.references/derived/systems，不进入公开资料。
- 当前NB仅xmlcount奖励，旧输出却有五种奖励与correctness打印；当前600+128预算/未设maxsteps与旧日志200token/100step不一致。源码仍可有意义，但日志无法验证该源码。正文有基线无system/adapter有system的混杂，单题不能证明推理提高。
- Phi4 NER源码确认数据1800训练和模板/JSON目标问题，与第23批一致。未运行。
- Qwen3-VL DeepStack文章、FastAPI695行及四文件、vLLM307行、LaTeXOCR1000行及三配套源码/配置全文完成。另963行近重复文的相同段映射、全部差异已读，不重复计文章。
- 专家数已用官方30B-A3B固定config核对128/8，不沿用默认60/top4；记录 systems-qwen3-vl-crosscheck.md。模型卡只定点Quickstart，不计报告通读。
- FastAPI异常返回200使客户端假阳性；测试最终条件还漏image_ok；本地视频路径应由服务端解释。多模态服务不因端点名相同就兼容OpenAI响应schema。
- LaTeXOCR自定义collator有教学价值，但只处理单图、文本截断可破坏视觉token/grid一致性，eval_dataset传入却未启用评估；五例20→60%是小样本观察，batch差异也改变更新步数。比较脚本同时加载两份基座，资源条件要独立核算。
- DeepSeek初代7B部署/API/聊天/LoRA四文一Notebook完成。Notebook23cell无输出，补足正文遗漏PEFT/map；历史版本依赖不作为当前安装建议。

接续第25批：DeepSeek QLoRA、MoE、Coder/R1-distill与剩余部署训练教程。记录参数/精度/缓存等口径，不把上游图表称当前实测。
