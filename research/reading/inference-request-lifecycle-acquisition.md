# 1301 请求生命周期：获取与范围记录

状态：进行中；本文件先记录研究边界，下载与实读状态分别登记。此轮不写正式章节或实验实现。

## 固定选择与去重

- Transformers 采用已有 0505、1002 阅读固定的 v4.57.6，commit `753d61104116eefc8ffc977327b441ee0c8d599f`。不升级环境；需要的新文档与源码从该 commit 官方仓库取得。
- PyTorch 沿已有 2.8.0、commit `ba56102387ef21a3b04b357e5b183d48f0afefc7` 资料，限定 `eval` 与禁用 autograd 的语义。
- 全文读取本项目 `research/curriculum-inference.md`、现行 0505 `sampling.md`（1–283）、1002 `chat-templates-and-labels.md`（1–369），以及 `language-generation-handoff.md`、`language-generation-primary.md`、`sft-template-primary-reading.md`、Lab23 README 和原来源清单。它们是已有研究与验证记录，读取这些笔记不等于本轮重新读过其中所有上游资料。
- 已有 `.references/language-generation-primary/` 和 `.references/sft-template-primary/transformers-4.57.6/` 可复用同 commit 字节；将在来源清单区分复用与新获取。

## 本轮待实读范围

1. 聊天模板文档及实际采用的模板渲染入口，明确消息、控制标记、token IDs 的边界。
2. 单路 greedy/sample 生成入口及必要准备函数、停止条件和 `_sample`；不审 beam、辅助生成、分布式引擎或全部 cache 实现。
3. TextStreamer / TextIteratorStreamer 实际函数，说明 token 步与可显示文本块不同，Unicode 字节需要完整解码语境。
4. PyTorch 2.8 已有资料中 mode 与 grad mode 的独立开关，必要时定点读取固定源码。

## 执行预算

本轮新增模型前向、采样、训练、部署、服务、模型权重下载、库安装、Lab 调用均为 0。允许下载固定文本、读取已保存结果、解析文件结构与核 SHA。示例采用明确标注的纸面假设；不生成模型回答或另跑 Lab23 频率试验。实际完成范围见后续 reading 与 handoff，未完成项不能以入口清单代替通读。
