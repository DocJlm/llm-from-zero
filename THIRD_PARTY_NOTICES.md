# 来源与修改说明

## Datawhale easy-vibe

- 项目：https://github.com/datawhalechina/easy-vibe
- 版权所有：Datawhale easy-vibe 原作者和贡献者。
- 本项目基于提交 `130e9b75b28b524e8cc74e615fd9733a4e2b330d` 改造。
- 原项目 README 及 package.json 声明：CC BY-NC-SA 4.0。
- 协议：https://creativecommons.org/licenses/by-nc-sa/4.0/
- 导入清单及原始文件校验值：`research/easy-vibe-import.json`。

复用章节导读、阅读进度/位置恢复、书签工具与基础阅读样式。修改包括：项目品牌、课程结构、导航、本地存储命名、字体与行距、键盘可操作性；增加课程/模型/原文/实验关联和本地搜索。首页的 LearningHome.vue 从 HomeFeatures.vue 与 home/HomeSection.css 改编容器宽度、分区、字号层级和移动端间距；内容、四个学习入口和导航为本课程重新组织。保留共享 VitePress 导航与键盘焦点提示，新增按文章信息生成的目录与本地收藏页。ReadingProgress.vue 增加了切换文章前保存位置、展开链接所指小节的处理。配套的 readingPosition.js 通过章节、折叠框与段落定位阅读位置，适应字号和屏幕宽度变化。

没有复制原站作者身份、用户故事、备案信息、赞助或组织背书。上游完整快照仅存于本地 `.references/`，不随本仓库发布。

## Qwen3 实验配置

`labs/24-qwen3/configs/` 保留 Qwen 首发命名八个型号的公开配置，仅将本地文件名改为型号名，未修改原配置内容。各文件的仓库、固定提交、URL 与 SHA256 见该目录上层的 `sources.json`；许可固定来源见 `license-sources.json`。保留原 Apache License 2.0 全文及 `Copyright 2024 Alibaba Cloud`，文件为 `labs/24-qwen3/LICENSE-Qwen3-configs.txt`。这项说明适用于复制的配置，未将模型许可套用到论文。实验讲解与核算程序由本项目编写。

## JavaScript 与 Python 依赖

各依赖遵循其自己的许可证。发布时保留包管理锁定文件及引用的许可说明。

## Triton 教学代码片段

第十二编1207「让一小块数据算完，再写回去」的GPU向量加法与行softmax片段参考Triton官方教程，固定提交 `c817b9b63d40ead1ed023b7663f5ea14f676f4bc`。修改包括：名称、FP32输入/工作/输出的明确约定、加法masked load补0、softmax简化为一行一个program，以及省去官方benchmark/自动调优入口。原始来源为 `python/tutorials/01-vector-add.py` 和 `02-fused-softmax.py`，具体链接保存在章节来源信息中。

保留上游MIT许可全文于 `licenses/Triton-MIT.txt`，含 Copyright 2018-2020 Philippe Tillet、Copyright 2020-2022 OpenAI。该文件从固定提交LICENSE原字节复制，SHA256为 `92640fb97222fd0a698ff28ce0c3782c172623f8d6c609b557636a80f28fb946`。CPU列表模拟、解析参照、实验输入和中文讲解由本项目编写。

## Lab96本地Vue入口

`labs/96-assistant-delivery/ui/src/book-base.css` 从上述easy-vibe衍生的`docs/.vitepress/theme/upstream.css`第1–68行改编正文节奏、间距和蓝色色值；使用作用域样式，移除上游品牌/导航及全局溢出隐藏。作者与CC BY-NC-SA 4.0许可沿用前述归属。任务、来源、阶段、笔记与回执界面为本项目编写。详细来源/修改和构建身份见该ui/SOURCES.md及其独立package-lock.json；Vue等依赖保持各自许可。

## Lab109原始LDM配置与有限源码接口

`labs/109-latent-image-generation/c-design-v1.json`保留CompVis LDM固定提交的cin256-v2配置解析值；有限检查从本地固定上游快照读取原ClassEmbedder、调度和Albumentations0.4.3预处理函数。原实现不随此实验复制发布，任务设计、手工输入、预算和检查包装由本项目编写；CPU设备适配及干净终点修改单列为计划对照，未改写上游快照。

来源、固定版本、修改范围及软件许可见`labs/109-latent-image-generation/C_SOURCES_V1.md`。LDM、taming与Albumentations的MIT原文分别按原字节保存在该目录的`licenses/`，保留原版权与格式。软件许可不替代独立模型权重、ImageNet数据或其他特征器的使用条件；本仓库不分发这些权重和真实图像数据。


## Lab110 DiT与评测来源

Lab110的原创实验设计与有限检查包装由本项目编写。C固定DiT作者实现、guided-diffusion评测器与选定diffusers decoder路径；上游代码仅在本地.references缓存，有限检查按名称提取已读的统计/NPZ函数，没有导入模型下载入口或改变缓存原件。

来源、版本及修改边界见`labs/110-diffusion-transformer/C_SOURCES_V1.md`。原DiT CC BY-NC4.0、OpenAI guided-diffusion MIT、diffusers Apache2许可按原字节保存在该Lab的`licenses/`。H/P随机输入组织、CFG/采样器及decoder/量化对照均明确标为本书设计。模型卡、权重、图集和特征器的条件分别记录，本仓库不分发预训练权重或ImageNet真实图集。
