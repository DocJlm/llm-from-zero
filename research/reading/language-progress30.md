# 第30批：推理与世界模型英文对照

新增2篇完整正文及内嵌代码：104589+126539=231128字符；language-batch30a/b.jsonl。DIY英文长篇已全部实际读完。文字/公式/表格/练习读取；约37个图片/动画路径仅图注和正文解读，未视读图像或访问其外链报告。没有运行代码。

累计1553唯一ledger路径：907 full_text_read、375 duplicate、270 non_tutorial、1 partial。DIY剩4PDF（assignment1、systems英文/中文、alignment README），加base PDF partial，共5个PDF路径；媒体和外链范围仍单列，不能据正文清单称全部材料已核。

主要发现：
- GQA投影FLOPs错误、MLP流量漏中间read、AI简化条件错把BT写B，GQA core的prefill/decode极限被误写MHA公式。
- KV NumPy例没prefill全prefix、attentioncontext未用于logits，输出是手设bigram且argmax，却解释随机采样。
- speculative缺接受概率/拒绝后residual重采样；cascade宣称大模型保证质量不成立；DeepSeekMTP漏移位tokenembedding。
- LeCun观点篇以单失败例/限定鲁棒性实验推架构不可能、VLA失败、安全必不可修，证据强度越界。Gaussian正则、可识别定理、规划安全均需假设，有限penalty不等于硬约束。
- 世界模型/JEPAs/representationcollapse与历史路线可用于本书独立课程，原教程目录与内容不作为本书模板。已接收用户最新要求：easy-vibe只借鉴说人话表达，不模仿内容。

接续PDF真正全文和视觉阅读，再base长PDF及媒体。固定提交未变；无站点编辑、公开发布和付费运算。
