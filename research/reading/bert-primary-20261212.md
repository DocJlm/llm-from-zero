# BERT 原论文里的位置、分母与候选

本次使用 ACL Anthology 的 NAACL 2019 版 N19-1423，物理页 1–16 对应刊物页 4171–4186。重点读第 3 节的结构与输入、第 3.1 节两个预训练任务、第 4.2 和 4.3 节问答、第 5.1 节消融与附录 C.2；渲染对照物理第 3、5、7、8、16 页中的图 1–2 与表 2、3、5、8。其他段落及参考文献未登记为全文精读。[论文](https://aclanthology.org/N19-1423/) · [固定文件摘要和范围](../manifests/leedl-hw7-original-20261212.json)

- 图 1 的左侧共享编码器通过被选中的词元位置与首位状态接两类任务头。右侧按任务分别微调；复用同一初始化不等于几个下游任务共同更新一份参数。图 2 把三个相同宽度的向量相加，第二段的段号变化，位置编号继续。
- 第 4.2 节的抽取分数为起点向量和终点向量各自点积之和，只对有序区间取最大。表 2 把开发集与测试集、EM 与 F1、单模型与七模型集成，以及是否先用 TriviaQA 分开。93.2 属于用 TriviaQA 的 Large 集成测试 F1，Base 单模型测试列留空。
- 第 4.3 节在含无答案问题的任务中使用空跨度分数与开发集阈值。表 5 的 No NSP 与 LTR & No NSP 不是同一项改动。前者开发集 SQuAD F1 为 87.9，后者为 77.8，完整 Base 行为 88.5。表 8 另区分预测位置上的替换方式及下游使用方式。
- 在作者固定代码中核读问答窗口、正文位置映射、最大上下文、问答头和高分端点过滤。每个窗口最大正文长度扣除三枚特殊词元与实际问题长度；覆盖到段尾就结束。候选要求起止能映射回原文，起点属于该位置的最大上下文窗口，结束不早于开始，长度在上限内。课程 Notebook 的遍历与解码另按其实际代码检查。未运行原 TensorFlow 训练。[切窗](https://github.com/google-research/bert/blob/eedf5716ce1268e56f0a50264a88cafad334ac61/run_squad.py#L345-L389) · [端点过滤](https://github.com/google-research/bert/blob/eedf5716ce1268e56f0a50264a88cafad334ac61/run_squad.py#L780-L815)
- 固定中文模型卡、词表与配置用于核词元与 512 个位置的约定。没有用英文论文的词表尺寸代替中文配置，也未获取中文权重。作者软件仓库附 Apache 2.0；此项许可与论文、课程讲义和问答数据的权利归属分别记录。读者包中的卡片、分数、权重、程序及网页图示来自本书。[中文配置](https://huggingface.co/google-bert/bert-base-chinese/blob/8f23c25b06e129b6c986331a13d8d025a92cf0ea/config.json) · [作者仓库许可](https://github.com/google-research/bert/blob/eedf5716ce1268e56f0a50264a88cafad334ac61/LICENSE)

[课程原验证集的逐题检查](leedl-hw7-windows-20261212.md)和[原创取件卡结果](../first-edition-review/answer-windows-models.json)作为两类独立证据。前者给出正确位置以后检查窗口与字符串。后者运行了从随机权重开始训练的小编码器。均没有复现 BERT 论文的 SQuAD 成绩。
