# PyTorch API定点核查

2026-10-23，通过web工具阅读以下采用段落；不计全文通读、论文阅读或Datawhale信用。

- [2.9 SDPA](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.scaled_dot_product_attention.html)：因果mask、布尔mask含义、dropout参数，以及评估时须显式传0。模型在eval时传dropout_p=0，以便生成和概率重放一致。
- [2.9 DDP](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)：数据须自行分片；梯度按进程平均，局部损失求和时须考虑全局分母。本实现监督部分先汇总有效token数，再用world_size修正DDP平均。没有从旧版design note推断所有当前行为；采用generated API说明。
- [2.9 torch.load](https://docs.pytorch.org/docs/2.9/generated/torch.load.html)：weights_only限制加载类型，map_location='cpu'先映射CPU。本实验只读取自建、SHA核对过的检查点，显式weights_only=True。摘要并不构成恶意重写内容的密码学认证。

尝试下载HTML快照时首URL返回HTTP403，api-sources-v1.log保留；没有宣称成功缓存三个上游文件。三个链接的采用段落已通过web读取，原1300份缓存未改动。检查程序使用已安装torch2.9.1+cpu，未安装新依赖。
