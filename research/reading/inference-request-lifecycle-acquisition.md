# 1301 请求生命周期：获取与范围记录

状态：研究已完成，等待根任务接收。下方“最初范围”保留最初盘点口径；最终获取与实读完成情况在末段。此轮不写正式章节或实验实现。

## 固定选择与去重

- Transformers 采用已有 0505、1002 阅读固定的 v4.57.6，commit `753d61104116eefc8ffc977327b441ee0c8d599f`。不升级环境；需要的新文档与源码从该 commit 官方仓库取得。
- PyTorch 沿已有 2.8.0、commit `ba56102387ef21a3b04b357e5b183d48f0afefc7` 资料，限定 `eval` 与禁用 autograd 的语义。
- 全文读取本项目 `research/curriculum-inference.md`、现行 0505 `sampling.md`（1–283）、1002 `chat-templates-and-labels.md`（1–369），以及 `language-generation-handoff.md`、`language-generation-primary.md`、`sft-template-primary-reading.md`、Lab23 README 和原来源清单。它们是已有研究与验证记录，读取这些笔记不等于本轮重新读过其中所有上游资料。
- 已有 `.references/language-generation-primary/` 和 `.references/sft-template-primary/transformers-4.57.6/` 可复用同 commit 字节；将在来源清单区分复用与新获取。

## 最初待实读范围（开始时记录）

1. 聊天模板文档及实际采用的模板渲染入口，明确消息、控制标记、token IDs 的边界。
2. 单路 greedy/sample 生成入口及必要准备函数、停止条件和 `_sample`；不审 beam、辅助生成、分布式引擎或全部 cache 实现。
3. TextStreamer / TextIteratorStreamer 实际函数，说明 token 步与可显示文本块不同，Unicode 字节需要完整解码语境。
4. PyTorch 2.8 已有资料中 mode 与 grad mode 的独立开关，必要时定点读取固定源码。

## 执行预算

本轮新增模型前向、采样、训练、部署、服务、模型权重下载、库安装、Lab 调用均为 0。允许下载固定文本、读取已保存结果、解析文件结构与核 SHA。示例采用明确标注的纸面假设；不生成模型回答或另跑 Lab23 频率试验。实际完成范围见后续 reading 与 handoff，未完成项不能以入口清单代替通读。

## 最终获取情况

1. 复用五份固定 Transformers 缓存，复制到本任务缓存目录保留相同字节：generation utils、stopping criteria、tokenization base、chat template utils、chat templating 文档。由原来源清单继承 tag/commit 关联，不重新宣称完成整仓核验。
2. 从相同官方 raw commit 新取得 streamers.py、tokenization_gpt2.py、llm_tutorial.md。完整读所采用类/函数及必要调用点，边界逐项见 reading；没有安装或导入 Transformers。
3. 新取 RFC3629 原始文本，仅采用并阅读 §3–4 的 UTF-8 位格式和合法字节序列；其余章节未读。
4. 子代理在相同 PyTorch 2.8 commit 新取 module.py 与 grad_mode.py，完整读采用的函数/类；autograd.rst 复用并重读旧范围。主研究者完整接收子代理笔记，不把分工来源冒称自己逐行读过。
5. 最初浏览固定 GitHub tree 失败；另打开官方 v4.57.1 generation utilities 页面仅作入口定位，没有采用该版本或标全文。采用内容全部以本任务保存的 v4.57.6 固定字节为依据。

最终 sources 逐项记录实际范围、获取方式与 SHA。缓存内11个文件；另1份直接复用旧 autograd.rst 不重复复制。没有论文附录或图需要补读；两篇采用的 Transformers 文档所有正文/代码/示例输出已读，但它们所链的外部教程与资源没有因此计成已读。

实际执行仍为0模型/0分词器调用/0采样/0训练/0部署/0服务/0Lab重跑/0新权重；只有文件下载、文本阅读、标准库 JSON/AST/SHA。此前 Lab23 保存结果未改字节。
