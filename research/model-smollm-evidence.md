# SmolLM证据矩阵与范围

核查日期2026-09-19。执行者read_foundations。具体阅读路径、版本及状态见 `research/reading/smollm-reading.jsonl`。上游缓存不提交。下载数量不代表阅读数量。

## 固定一手版本

| 代号 | 来源 | 版本 |
|---|---|---|
| S1/S3 | SmolLM/SmolLM3官方博客 | huggingface/blog@e59fe9267cd24ecf0fe431eb7a38ec933789cc38 |
| S2 | SmolLM2论文及附录 | arXiv:2502.02737v1，2025-02-04，24页 |
| PB | Smol Training Playbook | Space@179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9；完整MDX |
| C | SmolLM训练/评测代码 | huggingface/smollm@2d5a30033dce0eaf0fbfd53e51a0182e8e5cd6b7 |
| A | alignment-handbook | fedd1bb5a73d28a6899c3c3f19ac996255a8c31e |
| N | Nanotron smollm3分支 | bc1f5a612e9546ba19512130b13ec94b5f8609d2 |
| T | Transformers模型实现 | v4.53.0，语言模型路径行1–602 |
| H | 模型卡与配置 | 14个核心模型及4个补充分支各自提交见台账与缓存api.json |

## 设计、数据与训练

| 主张 | 一手证据 | 边界 |
|---|---|---|
| SmolLM有135M/360M/1.7B，600B/600B/1T训练量 | S1及三份Base卡 | 报告近似量；固定YAML步数换算略不同 |
| Instruct v0.2重做适合小模型的短对话混合 | 第一代三个Instruct Changelog | 不把v0.1的DPO自动当成v0.2流程 |
| SmolLM2为2T/4T/11T | S2及H | 135M/360M单阶段；1.7B四阶段 |
| FineMath从失败中改进抽取/召回/评分 | S2§2，C数据README | 花括号过滤、公式丢失、阈值选择是不同问题 |
| 数学/代码消融部分从3T检查点继续 | S2§2 | 与从零350B网页消融不同 |
| 1.7B四阶段web/code/math/textbook | S2图2 | 90/10→75/20/5→74/16/10→58/24/14/4，近似阶段 |
| Smol3每四层一层NoPE，16Q/4KV，tied embeddings | H config，T Attention/Model | NoPE仍计算KV；发布配置没有sliding |
| Smol3主要六语言，其他语言有较少训练 | S3、H及PB | 中文出现不证明同等支持；12%是总训练混合的非英语比例 |
| 64k训练，128k YaRN外推 | S3、PB和配置 | PB报告256k下降，不能从配置上限推质量 |
| 中期训练→SFT→APO-zero→合并 | S3、PB及A | 早期博客中期4轮，PB/固定配方5轮；APO24576是最大序列，不是样本数 |
| 发布Smol3没有RL | PB后训练原文 | 后续GRPO曲线不是发布权重成绩 |
| Smol2 16k分支有长短任务取舍 | H e6176739e9ab04f510137531200981d8401263f9 | 15k样本；初始theta100k文字和原1.7B130k配置有差异 |
| 2026 GSM8K专项SFT存在 | H 44034b1b8898ad2ad3c5a7034b5bbde1c0b87c0a | 窄任务分支非新一代；评测512输出/零样例，与主发布不同 |

## 各size与资源算术

| 模型 | 精确参数数 | BF16权重GiB | batch1、8k、BF16 KV MiB |
|---|---:|---:|---:|
| 135M | 134515008 | .250554 | 180 |
| 360M | 361821120 | .673944 | 320 |
| 1.7B | 1711376384 | 3.187687 | 1536 |
| 3B | 3075098624 | 5.727818 | 576 |

参数数从结构推算并与4份Hub safetensors总数独立核对，全部相同。3B的64k/128k普通BF16 KV为4.5/9GiB。权重和KV不等于运行峰值。

训练状态16bytes/param的明确假设：BF16权重2+BF16梯度2+FP32主权重4+Adam m/v各4；若梯度FP32则18bytes/param。两者均不含激活和通信缓冲。不把FP32梯度误写进16byte口径。

