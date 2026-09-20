# Qwen3-VL 定点原始证据核查

2026-09-19，仅用于纠正self-llm相关描述，不计论文或模型报告通读。

- [30B-A3B 官方 config](https://huggingface.co/Qwen/Qwen3-VL-30B-A3B-Instruct/blob/a1a366ff9f1a9dbdee99ace32deebb29a1bb52cb/config.json)：网页config段68行完整读取；固定提交a1a366ff9f1a9dbdee99ace32deebb29a1bb52cb。专家128、每token8，DeepStack视觉层索引8/16/24。不能沿用教学文默认60/top4。没有把此配置扩展为所有家族版本。
- [4B-Instruct 官方模型卡 Quickstart](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct#quickstart)：定点读277–337，引用开发版4.57.0，示范processor.apply_chat_template直接生成输入。未通读报告或评测图，不作当前库最低兼容版本的完整测试。
- self-llm固定e0fe14a35123f5cab6d32cb9e716b571bf0994cf，架构文第4行与API文第32行是对应疑点。服务/测试HTTP200问题由源码静态路径确认，未发请求复现。
