# 列了七个名字，为什么只多了六组参数？

[Yi 微调正文和脚本](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Yi)都把第一个名字写成 `q_attn`。如果它根本不存在，程序会停吗？把错误名字单独传入，再把它和六个可用名字放在一起，得到的结果不同。

## 让库把实际改动过的层列出来

将 [Yi-6B-Chat 的配置](https://huggingface.co/01-ai/Yi-6B-Chat/blob/2dbf63b0cb7bc493c0243502c6e6111a36e3a093/config.json)交给 Transformers 4.57.3 自带的 LlamaForCausalLM。在 PyTorch 2.9.1+cpu 的 meta 设备上构建模型，保留张量形状、参数名和可训练标记，不为这些参数分配权重值。先确认 291 个状态键与[权重索引](https://huggingface.co/01-ai/Yi-6B-Chat/blob/2dbf63b0cb7bc493c0243502c6e6111a36e3a093/model.safetensors.index.json)完全相同。每次重新构建，再交给 [PEFT 0.17.1](https://pypi.org/project/peft/0.17.1/) 的 `get_peft_model`，保持秩 8、alpha 32、dropout 0.1。

| 传入的目标名 | 实际命中的线性层 | 新增的可训练张量 | 可训练元素 |
| --- | ---: | ---: | ---: |
| 只写 q_attn | 0，抛出 ValueError | — | — |
| 原文的 q_attn 加其余六项 | 192 | 384 | 16,056,320 |
| 仅将 q_attn 改为 q_proj | 224 | 448 | 18,153,472 |

对照[匹配函数](https://github.com/huggingface/peft/blob/v0.17.1/src/peft/tuners/tuners_utils.py#L1224-L1261)，这里给的是列表。库可以在不同模块上分别匹配名称。六个名字已经命中，它就可以继续。检查程序还逐个比对每块 A 和 B 的形状，检查原模型参数数目加上可训练数目等于包装后的总数。

两行相减得到 2,097,152。Q 投影的输入和输出宽度都是 4,096，每层多出 8 × (4,096 + 4,096) 个元素，32 层刚好补出这个差。K、V 只有四个键值头，输出宽度各为 512。把七个目标都当方阵就会算错。这里选用公开的固定版本做对照，无法反推教程中本地目录对应的权重版本。没有做前向、反向或质量评估。

## 还要问训练器拿到哪个对象

| 配套材料 | 训练前可以定位到的操作 | 用固定权重名交叉检查 |
| --- | --- | --- |
| [TransNormerLLM 第 04 篇](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/TransNormerLLM) | 正文与笔记本都构造了配置，未见训练前用它包装模型的调用。训练后的加载片段另算。 | [7B 的实现](https://huggingface.co/OpenNLPLab/TransNormerLLM-7B/blob/c7fb4c50c7609f098d1db715c73641d6322c9288/modeling_transnormer.py)第 177 行把四路合到 qkvu_proj。153 个索引键里没有七个预设投影后缀，不能从结构图上的 Q、K、V 三个字母推断层名。 |
| [XVERSE 第 05 篇](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/XVERSE) | 正文列 c_attn、c_proj、w1、w2，未见包装，设三轮。笔记本换了七个名字，第 17 号单元把包装结果赋回 model，设四轮。 | [7B Chat 的实现](https://huggingface.co/xverse/XVERSE-7B-Chat/blob/60acc8c453c067b54df88be98bfdf60585ab5441/modeling_xverse.py)第 151–153、176–179 行可找到这些投影。323 个索引键里，正文命中 0，笔记本命中 224。 |

XVERSE 这组按四个 4,096 方阵和三个跨 4,096 与 11,008 的矩阵算，得到 8 × 32 × (4 × 8,192 + 3 × 15,104) = 19,988,480，恰与上游笔记本第 18 号单元保留的训练参数数目相符。这里的单元从零起数。两个家族只核对配置、源码、索引和示例调用，未执行模型仓库代码。以上三组可配合[低秩适配与优化器对象](../../docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md#optimizer-objects)练习。

## 哪些画面能放在一起比较

- [SpatialLM 教程](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/SpatialLM)与[项目说明](https://github.com/manycore-research/SpatialLM)把点云输入、布局文本和查看器分成几步。两段 GIF 分别有 248 和 283 帧，一轮时长 24.97 和 28.73 秒。按顺序查看全帧缩略图，再放大第一段末帧和第二段第 101 帧。前者最后可见三个物体框，后者浮窗的 cushion 在其中找不到。要核对同一次预测，需保留点云、完整布局文本和生成查看文件时所用的输入。未复现点云推理，未逐字转录动画。
- [Step 两篇](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Step-3.5-Flash)中，第一篇第 156、192、198、199 行的路径用了反斜杠，逐条另核文件名。SGLang 命令声明 step3p5-flash，脚本和调用示例还有本地路径与 step-3.5-flash 两种写法。8000 端口的模型信息请求返回 200，仍须单独检查客户端送出的名字。没有重跑八卡服务。
- Yi 的截图把检索回答和直接回答上下排列。检索回答多了网址、功能和适用人群，还把提示中的致谢要求转述了出来。只看新增字数，无法区分资料里的事实、回答自行添加的解释和提示词残留。缺少原始召回段落时暂不判定哪些内容得到支持。

## 范围与复核

Datawhale self-llm 固定在 `e0fe14a35123f5cab6d32cb9e716b571bf0994cf`，仓库标注 Apache-2.0。Yi 与 XVERSE 固定卡片标注 Apache-2.0，TransNormerLLM 标注 other，另列社区许可。这里只提交原创观察、计算和摘要，原图、代码、库与配置留在忽略目录。逐项见[动图记录](self-spatial-yi-20261214-gif.jsonl)、[静图记录](self-spatial-yi-20261214.jsonl)和[核验清单](../manifests/self-spatial-yi-20261214.json)。第 849 行与早先第 590 行是同一张图，计路径时保留两处位置。

在固定语料和上一批清单齐备的环境，从仓库根运行 `python -B -X utf8 research/reading/self-spatial-yi-20261214.py`。另需 Pillow 及上列 CPU 包。`.references/self-spatial-yi-20261214` 下按模型短名存放对应版本的模型 API 元数据 head.json（含文件 blob）、配置、索引和清单中列出的源码或许可文件。把清单指定的 PEFT wheel 原样放在该缓存根目录，脚本先核 SHA-256 再从 wheel 导入。此次补查 30 个媒体路径并对照 19 个文档，延续原文档的阅读状态。
