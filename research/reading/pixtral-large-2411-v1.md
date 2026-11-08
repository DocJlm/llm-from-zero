# Pixtral Large 的词表、容量和发布示例

2026-11-08 查看 2024-11-18 发布页的正文、三张评测图与三个示例原图，核对固定模型卡的架构、许可标签、评测版本和服务启动示例。两份发布页目前均标记模型已停止维护。没有运行服务或取得模型权重。[原发布页](https://mistral.ai/news/pixtral-large/) · [固定模型卡](https://huggingface.co/mistralai/Pixtral-Large-Instruct-2411/blob/c1e51f6f11974a1199685d35c62f5a425c2d001e/README.md)

12B 的解码器出自 NeMo 路线，Large 的解码器出自 Mistral Large 2。大号发布文案把约 124B 分成约 123B 解码器与 1B 视觉编码器。公开配置给出 88 层、语言宽度 12288、96 个查询头、8 个 KV 头；视觉是 40 层、宽度 1408、16 个头。两个版本的图块边长和最大图边长都是 16 与 1024。[Large 配置](https://huggingface.co/mistralai/Pixtral-Large-Instruct-2411/blob/c1e51f6f11974a1199685d35c62f5a425c2d001e/params.json) · [12B 配置](https://huggingface.co/mistralai/Pixtral-12B-2409/blob/a5ca2b7a9421a35ea24411c46e970758b8d3c6a7/params.json)

两个版本的换行约定相同，词表编号却不同。按 SentencePiece 的已公开字段解出 Large 的 32768 个条目，对照其配置，图块、行间换行、全图结束分别是 10、14、15；12B 配置给的是 10、12、13。十张图等参数是服务示例中的独立限制。按 131072 个上下文位置，30 张最大正方形使用 124800 个位置，尚余 6272；31 张余 2112，还要支付模板、问题和答案的位置。这个容量算术不能代替服务实测。Large 模型卡列 MRL，12B 模型卡列 Apache 2.0，后续课程按版本标明许可。[词表字段](https://github.com/google/sentencepiece/blob/v0.2.1/src/sentencepiece_model.proto#L263) · [复算脚本](../pixtral-12b-primary-v1/large-config.py) · [读回结果](../pixtral-12b-primary-v1/large-config.json)

发布图将 MM-MT-Bench 裁判分与各准确率分轴显示。详细表中 Large 的 MathVista 69.4、ChartQA 88.1、MM-MT-Bench 7.4；相同表中 Sonnet 的 ChartQA 是 89.1。另有其他模型自报值，用灰字区分。排行榜截图的 Large 是 1159 分，95% 区间为 +10/−11，共 2592 票，所示 Qwen2-VL 为 1110 分。截图上还出现带 2024-11-20 的模型名，比文章标注的发布日期晚，因此不能把这些数值当成 11 月 18 日当天的截面。[原图来源与字节身份](../manifests/pixtral-large-2411-v1.json)

收据是一个可以现场拆解的错误。问题要找咖啡和香肠。图中两杯咖啡合计 9.00 瑞郎，演示又选择了 22.00 瑞郎的 Schweinschnitzel，即猪排。按它选的两行加 18% 小费，算术确为 36.58；票面没有把这道菜写作香肠。讲课时可先让读者指明哪一行支持选品，再给小计算器验金额。另一张损失图中红实线在约一万、两万步出现峰值，红虚线与蓝线又是别的训练记录。企业网页示例能核的是截图里五个标识。三个发布示例均按所显示的图片与原回答阅读，本项目没有生成这些回答，也没有把含收据或标识的原图放入课程下载。
