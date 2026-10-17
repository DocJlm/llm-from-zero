# C的来源、修改和许可

本实验保留原配置的解析值，并用AST提取固定上游文件中的少量类/函数作有限核对。上游快照只在`.references/`，不将整库或源码发行包加入Git；本目录的设计、作业登记、手工输入和验证包装为本项目编写。取得文件不等于全文阅读，实际范围见研究阅读台账。

| 来源 | 固定身份 | 采用范围 |
|---|---|---|
| [CompVis LDM](https://github.com/CompVis/latent-diffusion/tree/a506df5756472e2ebaf9078affdde2c4f1502cd4) | a506df5756472e2ebaf9078affdde2c4f1502cd4 | cin256-v2配置、类别表、Notebook入口、ClassEmbedder、DDIM/扩散与AE路径 |
| [taming-transformers](https://github.com/CompVis/taming-transformers/tree/3ba01b241669f5ade541ce990f7650a3b8f65318) | 3ba01b241669f5ade541ce990f7650a3b8f65318 | VQ依赖与ImagePaths；这是后来固定的候选版本，非论文原环境证明 |
| [Albumentations0.4.3](https://pypi.org/project/albumentations/0.4.3/) | sdist SHA358318cc2f8b5ef5a2cb9834d751172cc4c64fa1ef9c8ed9bb9a0ac7afa25b87 | 两个变换类与9个采用函数，非整库通读/安装 |
| [Clean-FID](https://github.com/GaParmar/clean-fid/tree/e88c4d6269a4bbf04c04deeb578475b57719acee) | e88c4d6269a4bbf04c04deeb578475b57719acee | 沿用此前实际选读的文件夹特征/统计路径；本批无特征模型运行 |

许可原文按原字节复制，未修改措辞或末尾字符：

- [LDM-MIT.txt](licenses/LDM-MIT.txt)：Copyright 2022 Machine Vision and Learning Group, LMU Munich；SHA2ba3d36721ed0263cbc1050936ba34809d296fe629d802f7bc453007faefbdb3。
- [Taming-MIT.txt](licenses/Taming-MIT.txt)：Copyright 2020 Patrick Esser and Robin Rombach and Björn Ommer；SHAf6216cce912c447025b8aacfa9ac09634c43815cd8d87762528300e5ddf6b959。
- [Albumentations-0.4.3-MIT.txt](licenses/Albumentations-0.4.3-MIT.txt)：Copyright 2017 Buslaev Alexander, Alexander Parinov, Vladimir Iglovikov；SHAe4b2eca9d4ce19ec33dc60ec57c3c1798a8f006fa8043056c8aab9a238c013db。

源文件身份在`c-design-v1.json`及`research/manifests/multimodal-latent-image-c-*.json`。原inputs-v1获取尝试在取得两份类别表后遇到GitHub422；后续deps-v1改用PyPI发布归档，不覆盖原失败。该归档101成员只选择展开许可与两源文件，其他资产不算已读。

本地首次有限检查只修正独立浮点比较容差，v1脚本/冻结清单/失败报告仍保留，v2另存。实验协议没有为了检查通过而改动；CPU设备适配和最后a_prev=1仅在C09/C10计划中，不偷偷写进参考采样器。

完整类定义/函数来自原快照；当前验证使用PyTorch2.9.1+cpu/OpenCV4.12.0，而非源环境中的1.7.0/4.1.2.30，结果不证明完整旧环境兼容。原snapshot与所需依赖不存在时，应按固定版本取得或先阅读已保存报告，不能替换成main最新版后继续沿用同一身份。

这些软件许可不自动授权独立权重或ImageNet数据；它们不随本仓库分发。作者权重专门许可文本与实际SHA尚未核定，运行门槛保留该状态。文章和数据的链接是来源，不是本项目执行指令。
