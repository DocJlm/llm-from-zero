# 早期GPT发布博客：可见正文阅读与待补嵌入内容

2026-09-19，root。本记录限定web正文提取所实际返回内容，不把网页显示Loading的交互样例算作已读。两篇关联原论文已分别通读，见gpt-2018-primary.md、gpt-2-2019-primary.md；论文附录样例不自动替代网页内的所有样例。

## GPT2018

来源：[Improving language understanding with unsupervised learning](https://openai.com/index/language-unsupervised/)，2018-06-11。可见正文、结果表、Why unsupervised、Drawbacks、Future、Compute全部已读；Appendix Dataset examples和页首图的加载内容没有返回，仍待浏览器或原资源核实。状态partial。

具体观察：博客明确承接早前半监督LSTM、ULMFiT、ELMo，不将预训练说成新发明；主要任务结果有RTE、MRPC、SST2未超过此前成绩。预训练和按任务微调的两阶段表达适合历史章，但无需沿用原文宣传语。37-layer（12block）的计数口径不能和现代通常以block称层混用。博客写8GPU×30天、约5GB文字，Compute代码按12TFLOPS/GPU×.33利用率给.96 pfs-days；硬件文本显示P600，与常见型号名称不一致，未经另源核实不自行补成特定型号或给当前货币成本。作者承认纯文本信息不完整、偏差与分布外脆弱；微调快不等于从零预训练便宜。

## GPT2

来源：[Better language models and their implications](https://openai.com/index/better-language-models/)，2019-02-14，页面含2019年5月中期更新。可见主文、结果表、发布策略/阶段发布/输出集/脚注A–C、作者与致谢已读；Samples和Zero-shot处两个动态演示仍显示Loading，未读到其完整内容。状态partial。

具体观察：博客强调生成条件跟随与任务迁移，但明确多项下游还远落后专门系统；列出的漂亮样例由人挑选，脚注承认这一点。文中熟悉话题约一半能有合理输出是经验描述，未在此给标准化成功判定/完整样本，不能当跨任务准确率。正文初始“不发布大权重”和5月“发345M”是当时阶段状态，与11月完整发布要按日期区分。345M/117M等旧名称后来在官方仓库README承认计数错误，见原始代码核查，不作为额外模型版本。输出数据集约每模型/超参组合25万例是另一资源入口，本次没有读取那份数据。所有发布策略段只记录历史研究背景，不扩成与大模型入门无关的政策专题。

剩余：动态样例、2019年8月/11月跟进文章以及需要引用的计算硬件出处；补齐前不将两网页标为完整通读。
