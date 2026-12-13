# 写了四个投影名，为什么找到了 255 处？

2026-12-14。回查 [self-llm 的 DeepSeek-V4-Flash 固定版本](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/DeepSeek-V4-Flash)。保留[此前三课和两个脚本的文字记录](systems-batch25-self04.jsonl)，这次逐幅核对 25 幅图和引图位置，并按固定版本的索引、源码和图上计数重算。未安装推理服务或加载权重。

## 只算主注意力，差额藏在哪里

微调课第 255–268 行选 q_a_proj、q_b_proj、kv_proj、o_b_proj，秩为 16，写出的可训练参数为 46,149,632。如果每个名字在 43 层各出现一次，只有 172 处。先用[低秩更新课](../../docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md)的算法算一个位置。输入宽 4096，输出宽 1024，两张新表共需 4096 × 16 + 16 × 1024 = 81,920 个参数。

为什么不能就此乘层数？[PEFT 0.19.1 的目标选择](https://github.com/huggingface/peft/blob/v0.19.1/src/peft/tuners/tuners_utils.py#L1804-L1844)还会按带点的名称后缀匹配。比如压缩器里的 kv_proj 也符合条件。对照[同版本线性层的两张表](https://github.com/huggingface/peft/blob/v0.19.1/src/peft/tuners/lora/layer.py#L197-L215)，按教程的无偏置设置，每一处都要算 16 ×（输入宽 + 输出宽）。alpha 为 32，影响缩放，不会把表加倍。

[训练配置](https://huggingface.co/RedHatAI/DeepSeek-V4-Flash-BF16/blob/832511399e798aa5b01f07f5002a1dd43447ea67/config.json)中，43 层的压缩比依次包含 2 个 0、21 个 4 和 20 个 128。核对 Transformers 5.12.1 的[配置转换](https://github.com/huggingface/transformers/blob/v5.12.1/src/transformers/models/deepseek_v4/configuration_deepseek_v4.py#L248-L276)、[注意力构造](https://github.com/huggingface/transformers/blob/v5.12.1/src/transformers/models/deepseek_v4/modeling_deepseek_v4.py#L748-L799)与[权重改名](https://github.com/huggingface/transformers/blob/v5.12.1/src/transformers/conversion_mapping.py#L329-L408)。压缩比 4 的层有索引器，128 的层没有这个索引器。最前两层都没有压缩器。

| 位置 | 原始权重末段 | 宽度 | 数量 | 新增参数 |
| --- | --- | ---: | ---: | ---: |
| 主注意力 | wq_a | 4096 → 1024 | 43 | 3,522,560 |
| 主注意力 | wq_b | 1024 → 32768 | 43 | 23,248,896 |
| 主注意力 | wkv | 4096 → 512 | 43 | 3,170,304 |
| 主注意力 | wo_b | 8192 → 4096 | 43 | 8,454,144 |
| 压缩比 128 | compressor.wkv | 4096 → 512 | 20 | 1,474,560 |
| 压缩比 4 | compressor.wkv | 4096 → 1024 | 21 | 1,720,320 |
| 索引器内部压缩 | indexer.compressor.wkv | 4096 → 256 | 21 | 1,462,272 |
| 索引器查询 | indexer.wq_b | 1024 → 8192 | 21 | 3,096,576 |

可以从源码分别定位[压缩比 128 的投影](https://github.com/huggingface/transformers/blob/v5.12.1/src/transformers/models/deepseek_v4/modeling_deepseek_v4.py#L384-L390)、[压缩比 4 的投影](https://github.com/huggingface/transformers/blob/v5.12.1/src/transformers/models/deepseek_v4/modeling_deepseek_v4.py#L615-L621)和[索引器的两处投影](https://github.com/huggingface/transformers/blob/v5.12.1/src/transformers/models/deepseek_v4/modeling_deepseek_v4.py#L496-L503)。主注意力合计 38,395,904，另外 83 处增加 7,753,728，正好得到教程数字。计算范围是[主模型构造的 43 个解码层](https://github.com/huggingface/transformers/blob/v5.12.1/src/transformers/models/deepseek_v4/modeling_deepseek_v4.py#L1265-L1278)，不将索引里独立的 mtp 条目算成第 44 层。

再反查两个固定索引，按这八组列出的原始路径集合逐个比对，均恰好对应 255 项。结果支持这份参数预算。脚本缺省训练用 BF16 版，推理换到另一版权重。同名路径无法证明适配器已成功加载，更不能保证量化前后回答一致。

| 索引 | 键数 | 指向的不同文件数 | 索引的 total_size |
| --- | ---: | ---: | ---: |
| [RedHatAI BF16](https://huggingface.co/RedHatAI/DeepSeek-V4-Flash-BF16/blob/832511399e798aa5b01f07f5002a1dd43447ea67/model.safetensors.index.json) | 35,798 | 14 | 572,347,516,360 字节，约 533.04 GiB |
| [DeepSeek 原版](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash/blob/60d8d70770c6776ff598c94bb586a859a38244f1/model.safetensors.index.json) | 69,187 | 46 | 159,609,485,896 字节，约 148.65 GiB |

BF16 索引还指向单独的 model_mtp.safetensors，故有 13 个带序号的分片和另一个文件。图 245 的 46 和 149G 与第二行量级相合。目录占用、索引字节数、加载后的显存是三种读数。

## 进度条上的一步指什么

图 244 的横轴到 200，epoch 末点还不到 1。训练脚本把每设备小批量设为 1，累积 16 步，期望 8 张卡。设备数检查只在不符时发出警告。按单份数据流、每批完整来估，200 次更新约用 3,200 条，除以固定 JSONL 的 3,729 行得到 0.858 左右，与图上末点相容。模型分布到多卡不自动产生八份独立的数据流。此处只核了数据文件身份、行数与字段，没有把它登记成新增教程通读。

图中训练损失有波动。作者所述 74 分钟和 train_loss 2.605 缺少可在这张图上独立抄出的计时与汇总值，保留为作者报告。SGLang 课第 100 和 219 行提到 02-01、02-09，固定树实际只有 02-02 至 02-08。图 246 的四个设备、图 247 的四个 TP 标识与启动记录无法补出缺的逐卡 H200 型号与显存画面。图 258 和 260 属于 vLLM 的 RTX PRO 6000 路线，不能挪用。

## 264 个接受位置能还原多少轮

图 253 的提交与 vLLM 教程第 226 行一致。取该课 jasl/vllm 分支的[每轮位置累加](https://github.com/jasl/vllm/blob/f63bfd3d7b425b10e0b5e0e2c130fe113a85d009/vllm/v1/spec_decode/metrics.py#L41-L49)和[按引擎累计](https://github.com/jasl/vllm/blob/f63bfd3d7b425b10e0b5e0e2c130fe113a85d009/vllm/v1/spec_decode/metrics.py#L269-L297)对照。图 267 的同一组计数里有 222 轮、444 个候选、264 个接受位置。接受两个位置时，第一个和第二个位置各加一。每轮最多两个候选时可以倒算。

| 该轮接受个数 | 推算 | 轮数 |
| ---: | --- | ---: |
| 0 | 222 − 172 | 50 |
| 1 | 172 − 92 | 80 |
| 2 | 位置 1 的计数 | 92 |

复核时把三行相加是 222，按接受个数加权是 264。问“所有候选中接受了多少”，分母是 444，答案约 59.46%。问“两项都接受的轮次占多少”，分母是 222，答案约 41.44%。问“已接受第一项的轮次里又接受第二项的占多少”，分母是 172，答案约 53.49%。这些是对累计读数的不同提问。没有请求前读数，无法把所有累计量归给图 266 的那一次请求。[推测解码课](../../docs/zh-cn/course/13-inference-deployment/speculative-decoding.md)中的速度问题还需要耗时对照。

## 两次时间能否当作稳定提速

图 268 内读数为 18.686 秒和 0.470 秒，相差 18.216 秒，两数之比约 39.76。程序从发起调用前计时，到收到首段非空正文为止。它连续两次发送完全相同的消息，连问题也没变。脚本在两次请求结束后才读取指标。

按[查询与命中的单位](https://github.com/jasl/vllm/blob/f63bfd3d7b425b10e0b5e0e2c130fe113a85d009/vllm/v1/metrics/loggers.py#L584-L602)、[累计方式](https://github.com/jasl/vllm/blob/f63bfd3d7b425b10e0b5e0e2c130fe113a85d009/vllm/v1/metrics/loggers.py#L1125-L1130)和[抢占分支](https://github.com/jasl/vllm/blob/f63bfd3d7b425b10e0b5e0e2c130fe113a85d009/vllm/v1/metrics/stats.py#L114-L142)，屏幕上的 26,112 / 52,843 约为 49.41%，表示该组累计查询位置的命中占比。第二次请求单独的命中率仍然未知。26,112 恰好是 102 × 256，与配置的块大小相容。

要把这个例子接到[前缀实验](../../docs/zh-cn/labs/prefix-requests.md)，可先预热并排除其他请求，固定服务版本、并发、解码设置与输出预算。用长度相近的不同前缀作对照，再试共享前缀、不同结尾。每次调用前后记录同一引擎的两项计数，检查重启和归零，分母增量为零时不计算比例。分开报告首段正文延迟、端到端时间和每组分布。单独开关前缀缓存，保持 CUDA 图与推测解码设置不动，才有机会分辨各项影响。

## 怎样复查

[逐图笔记](self-v4-flash-20261214.jsonl)对应第 244–268 行，各有独立对象与直接引用。九份补表累计 346 个路径，原 2,106 个路径还剩 1,760 个在补表外，self-llm 余 629 个。原始阅读状态未改。

在含本地快照的项目根运行 `python -B -X utf8 research/reading/self-v4-flash-20261214.py`。[核对程序](self-v4-flash-20261214.py)复验文件、图像、引图、索引键和人工抄录数字的算术关系，输出[清单](../manifests/self-v4-flash-20261214.json)。外部固定文件位于 .references/self-llm-v4-20261214 和 .references/deepseek-cache-20261211。源码只核上述配置、构造、改名、目标选择与指标统计段落。按 Git 对象和 SHA-256 记身份，不执行上游代码。

self-llm 仓库标注 Apache-2.0。模型索引、框架代码与图表分别保留来源，不将上游文件纳入本次提交。没有重现训练、显存、计时或吞吐结果。
