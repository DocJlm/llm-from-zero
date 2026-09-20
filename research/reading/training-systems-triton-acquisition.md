# 1207 Triton 一手资料获取与范围

最新阶段（2026-09-20）：1206 插入章审已交接，本项限定研究已完成。现已获取官方 3.4.0 固定源码，通读 2019 论文 10 页并逐页看图、三个现代教程、autotuner 实现；benchmark/JIT/语言原语按 reading.md 的明确行段阅读。机制笔记与实验预设计已完成，最终身份见 freeze.json、交接见 handoff.md。文件获取身份见 acquisition.json；无 GPU／模型／benchmark 执行。

初始盘点时点的历史状态：当时尚未下载或通读 Triton 原论文、官方教程或实现。2026-09-20 依根代理安排，暂先进行 1206 独立章审，之后继续本项。下列“已实际完成”与“继续时”是该初始时点的计划与动作，不冒称当时已经完成后来的阅读。

## 已实际完成

- 对 `research` 与 `.references` 做文件名／关键词盘点。搜索命中不视为正文阅读；首次广泛搜索输出截断，未据此登记已读。
- 定位既有 Datawhale `llm-algo-leetcode/03_Triton_Kernels`、`hello-gpu/code/part2-kernels`、CS336 配套及其他模型专用 Triton 代码。它们只用于寻找既有阅读记录，不把教学镜像当成本次官方固定版本研究。
- 已读 PDF 技能完整说明；已查可用的本地文档运行时路径。未安装依赖、导入 Triton／Torch 或执行模型／基准。

## 继续时的固定范围

1. 先读系统课程既有交接与相关阅读记录，继承其范围并避免重做 Datawhale 全面审计。
2. 核对 Triton 2019 原始论文官方入口并阅读全文、图表与附录（是否含附录以获取原件为准）。
3. 优先核定与 PyTorch 2.8 对应的 Triton 3.4 官方标签／提交；完整读向量加法、融合 softmax、矩阵乘三个教程，限定阅读 benchmark/autotune 实现所需函数。
4. 当前版本仅核入口与演进边界，不迁移本书实验版本，不扩为全编译器审计。
5. 提出不执行的 CPU 有限索引／数值参照与真实 GPU Triton 实验设计。明确 warmup、repeat、autotune 会增加实际调用量。

后续上游缓存仅放 `.references/training-systems-triton/`；本次研究记录仅用获授权的 `training-systems-triton-*` 前缀。无 GPU、依赖安装、代码导入、模型、基准或训练执行。

## 后续获取记录

官方 Triton 3.4.0 发布提交为 `c817b9b63d40ead1ed023b7663f5ea14f676f4bc`，发布于 2025-07-30。固定 PyTorch 2.8 commit 的 `triton_version.txt` 为 3.4.0，而 CI pin 是另一提交 `11ec6354315768a85da41032535e3b7b99c5f706`；本项选择发布版本，不能说两份源码完全相同。

截至本次获取，官方 latest 重定向到 3.8.0，2026-08-28，发布提交 `c01b6774b1865984607d89d89d3a10833de92037`。只定点看发布说明中的若干新功能和接口演进，不逐 PR 核验，也不安装或迁移本书版本。

API 元数据请求被 GitHub 403 rate limit 拒绝后，改以官方发布 HTML 的完整 commit 链接固定身份；两个发布 HTML 都已缓存。PDF 下载成功，现有 pdftoppm 渲染成功；pdftotext 命令缺失、fitz 缺失分别如实记录，最终使用现有 bundled pypdf 提取文字，未安装依赖。
