# 本批来源、许可与改写

所有博客原文、模型快照、框架源码和图像均存于忽略的.references/glm53-primary-v1。正式仓库只保存来源清单、实际阅读台账、本项目原创讲解/检查脚本、真实计算结果、有限README差异，以及对应许可文本。

- Z.AI的GLM-5.3及BF16采用独立GLM-5.3 License，原文见source-licenses/glm53.txt；Flash及BF16采用MIT，见source-licenses/glm53-flash-mit.txt。具体HF revision在manifests/glm53-primary-v1.json。README差异文件用于记录两个发布变体的标题/空行区别，正文版权仍归原作者；本项目没有修改上游发布物。
- Hugging Face Transformers采用Apache-2.0，见source-licenses/transformers-apache2.txt，固定版本360d22e2d1183af882ad437bfc74ce3337065f5d。check-cpu-scopes.py从本地固定快照提取Indexer类执行，仅用于有界验证；本仓库未复制其完整实现，不提供该框架的部署认证。
- 两篇Z.AI发布网页只作为引用与研究材料，不推定网页图片可按模型MIT再分发。11张浏览器图像留忽略目录，不嵌入公开正文。
- model-candidate.md和experiment-design.md为本项目原创解释/实验设计；未执行的训练、多GPU和完整模型部署均明确保留为设计或待核项。配置元素数换算是元数据推算，不是假造的运行显存测量。
