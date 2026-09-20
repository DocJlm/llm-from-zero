# Systems reading checkpoint 37

新增20条：17篇独立全文、1份29单元Notebook、2张实际像素审读图。累计1110条记录/409篇独立全文；2753下载文件哈希全过。队列1910（P1=221/P2=1180/P3=509），未完成全部研究。

文件：systems-batch37-self01..03.jsonl。

范围：Hunyuan-A13B-Instruct全部5篇正文+LoRA NB+两架构图；Hunyuan3D-2四篇正文；InternLM六篇正文；InternLM2 FastAPI与LangChain前两篇。

关键发现：
- 混元架构两图实际阅读：图一64专家激活8，图二CSDN截图16/1，正文混用；NB module tree支持64专家，但topk和模型版本仍待原配置固定。04混元并发测试实为Qwen3-8B iQuiz整段教程，没有混元吞吐数据。
- 混元LoRA NB chat_template打印startoftext/extra4/extra0/eos，训练imstart/imend+pad，正文又打印第三种模板；作者233步TrainOutput不证明roleplay，最终无角色system的英文身份仍HunYuan。微调图与SwanLab线上未阅。
- vLLM生成快排解释有原list是否修改、空间复杂度和随机pivot替换错误；天气工具明确模拟，结论却说准确天气。SGLang curl沿用SDK extra_body嵌套需核实际schema；模板开关和推理parser不是同一能力。
- Hunyuan3D先RGBA再ifRGB使去背景分支不执行；所谓多视图纹理仅shape多视图、paint仍front。标准/Turbo命令完全一样。时间显存均作者报告，硬件与峰值口径未齐。
- InternLM老教程的可借鉴点是明确文件/终端/状态传递；Lagent与XComposer固定commit checkout放在cd前，命令目录有误。工具解释器未读其实际固定源码，不假设隔离。RAG类缺torch import、单片段缩进后整合修正、LLM.py大小写、UI历史未传chain、clear_history方法缺证、返回sources但不展示。

没有运行上游、安装包、云GPU或服务。本批只有两个固定blob图片下载，实际使用view_image读全图，已更新清单及文章scope。后续接InternLM2剩余Web/Xtuner、InternLM3主线，再剩余模型与配套源码。图/GIF与外部framework固定源码缺口保留。
