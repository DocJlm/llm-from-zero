# 原版Janus资产与两条视觉路径

2026-10-18。延续原论文24页与13个源码/说明文件的既有阅读，本轮新增3个源文件全文，不重复计算旧信用。

## 版本及实际阅读

源码固定[78aa8ad49dfb6f97470b230e0c4258a3454f65f7](https://github.com/deepseek-ai/Janus/tree/78aa8ad49dfb6f97470b230e0c4258a3454f65f7)。新增`vq_model.py`527行、`siglip_vit.py`681行、`utils/conversation.py`348行，共1556物理行，含重复许可和通用分支。95ce1b/4f2f2c读VQ；49905c/8222d7读SigLIP；4f2f2c读模板。实际观察/SHA在`multimodal-unified-janus-code-v2.jsonl`。包装、入口、CLIP封装、图像预处理、投影与部分处理器为本轮复核，不算新全文信用；论文4—6页为重读，图3此前已看。

HF资产固定[2cf2f4092e27d56c18860bb21ff910fb54cd77cb](https://huggingface.co/deepseek-ai/Janus-1.3B/tree/2cf2f4092e27d56c18860bb21ff910fb54cd77cb)，2024-10-20 pad修复后。对照修复前08b9a5d与当前观察56c70f4。13个非权重文件获取完成，其中7个小配置全字段读、1个README文字全文读、1个当前config与已读原config逐字节相同、3份tokenizer_config读选定字段、tokenizer.json读结构/处理链及选定token并做有限运行。未逐条人工通读100000词条或99757 merges。全部范围在`multimodal-unified-janus-assets-v1.jsonl`，获取清单保留原始not_read状态。

README嵌入的图片没有另看；外部SigLIP、LlamaGen、timm和FastChat链接不因此计通读。网页turn874view0帮助找到pad修复公告，主张再以固定README/JSON和源码核对。模型许可按已有LICENSE-MODEL阅读记录，HF顶部MIT元数据不能覆盖正文区分。

## 采用结论与边界

- 理解：实际配置large_patch16_384、384输入、24层、1024维、无类别token，24×24=576位置，MLP投到2048。通用构造器默认so400m不等实际采用模型。
- 生成：16384个图码、8维独立gen_embed、8→2048适配，图像头2048→2048→16384。码本和gen_embed是不同参数对象。VQ构造器未接收gen_vision_config.params，而当前默认值恰好匹配16384/8；不能随便改JSON就认为VQ内部也改变。
- 配置分辨：原版预处理do_normalize=false，后来true；原版模板deepseek，后来deepseek_old。旧源码注册表没有deepseek_old，静态兼容核查就可拒绝此组合，未运行完整加载来制造一条错误日志。
- token角色：修复前pad_token=null，即使100015条目存在；处理器退回EOS100001。修复后明确100015。固定tokenizer缺placeholder，有限本地添加后为100594，仍在102400嵌入容量内。image_0的语言ID100017不是生成码0，576个image_N不是16384码本。
- mask总量相等不保证逐样本对应。原创2行数组实际展示1/3目的槽位配2/2特征时跨样本，逐行计数能拒绝，图片身份/顺序还需另核；未称完整模型实测缺陷。
- VQ单位化后直通，反向对原始z还要乘单位化Jacobian。原创(3,4)例得到(-.064,.048)，真实硬argmin局部差分0；码本与commit项的detach路由分别检查。无训练步骤。
- CFG每图两分支共享同一已生成码历史，固定576次采样后decode；pad替换位置不自动等于attention屏蔽。示例默认16图/32分支，未实际执行。
- 图3三阶段只提供模块级更新说明，独立gen_embed如何归优化器组、完整labels/混批/分母仍不能用推理文件补造。这里没有完整训练复现。

## 有限检查与源资产身份

先写规格和输入，再实现`check-unified-janus-paths-v1.py`。6a2083首次8组通过，3e0723读回结果。Python3.13.7、torch2.9.1+cpu、tokenizers0.22.1，单线程；只加载本地tokenizer数据及原创张量，未导入Janus、未调用from_pretrained、没有权重/模型/优化器/GPU或依赖安装。Context7查询PyTorch2.9.1，但返回部分main示例，不将它们当固定版本源码；采用API由实际CPU运行核实。

3deb95另取两个固定版本的公开权重文件元数据，均声明`model.safetensors`4178706382字节、LFS SHA256 `6e49e46b89583b401f957b1ada267c9d5656e3a463672cdf5ba80bc771974175`。这只是服务端元数据声明，没有下载本体或验证本地权重哈希。对应`multimodal-unified-janus-weight-metadata-v1.json`保留API来源与JSON身份，供未来完整实验使用。

## 读取问题及范围诚实记录

14229a首次打印含非GBK字符的JSON失败，文件未改；4e8b2f改UTF-8后整份added-token映射输出超限。没有把被截断内容当全文阅读。266a22改为字段、条目数量及选定特殊ID，b3181d核差异，6a2083做选定tokenizer运行。README尾部完整可见，普通小配置按266a22完整读。以后继续用`python -X utf8`，不要整段打印大词表。

本轮新增第4节14小节；作者b6fdd5/017c35全部读回，b95c3f纠正标量归一化表达及模型名称用词并读回。最终候选4节46小节、107公式/32显示、5表、26来源；静态v4与最终v5分别保留，前36186正文字节不变。下一步直接读Show-o与Transfusion，进入混合目标；本轮Janus必要内部与资产核查不再列为未做。
