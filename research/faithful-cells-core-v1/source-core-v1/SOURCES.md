# 来源与原创边界

概念起点为HunyuanOCR1.0/1.5报告与发布的视觉压缩、位置、草稿说明；本实验不声称复现作者权重、训练语料、成绩或完整服务框架。

- HunyuanOCR1.0报告v2：https://arxiv.org/abs/2511.19575v2
- HunyuanOCR1.5报告v3：https://arxiv.org/abs/2607.04884v3
- OCR固定仓库：https://github.com/Tencent-Hunyuan/HunyuanOCR/tree/1ef4179e53cf860f7e6fd8276a292e5d05b3e927
- HF模型快照身份：tencent/HunyuanOCR，47644ecc4fc854efa4f505155158831f36773ee4。

本书独立编写5×7字形、卡片世界、生成与独立像素oracle、READ/CELLS协议及小型模型。架构尺寸、四轴配对、独立mask和计划的目标采样确认规则明确属于本实验；不复制上游模型代码。词表用ASCII字节，不分发上游分词器或检查点。

Python标准库、PyTorch、Pillow保持各自许可。原报告、上游代码与模型分别适用原许可（包括Tencent Hunyuan Community及逐文件Apache-2.0身份）；本包许可不重新授权它们。
