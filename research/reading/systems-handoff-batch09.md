# 系统与应用资料：第9批检查点

固定提交延续既有清单；本批70份，累计461条阅读记录、158篇独立正文。第9批内含 llm-universe 20份、start-mllm 50份（其中16篇独立正文，导航7、代码13、样本/配置14）；chapter2正文已在前批阅读。start-mllm当前所有主线、Extra、术语页及13个Python示例已全文读完，图片、外部论文/模型卡尚未计阅读。

## 保存范围

- systems-batch09-universe01.jsonl、systems-batch09-universe02.jsonl
- systems-batch09-mllm01.jsonl、systems-batch09-mllm02.jsonl
- systems-batch09-mllm-code.jsonl、systems-batch09-mllm-config.jsonl
- 获取start-mllm同提交14个样本/环境/依赖文件，更新匹配manifest的sha256；全组2659已获取文件hash通过。

## 需要优先审校

1. llm-universe损失附文梯度漏x²且把更新后的梯度反解为参数；C5 BLEU参考集合层级错误、例子同答案极低分，eval处理模型返回。均有具体行号记录。
2. start-mllm第3章以未公开证据断言GPT-4o/Gemini内部无视觉编码器，并把语义对齐简化为MLP形状投影；模型规格/许可表只计教程已读，原始来源待核。
3. start-mllm LoRA脚本126–142手拼User/Assistant无多模态模板、视觉占位；只mask第一assistant前，后续user仍监督；system转成gpt；sample-007空图路径成为目录后Image.open。未执行上游，当前是静态分析。
4. Agent v2总结消息缺带tool_calls的assistant父消息，却加入tool结果；占位工具把未检索文档说成已检索，固定金额可能污染输出。不能照此称生产版。
5. 所有显存/速度示例保留条件和估算口径；不重复父代理正在核对的Pythia参数案例。

## 后续

继续 llm-universe 完整Notebook，先比较正文镜像而非直接计重复；再读llm-cookbook/self-llm大量教学正文。SGLang主线、all-in-rag正文已在此前批次完成，hello-agents案例与代码仍有大量待读。长图、视觉插图、PDF及外部论文缺口保留在清单，不把文本替代像素检查。

检查：systems-refresh.py成功；461条唯一源路径，2659份源hash通过，无上游执行、无API费用、无站点编辑。本批结果并不代表全部语料完成。
