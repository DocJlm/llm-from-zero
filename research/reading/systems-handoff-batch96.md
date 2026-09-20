# 第96批交接：导出文件与效果验证

llm-deploy YOLO detect/export两份大脚本全部通读（14,305及32,030字符），两份AST解析通过，未执行上游或后端。systems-batch96-export-validation-scope.jsonl。

教材价值：三段计时不是完整输入输出延迟；导出成功/ONNX结构检查与数值一致、任务质量、后端性能不同。TFLite INT8用100条校准数据/uint8输入输出，CoreML int8用权重kmeans_lut，此TensorRT只FP16开关；不能把所有int8按钮当同一种算法。TensorRT动态profile只变batch。依赖的models/utils目录不在该固定manifest内，未追随外部仓库扩张。两文件GPL-3.0来源头已记，不复制为本书代码。

累计1968记录/592独立完整正文，2935下载SHA全过，余1131（P2=675/P3=456）。后续继续尚未读样本文档与LLM教学配套材料，图片/PDF保持范围缺口。
