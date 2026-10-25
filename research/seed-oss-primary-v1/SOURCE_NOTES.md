# 来源、许可与修改边界

研究脚本和两篇讲解由本项目编写。未修改上游文件；完整上游快照仅保存在被忽略的`.references/`，不随私有备份提交。来源路径、固定版本、SHA256、阅读范围和原始URL均见`research/manifests/seed-oss-primary-v1.json`。

- ByteDance-Seed/seed-oss固定提交`98e12be7c784c46ea98a4f816babb09965899ae0`，原许可[Apache-2.0全文](https://github.com/ByteDance-Seed/seed-oss/blob/98e12be7c784c46ea98a4f816babb09965899ae0/LICENSE)。推理例程原通知为`Copyright (c) 2024 Bytedance Ltd. and/or its affiliates`、`SPDX-License-Identifier: Apache-2.0`；许可证附录的2025版权主体占位照原件保留，不代填。
- 三个官方HF仓库的LICENSE.txt与上述许可字节相同；模型卡与许可的原始说明均保留在来源记录。模板渲染结果、token ID和README差异用于核验接口行为，其中出现的上游模板文本/文档片段继续归其原作者与Apache-2.0许可，不以项目正文许可覆盖。
- Transformers4.57.3的Seed-OSS配置/实现通知为`Copyright 2025 Bytedance-Seed Ltd and the HuggingFace Inc. team. All rights reserved.`，原许可[Apache-2.0](https://github.com/huggingface/transformers/blob/v4.57.3/LICENSE)。脚本导入已安装库，仅执行meta形状与随机小结构；没有复制完整实现到本项目。
- `checks-v1/template-*.json`为实际模板渲染与异常结果，`full-meta-shapes.json`为形状记录，`tiny-forwards.json`为实际调用计数；不是上游训练或能力日志。`parser-fixture.json`是明确标注的无副作用假调用，没有真实天气或模型服务请求。
- 本项目的原创说明、协议及检查脚本沿用根目录`LICENSE.md`。上述来源归属不表示ByteDance、Hugging Face或原作者对本书的认可。

安装依赖、权重、外部模型API调用、云GPU费用均为0；仅生成教学候选与研究证据，尚无新的正式网站页面。