1.7B×11T的dense粗估6NT约1.12e23 FLOPs，长序列注意力与重算另计。S2报告1.7B使用256H100。360M卡片64/128H100矛盾，不用于统一资源建议。

S3发布报告384H100×24天，约221184GPUh有效训练。PB研发表437760GPUh包含主run停机、消融、重启，评测另估小于10000GPUh。不同统计边界，不能当同一总成本。

C主训练token batch=3×1×192×4096=2359296；主计划约11.13587712T，32k/64k两段合计约99.09B。TP2/CP4分担计算，不重复乘独立样本数。阶段切换步数换算8.1396T/9.9043T，对应报告概括8T/10T。

## 实验、评测与源码证据

| 观察 | 来源 | 正文处理 |
|---|---|---|
| 教育网页与DCLM优势任务不同 | S2表1/附录图4 | 不写教育分越高越好 |
| 捞针好而HELMET仍有差距 | S2附录图7/表11 | 单项检索不代替全部长文能力 |
| 直接/思考AIME9.3/36.7，IFEval76.7/71.2 | H核心3B卡 | 作者协议；AIME avg@k不同于pass@k |
| GQA/tied消融同时调层数 | PB | 等预算整体方案，不伪称完全单变量 |
| packing改变有效token/update | PB后训练图 | 同时记录token数、更新次数、墙钟 |
| 张量并行重复随机状态导致问题 | PB失败复盘 | 不推广成所有随机状态必须每rank不同 |
| Nanoset/BlendableDataset归一化weights | N相应完整类及TokenizedBytes470–716 | 后者实际调用BlendableDataset |
| alignment weight是每源保留比例 | A src/alignment/data.py | 不等同最终训练百分比 |
| 教育评分512token、冻结BERT主体 | C train_edu_bert.py | 评分的输入范围和标签误差需解释 |
| CF/MCF/free generation协议不同 | S2附录及C tasks.py | 格式、归一化、上限需固定 |
| GSMPlus子集过滤，MixEval换Flow-Judge | C smollm3/tasks.py | 不转写广义数学准确率 |

## 来源差异与未解决项

详细疑点在paper2/blog-config/playbook/cards-code笔记。正文避免误引：135M模型卡误复制显存，MT-Bench小数点，360M JS加载135M，3B Base示例误加载Instruct，多语言表多列，后训练轮数/数据量版本，长上下文theta1.5M/2M，硬件稀疏/稠密FLOP口径，PDF p169延迟单位冲突、p197 MiB/GB混用。没有向上游写入或提交“修正”。

Stack-Edu正文约125B与附录逐语言合计156.81B仍未解决，不擅自给一个精确正确总量。专项GSM8K-SFT的Base23.3%基线不能直接用附带当前评测脚本还原（Base没有chat template），不引用为主发布退化/进步。

## 实际完成及保留边界

SmolLM2论文24页文字含附录全文；7图11表所在14页实际查看。两篇核心博客全文，相关34图查看，巨幅蓝图另记概览与子图范围。Playbook5807行MDX全文、21静态图、官方PDF113图像/整页等价查看；PDF额外参考目录、失败面板与交互非默认状态保留缺口。

14份核心模型卡/config，tokenizer全部字段与精确重复映射，Smol3 chat template全文。11主预训练YAML和9后训练README/YAML，后训练核心脚本/工具、两代评测README/tasks、核心数据说明及教育评分源码。4个补充分支README/config和GSM8K专项训练/评测完整读。Nanoset/BlendableDataset完整；TokenizedBytes仅470–716，Transformers仅1–602。

3个原创CPU代码块运行通过；参数元数据对照、KV比例/预算守恒、输入边界通过，见smollm-validation.json。没有下载模型权重、运行上游训练/推理/GPU评测或复现发布benchmark。

未完整读：其余合成数据管线、原始数据全集与污染日志、依赖库全实现、Nanotron模型及TokenizedBytes前469行、Transformers分类头、模型卡新banner/iframe、Playbook全部外链论文/额外bibliography/交互状态、巨幅图全部最小字。SmolVLM一直不在本批范围。
