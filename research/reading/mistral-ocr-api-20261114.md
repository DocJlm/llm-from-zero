# Mistral OCR 的页、块和置信度

2026-11-14 检查第一代、第三代和第四代 OCR 的官方发布说明及十份固定 Python SDK 类型文件。第一代发布页核输入与交错输出描述，第三代核表格结构、评测段落和三幅原图，第四代核输出字段、偏好方法、五类评分误差和两幅总览图。没有把嵌入视频、逐语言图或 SDK 其余模块记作通读。[一代](https://mistral.ai/news/mistral-ocr/) · [三代](https://mistral.ai/news/mistral-ocr-3/) · [四代](https://mistral.ai/news/ocr-4/)

2025 年 3 月的说明强调把文字和图片按照阅读顺序写入 Markdown。到 2025 年 12 月，第三代可用 HTML 表示合并单元格。一个横跨两列的表头即使一个字也没错，若丢了跨列关系，下游读数仍可能归错栏。2026 年 6 月的第四代说明把块类型、位置和置信度与转写一起用于回看原页。发布说明列出支持的能力；请求时还要看客户端设置。[发布说明](https://mistral.ai/news/ocr-4/)

页索引从零开始。固定 SDK 的页尺寸给出像素宽高和 DPI，正文块有四个角点数值，表块还可携带对应表的 ID。请求里 include_blocks 的默认值是 True；置信度粒度可以取词、块或页，默认未指定。页对象允许 blocks 和 confidence_scores 缺失或显式为空。块内容平均置信度、内容最低置信度与块类型置信度分属三个字段，缺一个信号不能改写为零分。把“最高页均分”当作“每一个表头都读对”的依据，会丢掉定位错误所需的信息。[请求定义](https://github.com/mistralai/client-python/blob/d3da3bd3c63d0502449e1e765bc2d3c16d0d2f1d/src/mistralai/client/models/ocrrequest.py) · [页对象](https://github.com/mistralai/client-python/blob/d3da3bd3c63d0502449e1e765bc2d3c16d0d2f1d/src/mistralai/client/models/ocrpageobject.py)

第三代原图中，中文组的模糊匹配标为 97.1，手写子集为 88.9；另一张胜负图给第三代相对第二代总体胜率 74%。这三项的比较单位各异。第四代的人工盲评使用 600 余份文档、12 种以上语言。逐个对手看图中的五个胜率，其印刷值等权平均为 71.78%，与发布页概括的约 72% 相符。单项胜率不能还原逐份优胜样本数。公共 OlmOCRBench 在正文写为 85.20，总览图标签四舍五入为 85%；另一个 98% 属于内部多语言数据集。发布方还指出参考转写错误、等价公式、公式分段、分栏顺序及页眉归类都会改变计分。技术带读应保留评测输入、比较对象和计分单位。[评测与限制](https://mistral.ai/news/ocr-4/)

本分支清单还列了 Phoenix-VL 1.5 Medium。报告第 3.2 节明确指出其视觉编码器沿用 Pixtral 设计，可用于讲视觉适配。不能凭同一条资料推断 Mistral OCR 服务采用该编码器。此次仅定位该论文的身份和模型架构段。[Phoenix-VL 报告](https://arxiv.org/html/2605.10391v1)

全部快照按原始字节核对。在根目录执行 `python -B research/mistral-ocr-api-v1/check.py` 可检查 SDK 字段声明、默认值以及五个印刷数的算术。图片只按来源校验，脚本不生成 OCR 预测。[来源清单](../manifests/mistral-ocr-api-20261114.json) · [实际复算](../mistral-ocr-api-v1/schema-check.json)

另核第二代模型卡的版本与结构标注条目，核 4.1 模型卡的标识与能力段，以及更新日志中 6 月 23 日、7 月 16 日、8 月 31 日、9 月 29 日四条相关日期。6 月加入段落框与类型，7 月发布 4.1 并增加块级置信度，8 月正式可用；4.0 于 9 月 30 日退役。页、块、词三个请求值返回的层级组合分别为页，页与块，页与词。以上范围按三份 HTML 快照校验，其他产品更新没有计入阅读。[版本日志](https://docs.mistral.ai/resources/changelogs) · [第二代模型卡](https://docs.mistral.ai/models/ocr-2-25-05) · [4.1 模型卡](https://docs.mistral.ai/models/ocr-4-1)
