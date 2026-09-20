# 1214 专家派发：获取与范围

最新状态（2026-09-21）：限定研究、中文笔记、唯一 fixture 设计与来源身份已完成，准备交接封版；尚未创建实验，也未执行机制。Lab74 的 9 文件及作者交接保持封版。

本轮只写本前缀研究记录与 `.references/training-systems-expert-parallel/`。采用 Megatron Core 0.15.0，代码固定提交 `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`；官方版本网页另存获取字节与身份，不以版本 URL 保证网页永久不变。

## 先定边界与预算

- 已读课程 1214 与 TS-F 对应范围：从给定路由表开始，解释 token 复制、派发、专家计算、加权归并、容量与空专家，以及实际进程组。907 的 router 训练和 MoE 架构不重讲。
- 先复用 Switch 与 DeepSeek 的既有真实阅读记录，不把本轮回读研究笔记说成重新读原论文。新读范围为官方 0.15.0 MoE 页面完整正文、示例与图示，加固定源码中实际采用的完整函数或明确初始化片段。
- 排除 DeepEP/HybridEP、Transformer Engine 后端实现、整库审计、产品实测及新增训练。
- 当前执行预算为 **0 模型、0 forward/backward、0 dispatch 仿真、0 矩阵或特殊函数计算、0 通信、0 更新、0 benchmark**。只做网络获取、文本提取、阅读、AST/JSON 与文件 SHA 检查。
- 后续只设计一个 2 owner 的固定 top-k fixture。保留梯度对照有实际教学价值：同一 token 的多条专家路径须累加输入梯度；专家权重梯度须带固定门权；空专家应得到零梯度。它不检查 router 学习或离散 top-k 的导数。拟至多全量参照与派发候选各 1 次前向、1 次反向，0 更新；具体数值和账目待来源读完再冻结。

## 最初盘点时点

本节记录开始研究时点，不代表后续最终状态。已定位课程与现有 MoE/DeepSeek、tensor-parallel 记录；第一次合并读取输出截断，只用于发现入口，不记成完整阅读。官方 0.15.0 MoE 页面已打开但尚未完整回读，尚未建立本轮上游缓存。后续真实范围在 `training-systems-expert-parallel-reading.md`，最终身份在来源清单与 freeze。

## 已确认可复用的范围

完整回读 `moe-mtp-source-reuse.md`：Switch v3 全文 40 页及附录 A–F由既有研究者读过；DeepSeek V3 的 MoE 阅读已有独立笔记。本轮继承这些阅读者与版本，不增报原文全文阅读。1212 已区分 dense rank generator 与 expert rank generator，并特意把 EP folding 留到本轮；不能把 dense 的 TP×CP×DP 示例直接套到专家组。

## 完成时点

官方 0.15.0 页面 article 提取的 491 行、全部示例/表/ASCII 图已读，页面注释掉的容量 PNG 从固定 commit 另取并看图。7 份 Python 文件只读 reading 声明的完整函数/明确片段；所有 7 文件只做 AST 语法解析，没有 import 或调用。10 份获取/复用的原始缓存身份逐项与 acquisition metadata 比对，3 份本地提取/记录另列来源身份。设计 JSON 仅解析并核可有限序列化，没有数值关系计算或派发模拟。最终采用范围见 reading，源码细节与页面差异见 notes，固定输入/预算见 design，包身份见 freeze；本段不把最初盘点改写成当时已读完。
