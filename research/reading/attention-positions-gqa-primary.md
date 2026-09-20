# GQA原文阅读

2026-09-20；固定 `2305.13245v3`（2023-12-23）。PDF7页，SHA `ba9094fe73db9bf515d47ae8b2d502fee9d8a6c7b1327e197ddb160f4c63b94a`。全部1–7页文字、参考、附录A实际读完；图1–6与表1实际看1–4页PNG，二维布局与坐标以图核对。不是外部T5/Flaxformer训练源码通读。

## 页1–2：转换和分组

两步方法：MHA权重K/V按组mean pool得到MQA/GQA初始化，然后沿原预训练配方再训alpha比例步数。不是均值投影天然无损。图1输出维保持每头dk，平均沿原头轴；Q和输出头不合并。图2保留H查询，G组各一个K/V。GQA1=MQA、GQAH=MHA；总Q数与组数不可颠倒。

研究采用T5.1.1 encoder-decoder，GQA/MQA只改decoder self/cross，不改encoder self；理由是encoder并行计算下KV带宽不是同样瓶颈。较大模型head数更多，MQA容量削减也更激进；多分片单KV可能被重复保存，GQA与分片数匹配的优点有具体系统前提。

公开T5.1.1 Large/XXL检查点，Adafactor与原T5超参/调度；5%预训练约600 TPUv3 chip-days，不是只需免费转一次权重。此数非现代任意模型的固定成本。

## 页3–4：评价、速度、消融

- 数据：CNN/DailyMail、arXiv/PubMed、MediaSum、MultiNews摘要，WMT14 EN-DE，TriviaQA；不是通用所有中文应用评价。
- 下游微调LR.001、batch128/dropout.1，CNN/WMT输入512输出256；其余摘要2048/512；Trivia2048/32；训至收敛并用dev最优选checkpoint，greedy输出。表1各任务均是这种适配之后的评价，不是所有模型纯零样本。
- 时间：8 TPUv4、每chip最大能装batch至32，逐型号独立优化parallelism；report time per sample per chip经xprof，不是相同batch/并行的纯内核对照。表1time单位s，图3横轴标签ms但数值相同；正文若用绝对速度以表/协议注明，不擅改图。不能把某时间比当普遍GQA倍速。
- 表1 MHA-Large .37s/平均46.0，MHA-XXL1.51/47.2，5%uptrain MQA-XXL.24/46.6，GQA8-XXL.28/47.1。平均混R1/BLEU/F1，不是总体accuracy。GQA的PubMed47.7>47.5、MultiNews47.2>46.9，但其他有降，不写处处更好。
- 图4在T5-Large、alpha.05、三任务子集比较Mean/First/Random；Mean约55.56，First55.45，Random55.24，横轴裁到54.4，不能看条长当绝对差大。末位仅图读不作精确表格转录。
- 图5XXL子集，alpha0/.05/.1，GQA转换后已有较好性能；MQA0较差，两者5%收益，10%收益趋缓，不表示随便平均后已有原质量。
- 图6XXL输入2048输出512，组1/4/8/16/32/64，1→8速度代价较小，接近MHA增幅大；选8是该模型/系统取舍，不是GQA永远8组。

## 页5–7：限制、引用与稳定性

限制：ROUGE不能覆盖摘要质量；没有资源训练同量XXL GQA从头基线，所以不知uptrain vs从头相对性能；只评encoder-decoder，decoder-only可能更有优势是作者期待，不是本文已测事实。

参考条目全部读，不计这些被引论文全读。附录A：作者多次从头训MQA T5-Large发生预训练loss spikes和长输入微调立即发散；uptrainedMQA仍方差较高，对不稳定任务报告3次微调均值；GQA看起来稳定，未调查根因。因此不能说GQA已理论证明避免不稳定，也不能把3次微调误记所有型号完整预训练3seed。

本书903采用条件结构与“转换+再训练”证据；自行构造K头均值前后不相同的两位置例子，并给组内K/V原本相同的严格等价检查。两种检查都不冒充上述质量研究复现。
