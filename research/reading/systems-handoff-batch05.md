# 系统与应用资料第5批检查点

日期：2026-09-19。此批新增60份实际全文记录：25篇独立教程、35份配套源码/配置/Notebook。累计台账207条，独立完整正文100篇。仍未完成负责语料全部阅读。

## 完成范围

- hello-agents 第11章 Agent 强化学习，全文2688行，见 systems-batch05-agents11.jsonl。
- handy-ollama 除既读GPU篇外，C1–C7现有教学主线全文；本批24篇，见 systems-batch05-ollama01–05.jsonl。
- handy-ollama全部现有教学Notebook、Python应用，及直接相关C++/Go/JS/Modelfile/依赖/HTML35份，见 systems-batch05-code01–03.jsonl。
- 补取19份此前扩展名过滤未下载文件，固定commit 8993b28f69a48541bf22d09dda4169fb409294aa，校验Git blob并写SHA-256。2611份已下载文件hash验证无失败。

## 需要进入原创教程审校的发现

1. Agents第11章GRPO的参考策略/旧采样策略、clip、优势归一化与KL解释存在混用；若采用须直接回论文和训练库。快测SFT和GRPO权重未接续、batch2与8个生成配置矛盾；资源、耗时、准确率缺条件。
2. Ollama客户端不等于推理服务；安装、端口访问、模型加载、正确答案是不同检查点。磁盘文件大小、运行内存、KV缓存和并发预算必须分开。
3. 同步均值与并发墙钟/N口径不同，后者是吞吐倒数。Notebook的0.23秒不能说成请求平均延迟。
4. bind_tools/bindTools只让模型提出工具请求；若没有执行与ToolMessage反馈，不能说完成工具调用。Python Notebook问一千万，模型却传入一百万，证明schema正确仍可能选错参数。
5. JSON模式与类型解析不保证事实正确，例子中的美国人口、天空颜色解释均有明显错误。
6. RAG Notebook已经提供具体不忠实反例：R1摘要把与o1相当改成显著超过，SFT全称错写；应以检索原文和模型输出逐句比对，不能沿用生成答案当事实。
7. LlamaIndex RAG Notebook第3格尾随点语法错误却有成功输出，保存输出不能证明现有源码可重跑。Streamlit应用无参数全局cache_resource读取session_state，可能跨用户共享检索索引及聊天记忆；UI清空没有清engine memory。
8. FastAPI同步生成流阻塞async端点，前端全局botMessageDiv使并发响应混流。配套Go go.mod实际锁v0.5.8，应区别于正文go get浮动版本。

## 真实检查范围

只读上游，未执行安装、模型、联网API、上传、删除、部署或训练。Notebook文字、代码与文字输出逐格读；图片像素未读。Python API Notebook两格约17万字符原始Embedding浮点数组只检查响应结构及首尾，不逐值语义阅读；已明确记在read_scope。一次过长输出截断后重新逐格补读全部教学文字、源码和show模板许可输出，未把截断内容默认为已读。

图片、PDF原文、模型权重、上游外链和工具真实运行仍不计已核验。CPU/GPU数值均视为上游有待回源的历史条件，不是当前硬件保证。

## 接续

继续hello-agents第12–16章中文主线及对应代码，然后llm-deploy、llm-universe、自部署教程与多模态资料。systems-queue.jsonl保留未读/部分阅读/二进制缺口；第三批误选的英文第6章仍仅部分阅读，不算独立通读。
