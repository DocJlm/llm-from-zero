# 第25批研究检查点

完成20份：14篇独立正文、4份完整Notebook、2份配套源码。累计870条记录、306篇完整独立正文。2735个已下载来源SHA256复核通过，未执行任何上游模型/安装/训练/部署命令。

固定self-llm提交：e0fe14a35123f5cab6d32cb9e716b571bf0994cf。逐篇记录在systems-batch25-self01至05.jsonl。

本批覆盖DeepSeek初代QLoRA/MoE、Coder-V2部署和LoRA、R1蒸馏部署、V4-Flash三路线与配套训练/推理源码、早期DeepSeek-Coder Colab训练和WebDemo。

值得写入教材的观察：
- NF4权重存储、FP16计算、双重量化和加载/训练峰值必须分开。QLoRA正文batch8×acc2、7类target，而Notebookbatch1×acc1、4类attention target，不能共用6GB结论。
- Coder-V2 Notebook144918528可训练参数能由27层MLA和26层64专家MLP的LoRA形状还原；此为静态算术，不是本次模型加载实测。
- R1部署正则要求开闭think标签，模板若已prefill开标签则切掉输入后无法解析。此处保留条件性疑点，尚未固定tokenizer版本证实。vLLM总上下文2048与请求8192新token矛盾。
- V4资料正面区分BF16训练/混合量化部署、grouped linear target限制、固定预览分支与正式版。全部版本和硬件数据仅上游陈述，模型官方encoding/配置/后端需后续一手审校。SGLang文章仍有两处待补截图说明。
- 工具调用示例仅打印参数，没有执行工具和回传；推测解码接受率与前缀命中证明机制参与，不单独证明吞吐收益。缓存对照应区分热启动并多轮采样。
- 初代DeepSeek-Coder微调Notebook最终退出码-9，没有训练step；保留完整失败证据，不能称训练成功，也不能仅凭-9断言GPU OOM。样本中存在题意矛盾/程序边界错误，适合说明数据验证的重要性。

未完成：R1-0528 GRPO正文和Notebook、hello-gpu配套源码、各仓其余队列及图像/PDF。继续第26批，先R1 GRPO后剩余小模型部署/Notebook。队列2145条为路径级待处理，含代码/重复/非正文候选，不能当独立教程数量。
