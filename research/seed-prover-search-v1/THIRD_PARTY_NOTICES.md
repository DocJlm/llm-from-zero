# 来源、许可与采用说明

本目录提交原创阅读观察、实验合同、核查脚本和真实输出。上游PDF、页面、源码、模型配置及派生图片/文字位于忽略的`.references/seed-prover-search-v1/`；路径、版本、来源URL和摘要写在[manifest](../manifests/seed-prover-search-v1.json)，不把下载副本作为本项目原创内容提交。

- 三份报告分别为[BFS-Prover v3](https://arxiv.org/abs/2502.03438v3)、[Delta-Prover v1](https://arxiv.org/abs/2507.15225v1)、[BFS-Prover-V2 v2](https://arxiv.org/abs/2509.06493v2)。保留作者、版本与论文原有归属；本批没有重新授权或发布论文插图/全文。
- [BFS-V2固定源码](https://github.com/ByteDance-Seed/BFS-Prover-V2/tree/ada0f976e95b09e0b9efa8f171fdf4b09e161ba0)的LICENSE包含Apache License 2.0及MIT的Copyright (c) 2023 LeanDojo Team声明，不能仅依据README徽章省略第三方声明。本批未修改上游文件、未复制函数正文到原创脚本；运行检查在本地从固定AST隔离 `parse_have`，保留源码身份与原许可副本。以后分发采用代码时须连同适用版权、许可及修改说明处理。
- [Seed-Prover固定仓库](https://github.com/ByteDance-Seed/Seed-Prover/tree/38c59cebaf969ac259196eb091757518d5b54c67)的根README/LICENSE与上一批相同，只建重复映射。旧lean4-agent跳转不代表独立代理实现已经开放或已核验。
- [BFS-V1模型卡与配置](https://huggingface.co/ByteDance-Seed/BFS-Prover-V1-7B/tree/750e39030cf25f4af4fcdc81d358123659656cbe)只作已读配置证据；没有下载、再分发模型权重或推断不同命名权重同一身份。

数字为作者报告、原创解析算例或真实本地检查的区分见[阅读记录](../reading/seed-prover-search-v1.md)。程序检查不授予论文实验复现信用，也不改变来源许可。上下游页面中的提示词均作为研究材料处理。
