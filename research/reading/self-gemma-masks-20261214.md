# 多出来的一个 1，为什么到换批才报错？

打开 [Gemma 的第 04 课](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Gemma)，把 Markdown 第 90–96 行和笔记本第 6 格（从 0 起）并排看。输入是问题加回答，标签把问题涂成 -100，回答保留。掩码在两段后面又接了一个 1。注释说要关注 EOS，可输入和标签都没有追加对应的那个位置。回答字符串的末尾还写了 `<end_of_turn>model`，这段已经算进前面的分词长度了。

## 用两条样本定位

先遮住模型，只看送到第 20 格的三列数组。设分词后长度为 n。原代码仅在 **n 大于 384** 时同时裁三列。于是 384 刚好保留多出的一格，385 反倒裁齐了。[组批器](https://github.com/huggingface/transformers/blob/v4.40.0/src/transformers/data/data_collator.py#L612)把两行补到批内最长输入。输入缺几格，掩码就补几格。[分词器的补齐实现](https://github.com/huggingface/transformers/blob/v4.40.0/src/transformers/tokenization_utils_base.py)可以搜 `difference = max_length - len(required_input)`。

|原长|裁完的输入长度|补完的掩码长度|结果|
|---|---|---|---|
|5 和 384|5 和 384|6 + 379 = 385，385|能堆起来，掩码比输入宽一格|
|5 和 385|5 和 384|6 + 379 = 385，384|两行不等长，组批报错|
|384 和 385|384 和 384|385，384|不用补任何输入也会报错|
|385 和 386|384 和 384|384，384|两个多出的 1 都被裁掉|

这也解释了为什么检查一批短样本会漏掉问题。第一个例子里每行掩码宽度都一样，转成张量时没人要求输入张量的列数也等于它。再看 [4.40.0 的 Gemma](https://github.com/huggingface/transformers/blob/v4.40.0/src/transformers/models/gemma/modeling_gemma.py#L282) 和[同版本的 SDPA 路径](https://github.com/huggingface/transformers/blob/v4.40.0/src/transformers/models/gemma/modeling_gemma.py#L564)，在这里传给注意力的掩码还会按键的长度切片。这个观察只解释指定实现和输入下的现象。

**先修样本，再看模型。** 若回答已经含所需终止标记，就去掉孤立的 1。确实需要再接一个 EOS 时，同时追加输入 ID、有效位和对应监督目标，再用相同边界裁三列。结束一轮和结束一条序列的约定要从所选权重的模板核定。对每条裁完的样本做两次检查。

```python
assert len(input_ids) == len(attention_mask) == len(labels)
assert any(t != -100 for t in labels[1:])  # 移位后还留有监督位置
```

第二条失败，通常要回看长问题是否把回答挤掉。即使通过，也要抽解码监督区，确认没有把角色名、补位或下一问一起教进去。参见[对话模板和标签](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md)。

## CPU 上实际做过什么

[对照脚本](self-gemma-masks-20261214-cpu.py)自行构造整数 ID，只让微型 WordLevel 分词器负责补齐。固定随机种子 17，第一代 GemmaForCausalLM 随机初始化，词表 32，隐藏宽 16，前馈宽 32，两层，2 个查询头共用 1 个键值头，每头 8 维。CPU 单线程 float32，每组比较共用同一模型，每次反向前清空梯度，不更新权重。

|Transformers|Python / torch / tokenizers|短样本对照|边界组批|
|---|---|---|---|
|4.40.0|3.12.10 / 2.4.1+cpu / 0.19.1|4 对|16 次，4 次预期报错|
|4.42.3|3.12.10 / 2.4.1+cpu / 0.19.1|4 对|16 次，4 次预期报错|
|4.57.3|3.13.7 / 2.9.1+cpu / 0.22.1|4 对|16 次，4 次预期报错|

- 长度 5 和 7 的一批在左右补齐、eager 和 SDPA 四种组合下逐一比较。掩码分别为 2×7 和 2×8。12 对的损失差、8 个有效预测位置上全部 32 列 logits 的最大绝对差、有梯度参数的梯度最大绝对差均为 0。
- 表中四组边界长度只跑组批，分别加或不加孤立的 1，左右各试一次。48 次中的 12 次错误均指向 attention_mask，且只出现在带额外位、跨截断线的两组。删掉该位的 24 次全部得到宽 384 的三列张量。
- 每个版本独立运行两遍，版本内 JSON 字节相同。尝试的 Windows torch 2.3.1+cpu 因动态库加载失败，未用于结果。没有加载原分词器、预训练权重或上游训练代码。历史样本是否跨界混批、当年的完整依赖和实际训练顺序均未知。不能由此断言原训练一定失败，也不能把一次数值相同外推到缓存推理、其他实现和其他任务。

## 同样一个 1，在第二代有对应的词

[Gemma 2 的第 04 课](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Gemma2)第 5 格先令 pad_token_id 等于 eos_token_id，第 6 格给输入、掩码、标签各接一项。这一处末尾有监督且可见，其 ID 恰好也用作补齐符。真正补出来的位置要靠位置、掩码与标签区分。若按 ID 全部改成 -100，就连本想教的结束位置也一起忽略了。

图 348 与第 21 格保存表前 13 行逐项相符。两份笔记本的可复算范围如下。损失是上游记录，没有在这里重训。

|笔记本|保存表|最低一行|最后一行|进度与汇总|
|---|---|---|---|---|
|第一代 2B|69 行|680 步 2.9818|690 步 3.0879|699/699，TrainOutput 的 training_loss 约 3.77008|
|第二代 9B|19 行|140 步 2.4430|190 步 2.4880|196/2796，没有最终 TrainOutput|

固定数据文件有 3,729 条。按单进程、保留尾批、累积 4 次、计划 3 轮和当时的整除规则，每批 4 条时为 ⌊933/4⌋×3 = 699，每批 1 条时为 ⌊3729/4⌋×3 = 2796。见 [4.40.0 计划步数](https://github.com/huggingface/transformers/blob/v4.40.0/src/transformers/trainer.py#L1902)和 [4.42.3 计划步数](https://github.com/huggingface/transformers/blob/v4.42.3/src/transformers/trainer.py#L1975)。计划上限能对齐，无法据此还原运行环境或补齐缺失记录。

图 349 的演示用 PeftModel.from_pretrained 挂载 checkpoint-90，对应表中 2.5738。没有给出合并后独立加载的证据。示例还按普通单词 model 取最后一段。若回答是“我会调用 model.fit() 完成训练”，前半句就没了。对这里的仅解码器模型，可先用 `outputs[0, inputs.shape[1]:]` 取新增 ID，再按模板解码。

## 另算一遍参数量

按 [Google 的两个配置函数](https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/config.py)和第 11 格打印的线性层，对七个投影逐个记入、出宽度 a、b。每层原权重贡献 Σab，秩 8 的 LoRA 贡献 8Σ(a+b)。词表 256000 与输出共享，每层分别有 2 或 4 个归一化向量，再计末层一个。第二代查询宽 16×256 = 4096，不能把隐藏宽 3584 直接代给它。

|模型|原参数|新增|第 17 格总数|
|---|---:|---:|---:|
|Gemma 2B|2,506,172,416|9,805,824|2,515,978,240|
|Gemma 2 9B|9,241,705,984|27,009,024|9,268,715,008|

这与两处打印一致。模型沿革见 [Gemma 专题](../../docs/zh-cn/models/gemma-history.md)。

## 来源与重查

[逐图笔记](self-gemma-masks-20261214.jsonl)含 333–349 中 15 个新对象和另 9 处同图。337、344 在此前记录。重新核对两目录十篇材料对应段落，另按引用核对 Qwen2、Yuan 等五篇的图位及一份数据文件。沿用原文字台账，未新增全文通读数。self-llm 固定 e0fe14a，仓库报告 Apache-2.0，第三方图与权重权利另计。未转存截图、连接参数或样本文本到公开教材。

在仓库根目录用上述三个环境各运行 `python -B research/reading/self-gemma-masks-20261214-cpu.py`，然后在固定快照及 Pillow 可用时运行 `python -B research/reading/self-gemma-masks-20261214.py`。[核查器](self-gemma-masks-20261214.py)只解析快照数据和脚本语法，逐项对照图片对象、原文位置、历史读表与 CPU 输出。[清单](../manifests/self-gemma-masks-20261214.json)保留版本、哈希和完整对照结果。
