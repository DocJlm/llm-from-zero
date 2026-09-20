# MQA原文阅读：Fast Transformer Decoding

2026-09-20；固定 `1911.02150v1`；PDF9页，SHA `3250947d7be32f1a15531ab3062134edd431b9cf79e669d324ab5cbddd9a2094`。1–9页文字全部读；2/3/4/5/6/8页实际图像检查所有伪代码、复杂度公式和表1–3。无独立附录，参考条目也读完，不把被引论文算已读。

## 页1–3

任务是incremental自回归推理重复读K/V的内存带宽，不是训练矩阵乘法本身不能并行。单查询、MHA、B/T两维batch伪代码逐项读；einsum下标收缩与Q/K/V/O shape明确。P_o[h,d,v]对应每头投影后求和，等价于拼接再一张输出投影。原式省去1/sqrt(dk)，说明可吸收到Q/K线性权重；本书保留明确缩放不照抄省略。

复杂度分析假设m=n、k=v=d/h且n≤d，不能推广为任意长上下文仍无T²项。batch并行内存/计算比O(1/k+1/(bn))，不是总张量字节精确数。本书单列attention core与投影，不借该假设隐藏长度项。

## 页4–6

增量MHA保存[b,h,m,k/v]，每步投影新位置、追加K/V，再读取全前缀。跨n步计算Theta(bnd²)，在该假设下内存访存Theta(bn²d+nd²)；比约n/d+1/b。MQA删的是K/V及其权重头维，不删Q头，改为[b,m,k/v]；比约1/d+n/(dh)+1/b。cache容量减少与实际访存/带宽速度不同。

伪代码原文含明显非可运行处：incremental函数形参x却引用M，输出o/O大小写混用；MQA在m轴使用了错误的expand/concat axis2；文字bhmk=bn²也与列出的维度一般不等。保留来源原文，不复制为本书代码；原创实现以显式shape和scalar oracle核对。正文只需解释正确过程，不堆勘误。

## 页6–9：研究条件与全部表格

- WMT14 EN-DE encoder-decoder，6层，d1024，FF4096，H8/dk=dv128，学习位置、输入输出绑权；211M所有变体通过增FF容量匹配。MQA替换encoder self、decoder self和cross attention，FF变5440。不是完全不动其他部分的等参数局部消融。
- 训练100k步≈20轮，batch128，每例源/目标各256（拼接句子）；训练32核TPUv3约2h。超参数外链写待补，不假装配方全部公布。
- 局部decoder self只看当前+31个历史位置；与MQA可组合，encoder/cross不加此局部限制。
- BillionWord decoder6层d1024/FF8192/H8，192M总参，136k步10轮64k tokens batch；MQA FF9088；约3h/32核TPUv3。WMT dev lnPPL是subword，BillionWord devPPL是word，分母不同。
- 表1原数据：WMT MHA dev lnPPL1.424/BLEU26.7，MQA1.439/26.5；test greedy27.7/27.5，beam4 28.4/28.5。不能仅挑28.5写成全面质量提升。BLEU采用sacrebleu intl，wmt13开发/wmt14测试，beam alpha.6。
- 表2速度另在TPUv2 8核测；batch1024、源/目标128，greedy每步MHA47ms、MQA3.9ms，摊到每生成token约46us/3.8us。表头“training/output token”与正文按32768源目标对除的表达有口径，正文避免将其当统一所有token吞吐。encoder1.7us/1.5us；beam4decoder203us/32us。不是单请求端到端延迟，也不是GPU实测。
- 速度脚注：固定shape导致KV预padding到128（局部32），每步耗时相同；不等于按当前有效长度动态紧凑缓存。恰好支撑本书区分所需历史与实际分配槽位。
- 表3BillionWord MHA29.9/MQA30.2，其他减H/dkv变体30.9–31.2；任务/精度/分词口径不可迁移为现代模型质量保证。
- 结论/参考全读；未读取tensor2tensor/mesh-tensorflow外部源码或下载原模型。903采用共享定义与条件分析，Lab43原创，未报告原作者速度复现。
