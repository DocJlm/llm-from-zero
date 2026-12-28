# 2026-12-28 · GLM、混元与 Muse 发布文件选读

[固定版本、摘要与文件头复算表](../manifests/family-december-20261228.json)按仓库和提交区分九个对象。范围是这三组发布中的若干问题。模型卡其他部分、代码库、引用论文及许可全文均未据此登记通读。公开文件只保留定位、校验值与推导所需的少量字段。未运行远端模块、模型权重或基准。

## GLM-5.4

- 读[发布文](https://z.ai/blog/glm-5.4?lang=en)中间层循环、门、跨遍稀疏复用与 Hybrid KV Cache 段，[模型卡](https://huggingface.co/zai-org/GLM-5.4/blob/e123c583d8cea643b7fec941d9b4b925a4ca4c2b/README.md)引言、架构入口与引用定位。旧报告引用不能当作 5.4 设计的证据。三份配置核 `text_config`，权重索引查层号和索引器，分别抽三个分片的文件头。默认发布、[BF16](https://huggingface.co/zai-org/GLM-5.4-BF16/blob/a546af7b525aac32187222e5fcff6a67ed960a08/config.json)、[FP8](https://huggingface.co/zai-org/GLM-5.4-FP8/blob/8821d1de13c36c09d7eb89c3b5c95dc6d24599cd/config.json)均查到两对门参数。主仓许可标题为 GLM-5.4 License。
- [Transformers PR 52355](https://github.com/huggingface/transformers/pull/52355) 核查时仍待合并。配置源定位 104、149–153、216–222 行。[执行路径](https://github.com/huggingface/transformers/blob/c9a275744daae829fea9af9917d3342a50f50fb3/src/transformers/models/glm_loop/modeling_glm_loop.py#L722-L792)读 394–446、596–600、619、643–659、685–792。一遍有 28 层，门在整遍前算、整遍后用。第二遍取第一遍同一偏移保存的列表，当前层仍更新自己的 KV。尾段延续第一遍索引链。两个分支在一次 softmax 中竞争，重叠位置有两份候选。逻辑可见范围和缓存实体分配要分开。
- 以层号查索引会得 22 处带索引器的层，其中 78 另有 `eh_proj`，配置另列一个 next-n 层，代码加载忽略额外 78 号。主路径是 21 处建索引。循环所用的 28 组层权重只计一次，缓存层序号要计两遍。

## Hy4.1 Flash

- [模型卡](https://huggingface.co/tencent/Hy4.1-flash/blob/e08355106a4203e212bc512c809912a28d2509ff/README.md)读 67–94、285–303、359–362 行，区分 42 层主干与 5 层 DFly2.1。主仓许可标题为 Tencent Hy License, Version 1.0。两份配置和全部索引对照，分别抽六个分片。卡片写 1 比 3，配置逐层数为 12 比 30。拿 `indexer_types` 的 42 个 full 当层数会算错，两版稀疏层号均与压缩索引器名称一致。
- [PR 50903](https://github.com/huggingface/transformers/pull/50903) 核查时仍待合并。配置源定位 180、194–196、215、277–281 行，追踪组大小别名。[选择器](https://github.com/huggingface/transformers/blob/b83ebd84f19ccf54590b5d422af8641bfee46109/src/transformers/models/hy_v4_flash/modeling_hy_v4_flash.py#L299-L422)读 299–422 行，另定位 533 附近、716–721、1046–1048。每头打组分数、截去负值、加权合并，再选历史整组。最后一道映射用累计有效位置将排名变回物理位置。Engram 层号从 1 起，比较权重键先减 1。每张表的行数等于该层两组各八个头的词表大小之和。[INT4](https://huggingface.co/tencent/Hy4.1-flash-INT4/blob/511b3709fccd1889fbc2f5abb8b957fbdbaf1872/config.json)中四表仍是 BF16，不能由总文件差额倒推每张表的位数。

## Muse Glimmer 1.5

- [模型卡](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/README.md)选读 13–26、29–50、56–79、81–94、124–134 行。量化表分权重、激活和缓存。评测两代推理档位和每题输出量也有差别，不把分数差都归于量化。主仓许可标题为 Apache License 2.0。另查[助手配置](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/blob/f8417c127ef82fd30337acd210ea2a89c9f9f65c/config.json)、[INT4](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4/blob/a40eef960bfbb0afd41ced4ba1fc168f46d968bf/config.json)、[NVFP4](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4/blob/10be8b0abc62ea899ac715f7d9ad29517b203604/config.json)，核 12、1、4、5 个分片全部文件头，助手单文件没有分片索引。
- 从首层 q_proj 切入，两版打包主体等长，额外数组的精度和组数不同。逐张量求和后，INT4 的索引总量与数据区相等，NVFP4 则与文件总长相等。这个结果只针对指定提交。`weight_offset` 沿用文件命名，不假设其数值就是整数零点。助手层号相同不证明跨版本权重兼容。

## 复算

`python -B -X utf8 research/reading/family-december-20261228.py --fetch` 需要 requests，按提交请求元数据和文本。每片只取长度前缀和 JSON，要求 206 和准确的 Content-Range。与版本元数据比对文本的 Git blob 或 LFS SHA-256，逐片核索引键集、类型宽度、形状、连续偏移和文件长度。文件头摘要覆盖八字节前缀。没有取得数据区，也没有核实权重数值。用 `--inputs 目录` 可复算已取得的同名输入。校验表不存临时下载地址。

[CPU 检查](../first-edition-review/family-december-20261228-cpu.py)唯一参数是上述固定版 `modeling_hy_v4_flash.py` 本地路径。核全文件 SHA-256 后只抽第 312–321、324–381 行两个已读函数，文件头声明 Apache-2.0。PyTorch 2.9.1+cpu 实跑单序列 14 种长度和一例夹有填充的序列。给历史组严格递增的合成分数，第 2048 至 2053 步依次有 2048、2045、2046、2047、2048、2045 个有效位置。含填充时返回 4、5、6、−1（从零编号）。另用独立 float64 softmax 算五项标量例，第四项相对权重 1、2、4、8 对应输出约 8、8.333333、8.75、9.166667。未执行 GLM 模型实现。
