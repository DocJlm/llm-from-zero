# 来源与原创范围

本Lab的记录本、表格数值、题答、证据框、裁剪见证、关系图和错误例均为本项目原创，沿用项目[CC BY-NC-SA 4.0许可](../../LICENSE.md)。5×7字形在Lab101原创字形基础上补齐所需数字/字母，不读取外部字体。渲染只把明确规格变成PNG，不是模型作图或OCR。字段VALUE意为数值，DETAIL意为另一列细节，A1/A2是第1/2行。

方法采用范围及上游限制见：

- [1606来源与设计](../../research/reading/multimodal-instruction-intake-design-v1.md)、[交错数据设计增补](../../research/reading/multimodal-instruction-intake-design-v2.md)。
- [OBELICS阅读记录](../../research/reading/multimodal-instruction-obelics-v1.md)：有序图片出现、资产去重/任务去重及统计单位；不复制其数据。
- [RLHF-V阅读与限定探针](../../research/reading/multimodal-instruction-rlhfv-v1.md)、[偏好子合同](../../research/reading/multimodal-instruction-preference-contract-v1.md)：相同条件、修订映射、加权分母与缓存；不复制其训练代码/语料。
- [Lab101固定Qwen2-VL实现范围](../../research/reading/multimodal-resolution-qwen2-vl-code-v1.md)：后续真实处理器审计沿用该固定基座，新的运行证据另存，不因旧Lab通过就宣称本Lab已通过。
- [Lab102真实编码审查](../../research/reading/multimodal-instruction-encoding-v1.md)：完整处理器、batch/单样本对照、NFC原文位置追踪及显式修订；只补读固定fast tokenizer封装的offset透传段，不宣称阅读Rust分词器全部实现。

上游原文、依赖和模型各自许可不变，快照不提交。不存在众包标注、教师模型调用、云GPU花费或预训练模型效果记录。制作阶段的检查范围见README和research，不能把输入生成成功写成模型答对。
