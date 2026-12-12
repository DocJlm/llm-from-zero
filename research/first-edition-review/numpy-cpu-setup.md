# 安装完成后，先走一次张量转数组

2026-12-13，网页和读者包对应提交 `611b021a6ad86919a4c40a58770977721f0a1256`。安装只检查能否导入 PyTorch 会漏掉一种失败。模型刚要保存参数摘要，张量转 NumPy 数组时才发现依赖缺失。[修订前的单变量对照](numpy-cpu-comparison.md)在七个位置复现了这一点。下面记录用新说明、实际下载件和新环境做的第二轮检查。

## 哪些文件变了

- Lab122 的第二版 ZIP 是[配对程序](../../labs/122-capability-project/pair_answers.py)按整包 SHA-256 验证的输入。保留这 538 个文件和原 ZIP 字节。旧 `START.txt` 没有列 NumPy，安装补充在[网页](../../docs/zh-cn/labs/capability-project.md)和[仓库说明](../../labs/122-capability-project/README.md)。单独拿到旧包仍需看补充。
- 另外六份包沿用首版发布前的路径。以 `41025d71f` 中的旧包为底本。对比 4,425 个同名成员，差异为六份 README、四份依赖文件、三份包内清单和一份 START。其余 4,411 份解压内容逐字节相同。重打包可能改变压缩率。旧版核查中的摘要不能拿来核对新版。保存了[成员与摘要对应关系](numpy-cpu-pack.json)、[重建及只读检查程序](numpy-cpu-pack.py)，同步核对了六份公开目录校验表的 474 个条目。这里的公开目录指 VitePress 的 `docs/public` 源目录。
- 四份依赖表按 Python 版本选 NumPy。版本要求对照 [2.2.6](https://pypi.org/project/numpy/2.2.6/) 与 [2.3.5](https://pypi.org/project/numpy/2.3.5/)。[3.10 元数据检查](numpy-cpu-setup-cp310.json)仅在 [CPU 轮子源](https://download.pytorch.org/whl/cpu/)和 PyPI 查到 Windows x64 的 NumPy、Torch、Pillow 文件名与摘要。两个源中该版 NumPy 的摘要相同。没有安装或运行 Python 3.10。

## 实际安装与运行

新建 64 位 Windows Python 3.13.7 虚拟环境，起初只有 pip 25.2。从第一份新解压目录依次用 `python -m pip install --only-binary=:all: --no-compile -r <清单>` 读取 Lab139、140、141 的 requirements-cpu.txt 和 Lab150 的 requirements.txt。Lab139 装入 11 个包，含 CPU 版 Torch 2.9.1 与 NumPy 2.3.5。接着两次没有新增，最后添加 Pillow 12.3.0。pip check 通过。各实验共用这个新环境。没有为七份包各建一套环境，也没有逐个重做手工安装。版本、轮子摘要、命令和输出见[记录](numpy-cpu-setup-cpu.json)。

首次试跑沿用单函数检查的 360 秒上限，Lab150 未拿到完整结果。旧目录留下 21 份步骤状态，没有汇总文件。保留该目录。第二次从同一批 ZIP 重新解压到空目录，外层上限改成 2,400 秒，训练与采样参数不变。[执行程序](numpy-cpu-reader.py)逐件核对解压字节，七处自检都打印 `[0 1 2]`。以下来自第二次完整运行。[结果核验程序](numpy-cpu-setup-cpu.py)另比对了命令、失败原因、输出和两端网页取回的文件。

| 实验 | 这次实际核过的范围 |
| --- | --- |
| [122 能力项目](../../docs/zh-cn/labs/capability-project.md) | 基座与适配状态各取前 8 条旧训练题，共 16 次推理、128 批前向、614 步生成，所核对数概率的最大绝对误差均为 0。没有优化更新或调用公开模型。 |
| [139 工作流程](../../docs/zh-cn/labs/workflow-selection.md) | 生成数据、导出请求、做模型检查。新结果与包内 model-check-v2 逐字节相同。 |
| [140 稀疏块](../../docs/zh-cn/labs/sparse-blocks.md) | 生成数据、做模型检查，新结果与 model-check-v3 相同。 |
| [141 音画排列](../../docs/zh-cn/labs/av-layout.md) | 生成数据、做模型检查，新结果与 model-check-v2 相同。没有执行外部视频模型。 |
| [149 索引复用](../../docs/zh-cn/labs/index-reuse.md) | 九个子命令。两步连续训练与一步后重启对齐。12 个请求生成 96 个词元，训练状态、指标、生成状态与输出字节都通过比对。最后一个命令按预期拒绝覆盖。上限仅八个词元，不能据此评价完整作答质量。 |
| [150 单元格](../../docs/zh-cn/labs/faithful-cells.md) | 28 个子命令成功，最后一次向已有训练目录写入时按预期报 FileExistsError。连续六步与先两步再四步相符，目标与草稿各核 347、201 个张量及日志和验证结果。生成与采样检查通过。实际贪心输出的 24 个请求中格式合格 0，整卡正确 0，单元格正确 0/144。没有做完整学习方案或 GPU 训练。 |
| [198 取件卡](../../docs/zh-cn/labs/answer-windows.md) | 重训中心布局、种子 11。最终权重、逐步日志及两份端点分数与包内记录的摘要相同。run.json 只排除训练用时后比对。其余五组本轮未重训。 |

## 从网页回到相同的字节

- [普通构建](numpy-cpu-setup-build.json)、[分包预演](numpy-cpu-setup-stage.json)与 [637 项测试](numpy-cpu-setup-test.json)完成。仍有压缩后超过 500 kB 的分块提示。两版 554 页各核 13,090 处站内链接。另核 [9,511 个标题及 20,717 个公式](numpy-cpu-setup-index.json)，标题层级和逐页公式序列与上一轮一致。[725 组检索](numpy-cpu-setup-search.json)的命中集合和前 16 位顺序一致。39,252 个分值有差别，最大绝对差小于 5.01 × 10⁻¹²。保留三个既有空结果查询。
- [普通版](numpy-cpu-setup-browser-normal.json)和[分包版](numpy-cpu-setup-browser-pages.json)各核七页的 320、390、1280 像素宽度。代码块可独立横向滚到末尾，页面没有横向溢出。逐屏检查使用浏览器和 DOM，另查看普通版 122、150、198 及分包版 139、140、141、149 的 320 像素截图。普通版七包、分包版六个站内包通过链接保存。Lab122 的分包链接另外通过[本地附件预演](numpy-cpu-setup-release.json)回读。七份均与实验运行时的 ZIP 摘要相同。
- [196 个包](numpy-cpu-setup-downloads.json)中核过 823 处相对引用。[文件布局及链接](numpy-cpu-setup-verified.json)核到站内 167 个包、独立 29 件，另排除历史包 20 件。分包版 [6,242 个归档文件](numpy-cpu-setup-payload.json)与[重新打包和 748 个本地地址](numpy-cpu-setup-urls.json)相符。没有上传、公开、发布标签或在线验收。
- 本地目录 `numpy-cpu-setup-20261213` 下，4317 对应 normal，4318 对应 pages-1WgPHS/pages。为保留旧产物，另对两处旧预览中的 [7,286 个文本文件](numpy-cpu-setup-ntfs.json)做 NTFS 透明压缩，前后逐项核对路径、字节数与内容摘要。
