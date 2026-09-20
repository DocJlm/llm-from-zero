# 第六编 601—602 原始资料核查

核查日：2026-09-19。本记录服务序列状态、单头注意力、因果信息流；并不把原论文机器翻译配置当作本书小语言模型的训练配方。

## 固定来源和实际阅读范围

| 来源 | 固定版本 | 实际范围 |
|---|---|---|
| Attention Is All You Need | arXiv:1706.03762v1，2017-06-12 | 15/15物理页文字，15/15渲染页图；正文、参考文献列表、表1—4、图1—5全部读完。文献列表中的36篇论文不计作已读原文。 |
| nanoGPT model.py | 3adf61e154c3fe3fca428ad6bc3818b27a3b8291 | 第1—90行；核心 CausalSelfAttention 类完整，包括初始化、SDPA和手写分支、输出投影。后续GPT训练/生成未在本批重读。 |
| PyTorch RNN | 2.8版本文档 | 主体定义、递推公式、完整示意forward、参数/形状/权重/初始化/设备注意事项和末尾示例。页面导航及外链不计教学正文；未追内部C++实现。 |
| PyTorch scaled_dot_product_attention | 2.8版本文档 | 主体公式伪代码、mask/scale/dropout、形状、后端、数值与GQA限制、示例均读；内部融合内核源码未读。 |

各下载SHA、日期及缓存路径在 `research/manifests/attention-*.json`。原始下载manifest中的 acquired_not_read 是获取时状态；实际完成状态由本记录及 `attention-source-records.jsonl` 提供，二者不混用。

## 按页记录原文证据

1. p1：模型针对序列转换；摘要WMT14 En-De28.4/En-Fr41.0属于作者翻译实验，不能写成教学实验效果。2017提出Transformer，不代表2017才出现注意力。
2. p2：RNN沿位置递推造成样本内部顺序依赖；批处理样本仍可并行。既有注意力可与递归模型共用；Transformer移除递归主干。训练样本内并行与逐token生成有先后依赖是两件事。
3. p3：图1为encoder-decoder。六层、postnorm、512表示宽度；输入输出嵌入与位置相加。解码器使用右移输出与因果mask两项条件。式1 QK转置除根号dk，softmax后乘V。
4. p4：图2清楚展示分数→缩放→mask→softmax→V；Q/K/V线性变换宽度说明。注意v1多头公式漏写输出W^O，图中有Linear；不要把后来版本公式当成v1逐字内容。缩放理由描述softmax饱和，没有后版熟悉的独立同分布方差脚注。本书方差推导标为教学推导。
5. p5：decoder允许读到自身输入位置、禁止未来位置；illegal softmax输入置负无穷。FFN逐位置同参数、不同层不同参数，正文说内部宽度2048。位置编码是给无递归/卷积结构提供位置信息，不等于因果mask。词表softmax和注意力位置softmax输出对象不同。
6. p6：表1将注意力混合 O(n²d)、RNN O(nd²)、顺序依赖和最长路径分开；不是含投影/FFN的全层实际耗时证明。注意力O(1)路径指两位置连接所需层数，不是计算量O(1)。作者称注意力图可解释结构，仍是观察不是因果干预。En-De450万句对、约37000共享BPE词表。
7. p7：En-Fr3600万句对/32000wordpiece；batch约25000源token和25000目标token。base100k步/12小时，big300k步/3.5天，8P100；学习率warmup4000；label smoothing0.1会损害PPL但改善任务BLEU，适合回应506指标与任务不等价。attention dropout对parsing有益，不能说所有实验都统一同一dropout配方。
8. p8：表2翻译测试；作者FLOPs为时长×卡数×估计持续吞吐，非完整算子实测。base最后5checkpoint平均、big20、beam4/length penalty0.6；表3消融是dev newstest2013且不平均checkpoint，不能与表2直接拼比。单头下降0.9BLEU来自这一设置。
9. p9：表3参数/宽度/头数/正则消融和表4parsing完整看图核列。重要原文内部冲突：表3base d_ff写1024，正文p5写2048，且C行1024对应53M、base65M，本批不替作者私自订正。per-wordpiece PPL明确不可比per-word。parsing WSJ only91.3、semi-supervised92.7，generative RNNG93.3条件不同。
10. p10：结论和参考文献1—14，作者将减少生成顺序依赖列未来工作；不能说Transformer天然可一次无条件生成整句。Bahdanau2014、LSTM1997等仅确认引用入口。
11. p11：参考15—33包含Luong attention、BPE、MoE、seq2seq、dropout与label smoothing来源，未把引用列表当相关论文已读。
12. p12：参考34—36，PDF排版大间隙不是缺页。
13. p13：图3 encoder第5层making到远处more/difficult，多个颜色为不同头，只显示making对应连线；示例中双向读取来自encoder，不能拿这张图说明语言模型因果mask。
14. p14：图4上部head5完整连线、下部its对应head5/6，两头分别强连Law/application。显示相关模式，不是已经干预证明代词消解机制。
15. p15：图5两个encoder第5层头的全句连线，绿色与红色图呈不同局部/结构模式；不从颜色拟定普遍“语法头”标签。本书单头小矩阵用原创数据，不搬原句或图。

## 源码对应与教学设计

nanoGPT把一次Linear的3C输出split为q/k/v，再reshape到B,H,T,D。手写支路 `q @ k.transpose(-2,-1)`、缩放、masked_fill(-inf)、softmax最后维、dropout、`att @ v`；之后重新拼头并做c_proj。601/602将B=1、H=1、无dropout、无输出投影，单独展示信息混合，不能宣称已实现完整CausalSelfAttention类。类变量flash只由SDPA函数存在判定，文档确认真实后端由运行条件决定，不能据变量名说CPU实验运行了FlashAttention。

SDPA bool mask True为允许参与；有些其他API语义不同，正文只解释本实验自己的allowed。本实验只做方形自注意力，不将上三角约定推广到带缓存的非方形query/key。dropout_p由调用者传入，eval本身不会自动清零该函数参数。

RNN文档权重存成输出×输入，因此公式写W转置；本书使用行向量乘输入×输出矩阵以衔接已有矩阵章。单层时把两个bias合并为b；不是更改递归算法。正文h_t是同一层上个时刻的h，不照搬网页“previous layer at time t-1”容易混淆的措辞。

原创实验规划：同末词不同前缀bigram输出相同；小RNN状态真实递推；矩阵手算attention；未来输入扰动与前缀一致性；输入预混未来导致mask仍泄漏；未错位标签导致复制捷径；前缀重排测试仅限这一无位置单层的末位置输出，不声称所有深层因果网络都置换不变。

## 已知边界

没有运行上游代码、翻译训练或GPU内核；没有下载权重。纸面消融只说明作者设置。601/602只需解释稠密单头机制，其后位置、多头、残差、归一化和完整训练由其他章节衔接。
