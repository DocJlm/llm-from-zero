# 两个 35B-A3B，先数分片再谈资源

2026-12-27。核读 [Qwen3.5-35B-A3B](https://huggingface.co/Qwen/Qwen3.5-35B-A3B/blob/2508b2437e382c605eb0fc52b83f5545960f6b4a/README.md#L55) 第 55–72 行的结构条目、[Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/README.md) 第 1–109 行中的版本提示、架构、设备和分词说明，以及 [FP8 版](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/96ea0a8503cae69ab63ba4710bce595e50d2998e/README.md) 第 9–21 行与量化配置。另查五个固定提交的原库元数据。模型卡的评分图不在本次核读范围中。没有运行模型、加载远端代码、取得任何权重数据区或对生成速度和质量做结论。

## 依据和取法

| 固定发布 | 配置 | 张量分片索引 | 取回的头部字节合计 |
| --- | --- | --- | ---: |
| Qwen3.5-35B-A3B | [配置](https://huggingface.co/Qwen/Qwen3.5-35B-A3B/blob/2508b2437e382c605eb0fc52b83f5545960f6b4a/config.json) | [索引](https://huggingface.co/Qwen/Qwen3.5-35B-A3B/blob/2508b2437e382c605eb0fc52b83f5545960f6b4a/model.safetensors.index.json) | 223,008 |
| Qwen4-35B-A3B | [配置](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/config.json) | [索引](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/model.safetensors.index.json) | 198,656 |
| Qwen4-35B-A3B-FP8 | [配置](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/96ea0a8503cae69ab63ba4710bce595e50d2998e/config.json) | [索引](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/96ea0a8503cae69ab63ba4710bce595e50d2998e/model.safetensors.index.json) | 9,215,280 |

[逐片检查](qwen4-shards-20261227.py)与[分片回执](qwen4-shards-20261227.json)。仓库元数据、模型卡、配置及索引按固定版本请求。另对 14、33、33 个文件各读两段，第一段是 8 个字节的长度，第二段严格限于这个长度指明的 JSON 文件头。拒绝整文件响应、错位或过大的头。两轮运行给出同一份回执。每轮 80 个文件的长度字段和文件头共 9,636,944 字节。其他查询另计。服务列出的 LFS 摘要保留为 listed，文件头的摘要按实际接收的字节计算。只核文件头不能验证数据区的字节。

在每一片中按记录的字节区间排序，从 0 连到文件尾。每个张量要满足形状各维的乘积乘每元素字节数等于其区间长度。名称不可跨片重复，还须按索引逐项对回文件名。三份索引的 total_size 都与算出的数据区总和一致。元数据的 totalFileSize 口径另含索引。三组数据区、分片合计、含索引的总计不可混用。

## 哪一部分增加了多少

- 对三份配置分别数 layer_types。都有 30 个线性注意力槽位和 10 个标为 full_attention 的槽位。两份 Qwen4 索引还在主干第 3、7、…、39 层找到 10 个 index_qk_proj.weight，Qwen3.5 这份没有。Qwen4 卡片第 48–58 行交代稀疏读取方式与 512 块的预算。这里只确认布局和字段，没有用这份预算推算运行时显存。
- 按名字分组，ngram_embedding 里的 128 个表张量各为 1,250,028 行、128 列。BF16 共 40,960,917,504 字节。Qwen4 相比 Qwen3.5 总共多 41,742,868,888 字节。其余净增 781,951,384 字节，由其余语言部分加 711,925,376、表所在模块的其他项加 42,058,008、mtp 前缀加 27,968,000 组成。视觉部分同为 893,142,496 字节。大小相同不说明数值相同。
- Qwen4 卡片第 43 行把 35B、3B 激活、约 20B 的短词组嵌入及 2B 的多词元预测分开列。按本次文件名以 mtp. 开头的 31 项共 858,624,768 个存储元素。作者标注和这个前缀统计无法直接对齐。未用两者差值断言缺权重，也未将所有存储元素称作可训练参数。
- FP8 版分片头的 64,361 个条目中，按 weight_scale_inv 和 weight_scale 结尾统计，多出 2,015,232 个 FP32 及 1 个 BF16 的比例尺元素。这正好解释 API 中按参数统计的各类型数量与实际存储数量的差。比较原版数据区除以二时，35 个 I64 要补回每个 4 字节。第一遍把比较基线误用为每个 1 字节，断言失败。改用原来的 8 字节减半，逐类型、逐模块和逐分片三种算法相合。

## 同一份索引还有什么看不出来

[12 月 4 日](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/849378c8db0d4537b7c6731738147378729d8920/README.md)、[12 月 7 日](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/e45bb9529f2e6c3f4c2c91984926a3e1619f296d/README.md) 与 12 月 8 日的主版元数据对照。4 日至 8 日差异在 README 和第 31–33 片，7 日至 8 日只差 README。索引和配置不变。再取第 31–33 片新旧版本的文件头。三对头部连原始字节都相同，远端列出的整片摘要却都不同。三片各有 8、9、14 个 mtp 条目，还有 166、438、603 个其他条目。主干不变来自作者声明。单凭这六份头部和三对整片摘要，不能判定每一个张量里的数字变没变。

[独立复算程序](qwen4-pieces-20261227.py)及[回执](qwen4-pieces-20261227.json)还包括两份词表和两段示例序列。两版 tiktoken.model 按各自的 LFS 摘要比对。4,827,458 与 4,579,414 字节之差来自 248,044 行的 CRLF 与 LF。归一换行后逐字节相同，逐个解析编号和字节片段也相同。两份配置、编码器和分词说明在固定提交的文件对象号相同，此处配置特指 tokenizer_config.json。

逐项核[分词说明](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/README-tokenizer.md)第 50–85 和 178–214 行列出的 36 与 37 个编号及字面值，另查文本示例、兼容说明和[编码入口](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/encoding_qwen4.py#L309)第 309–345 行。序列前 27 个和最后 6 个编号相同。同一段用户文本中间分别用 3 和 4 个普通编号表示，最后的特殊项同为 248068。两串拼回的字节相同。这里验证作者给出的序列和固定词表，未调用参考分词器、兼容模板或模型。没有把示例的长短推广到其他输入。

## 复查

在联网环境使用 Python 标准库，依次运行以下两条。已有 JSON 时只比较，不覆盖。改变版本需另立新回执。两程序都只把上游内容放在内存中。

```sh
python -B -X utf8 research/reading/qwen4-shards-20261227.py
python -B -X utf8 research/reading/qwen4-pieces-20261227.py
```
