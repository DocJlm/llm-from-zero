# 系统与应用资料：第八批检查点

2026-09-19。第八批新增 61 份实际全文记录：8 篇独立完整正文，另含 Notebook、配套源码、短指导与未完稿。累计 391 份阅读记录、133 篇独立完整正文；均为静态阅读，没有执行上游代码、下载模型、安装依赖或调用服务。

## 已完成

- `systems-batch08-deploy01.jsonl`：21 份。推理框架、Triton、服务、批处理与分布式正文；BabyLlama3 Notebook。
- `systems-batch08-deploy02.jsonl`：7 份。BabyLlama 数据与清洗代码、ICL、CoT、指令微调、Wanda、LLMPruner 完整 Notebook（含保存输出/中断日志）。
- `systems-batch08-code03.jsonl`：20 份。LLMPruner 数据、生成、Llama 原始实现与 HF pruner 等配套代码及包入口。
- `systems-batch08-code04.jsonl`：13 份。HF Llama 完整实现、依赖图、评分、剪枝算子、调度器及计算量工具。

## 课程需要吸收的教训

BabyLlama 数据缓存命中才截断训练集，首次与后续运行规模不同，缓存键也不足以唯一代表语料与词表。ICL 例子并非独立教师蒸馏：同一模型两支均反传、soft LM 缺 log、标签/函数实参错位。CoT 测试输入含答案且逐位置 argmax 不等于生成；保存样本中有日期答案错误。教程应给可核查的数据与真正的生成评测。

结构剪枝必须同时检查权重形状、头维、位置编码、缓存与优化器状态。20% 的通道剪枝预算不等于总参数减少20%。依赖图只追踪当前前向路径，备用分支和未支持算子有具体缺陷；台账区分影响主示例与备用路径的问题。

LLMPruner 的计算量工具将乘加计作一次，部分 functional attention、RMSNorm、RoPE 没有计数；参数函数还分全参数与 requires_grad 参数两种口径。不能据该工具输出直接断言 Llama FLOPs、显存或速度。Wanda 置零稠密张量也不自动减少存储或加速。

量化算法的原论文交叉核查仍仅达到摘要范围，见 systems-quantization-crosscheck.md，不能计为原论文全文阅读。

## 验证和余项

运行本项目 `systems-refresh.py`：2645 个已下载源文件 SHA256 全通过，391 条仓库/路径唯一，2612 条后续队列记录。数字是来源文件计数，不是课程完成率。

继续 llm-universe 应用主线与 start-mllm 多模态主线，再补该组其余正文及关联代码。llm-deploy 的 YOLO 格式实验 detect.py/export.py 仍待阅读；图片像素、外链原论文/PDF、运行效果均未自动算作完成。研究未完成，网站未修改。
