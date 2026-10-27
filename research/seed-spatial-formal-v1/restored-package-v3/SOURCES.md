# 来源、版本与采用范围

- Seed3D1.0：[arXiv2510.19944v1](https://arxiv.org/abs/2510.19944v1)，24页。采用VecSet/TSDF、条件流、多视图/PBR/UV、提取与评价机制。
- Seed3D2.0：[arXiv2605.13862v1](https://arxiv.org/abs/2605.13862v1)，18页。采用粗到细、统一材质、部件与关节和人评范围。
- Depth Anything 3：[arXiv2511.10647v1](https://arxiv.org/abs/2511.10647v1)，32页。采用depth-ray、主干/双头、老师学生、尺度和评价协议。
- [DA3固定提交](https://github.com/ByteDance-Seed/Depth-Anything-3/tree/3d835ec1a5802d64a8b8b15f817a1ab54809bfe4)：29文件全文、5文件指定范围；同内容配置去重后33份内容、9255行。本包未复制这些实现，也不会导入它们。

原文阅读台账为`research/reading/seed-spatial-primary-v1.jsonl`，源码台账为`research/reading/seed-spatial-code-v1.jsonl`。对应manifest摘要写入source-identities.json。独立解压运行不需要仓库路径存在；这些路径用于追溯，核心算式与数值都在包内。

498个单元是人工对照原图选取的公开数值，不是全部报告数字。原表的0.018、参数口径、摘要百分比、HiRoom数量和版本差异保持原值/未知；不通过改原表使复算“好看”。已有来源对应检查不在此包伪装成新的PDF阅读。

本包默认相机式采用列向量、c2w旋转R、Z深度D，点为`P=t+D R K^-1 p`。它不是上游QL解码器的改写。点集评分是原创小例子，没有搬用真实数据集的可见域或裁剪规则；AUC则明确模拟所读代码的整度直方图口径，并另外给连续面积比较。

源项目代码Apache2许可与模型权重、各数据集许可分别适用。本包只包含原创代码/文字和所选公开事实，不因此授予上游权重或训练数据许可。原文镜像、原图和网页媒体均未打包；媒体品质、人评、真实机器人与GPU性能不属于这里的实测。
