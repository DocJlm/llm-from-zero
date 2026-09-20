# LoRA / QLoRA 原始研究的 root 复核

2026-09-20。已全文读作者两篇论文笔记、代码笔记、教学设计、交接、143行原创probe及已保存validation。此前只读交接的状态记录保留，本记录补后续实际范围。

原文的52页全文由read_foundations完成；root本轮不是重新全文阅读。实际回读LoRA v2物理p4全文TXT、看p24原图；QLoRA v1物理p5全文TXT、看p26原图。p4确实将增量而非底座参数化为BA，A Gaussian/B0、alpha/r；p24的相似度等式与其自身定义不一致应按明确定义推导。QLoRA p26图注明batch1/length512/checkpointing，且输入梯度估算不含attention，不能当通用峰值；p5的4bit存储与BF16计算、DQ块64/256分开。

实际抽核固定源码：microsoft/LoRA loralib/layers.py 91–153，确认A Kaiming/B0、冻结weight仍走base前向、adapter输入dropout、eval合并/train减回；bnb0.40.0 functional.py 570–627与825–847，确认DQ减scale均值后调用默认dynamic码本的quantize_blockwise；qlora.py 410–428与793–805，确认trainable_params除2的打印口径及adapter恢复不恢复优化器/调度器的注释与trainer调用。仅这些精确范围，没有导入上游实现。

probe中的22坐标中心差分调用独立扰动后的Torch前向；其标准库显式解析梯度提供另一条参考。不能误写成22次标准库前向差分。NF4采用明确nearest-code教学规则，尾项/全零有约定，未实现DQ动态量化器或分页性能。无需重跑已经通过且未改的probe。

原始资料可支撑1004/1005与Lab53设计，重点是先让读者数清两个支路、梯度、merge条件、量化码与scale，不把旧脚本打印值或库默认行为泛化为今日所有版本。作者的论文页数、源码范围与root复核分开保留；尚无正式LoRA/QLoRA课程、Lab53或网站验收。
