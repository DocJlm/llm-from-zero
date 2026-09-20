# 第 91 批交接：RAG 评测夹具与模型适配器

20 条（17 全文、3 空文件/包标记），无新增独立正文。`systems-batch91-rag-fixtures-and-model-adapters.jsonl` 包含 cookbook 全部 utils 七文件、all-in-rag 的图文检索/SQL三夹具/响应评测集/依赖和部署配置/两文本数据、Ollama 小语料及 start-mllm 两空文件。本批新固定下载 12，未运行上游。

可直接用于评测章节的例子：C6 保存 JSON 有 15 问/15 答，ID 一致，但全文审查发现至少五条非完整题目（开场白两条、总结句、单独选项、缺选项NOT题）。`systems-rag-evaluation-fixture-review.json` 保存具体 ID 和实际范围。这不是模型正确率测量，没有核对 IPCC 全文，也不把保存 response 当 gold answer。

图文检索只有六样本，标题说明一起进联合向量；三种query模式适合讲数据流，不支持训练成效/准确率。cookbook SDK 名称与实际服务方和模型需要分开说明；image_demo标题写BLIP而调用封装默认Qwen2.5-VL。工具适配源都全文读过，界面/API/容器没有启动，参考图片没有算作已看。

累计 1938 条记录 / 592 独立完整正文；2921 下载 SHA 全通过；余 1161（P2=705，P3=456）。继续 all-in-rag C9 图RAG/混合检索实现等实质算法配套材料；通用UI、PDF、图像及大型样例数据保留诚实缺口。
