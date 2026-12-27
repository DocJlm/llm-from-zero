# 网页 PNG 逐组对照

以作者输入 `56c7feda60e10821b0d113d19ce83a0a0a6f8956` 为准。1,958 是当前 docs/public 中以 PNG 为扩展名的文件位置，按目录分组，彼此不重计。素材可来自项目程序、原始实验输出、外部模型的运行结果或作者概念示意。每一行所获证据的强度不同，计数不能作为许可放行比例。

| 组别 | 网页位置 | 其中与现用 ZIP 首层相同 | 主要核对 |
|---|---:|---:|---|
| 扩散采样 | 1,046 | 26 | [采样与条件图](diffusion-pixels-20261227.md)还原轨迹、条图及两份组合图的指定图块 |
| 厚牌和门口 | 554 | 12 | [场景复查](scene-sources-20261227.md)从资产渲染或从参照数组逐像素核对 |
| 已接来源文件的八个实验 | 154 | 154 | 核包内成员、外部说明和实验路径 |
| 其他网页图 | 204 | 142 | 有直接副本的比较原字节，其余 62 份按下文核查 |
| 合计 | 1,958 | 334 | 右列仅计至少有一处相同副本的网页位置 |

## 找到 ZIP 中的原件以后

[成员对照程序](png-members-20261227.py)直接读取 200 份下载包。296 个网页位置有 272 个不同文件摘要，对应 20 份包中的 532 对网页路径与首层成员。对后两组中的 296 个位置，先查文件 SHA-256，再将每个匹配成员与对应的网页文件作字节比较，核[配对索引](../../docs/.vitepress/media-packs.json)及[实验包说明](../../docs/public/notices/experiment-packages.txt)中的原包名称、路径和摘要。未执行包内脚本。[逐包结果](png-members-20261227.json)另列五份损坏反例的程序、位置和行号。

8 组实验除 PNG 外还含 SVG 或声音，按七种网页素材格式合计 232 个位置，本表只取其中 154 个 PNG。具体是 Lab133、141 至 143、150 至 153。Lab133 另有[网页来源说明](../../docs/public/labs/133-index-pool/source-notes-v1.txt)，包内可读 README 与 MANIFEST。其余七组都是网页来源说明与该包内 SOURCES.md 逐字节相同。初查时，按名字前缀选择文件误选了 Lab143 的另一份检查 JSON。最终程序按实验和文件全名读取文本文件，校验该处来源的 SHA-256 为 `7f4b28138e3b0c0e4da2fc0158b5b114e8b346c5b4bc166f71c80c30c78fe684`。两份文本的换行也完全一致。

其他 142 个位置对到 12 份包。覆盖视觉输入、预算、图文对齐、指令与证据、材料更正、采样与重建、视频取帧等。对每份找到同字节的全书声明。包中存在项目许可或来源说明不能证明所有第三方内容都自动继承该许可，仍须按实际输入及发布渠道核查。

## 另外 62 张为何在包内找不到相同文件

- **24 张重建拼图**。读取 first-stage-reconstruction.zip，按[原导出顺序](part16-first-media.py)反向拆分网页拼图，逐行对齐训练 216 张、开发 72 张和组合留出 96 张。每组有输入、AE、KL 的后验代表值与四次抽样、VQ 等八组图，共 3,072 张小图。核对打包数组转换出的像素及网页记录中的逐张像素摘要。
- **10 张局部图**。8 张卡片按[原始坐标记录](../resolution-lab-supplement-v1/report.json)核切片，2 张表格图按[材料视图记录](../../labs/114-multimodal-evidence/results/bundle-v1/catalog.json)中的框、最近邻变换和白色补边核对，均一致。前者未把展示时的放大倍率当成图像来源分辨率。
- **27 张程序图表**。Lab108 两张来自 B1、B2 各三个种子的训练轨迹。每个种子分别有 3,000 和 4,000 条损失记录，按[原程序](part16-denoising-media.py)每 100 条计算均值。本轮重绘与两份现用 PNG 文件相同。另用独立临时目录运行 16 份早期作图程序，含两次版本后缀的附加运行，得到 25 份结果，其中 23 份和原文件字节、解码像素均一致。未重新训练。
- **1 张概念插图**。基础课的[训练与推理插图制作记录](../illustrations-training-inference-review.md)保留工具、[提示词](../illustrations-training-inference-prompt.txt)、命名、尺寸和未指明确切生成模型等信息。本次复核 1,517,495 字节、1536×1024 及已记录 SHA-256，未再次生成。

### 初版图和修订图不能混用

两份旧图没有用现行程序复现出原像素。现有程序即便不加后缀，输出仍与各自的 **v2 PNG** 相同。分别核过[规模图初版](../architecture-scaling-plot-provenance.json)、[规模图第二版](../architecture-scaling-plot-provenance-v2.json)、[路由图初版](../gemini-evaluation-plot-provenance.json)与[路由图第二版](../gemini-evaluation-plot-provenance-v2.json)的输入和 PNG、SVG 输出摘要。初版规模图的脚本摘要与现脚本不同，第二版一致。

[历史审阅](../gemma4-scaling-review.md)记载初版规模图指数缺字，[Gemini 审阅](../gemini-topic-review.md)记载初版路由图标签裁切。本次未覆盖这些旧文件。课程的[规模函数](../../docs/zh-cn/course/09-modern-architectures/scaling-laws.md)和[路由练习](../../docs/zh-cn/papers/gemini-1.md)分别引用修订版 SVG。本轮没有对 SVG 的渲染像素作等价声明。

## 复查环境

[脚本](png-replay-20261227.py)及[逐图回执](png-replay-20261227.json)。该绘图复查使用 Windows x64、CPython 3.13、原字体和本地 Matplotlib 3.10.8。脚本从 [PyPI 的 Matplotlib 3.11.1 文件页](https://pypi.org/project/matplotlib/3.11.1/#files)对应的发布接口取得指定 wheel，核固定摘要，安装到临时目录，仅给早期作图子进程使用。原有环境不变。核查只读输入和预设脚本，不读取用户图片。旧的训练报告若标为按需检出，从当前 Git 提交读取。临时目录及图表、wheel、缓存均已释放。复查时运行两份脚本，不加写入参数。
