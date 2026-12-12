# 第 11 步被选中，文件里装的也是第 11 步吗

2026-12-13。网页、程序与读者包输入 `b696345c1fe70c1f43faf13763e5f1762ac566d6`。第 410、411、1608 节连到第四编实验包。起点是[两份音频作业的保存路径和补齐对照](../reading/leedl-hw4-20261213.md)，另查了[回归作业的验证集尾批](../reading/leedl-hw1-20261213.md)。书中继续用原创九条练习请求和手写数字，实验包不含上游课件、Notebook、录音或训练权重。

## 看文件里真正的值

[训练器](../../labs/17-training-diagnostics/train_topics.py)在入选时原本就做深复制。此次保留训练器和文件格式，增加[独立重放检查](../../labs/17-training-diagnostics/check_selection.py)和[第 411 节中的保存方式切换](../../docs/zh-cn/course/04-neural-networks/checkpoints-and-resume.md#choose-and-resume)。每一步按相同数据和更新方案重新训练。入选时分别立即序列化、独立复制和保留引用。随后每步都把引用序列化再加载，与当前参数逐项比对。立即序列化与独立复制相符，引用随梯度更新一起变化。

| 停在第几步 | 按规则选哪一步 | 复制后命中数 | 仅留引用后命中数 | 仅留引用的交叉熵 | 59 个参数值中已改变的个数 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | 11 | 3 | 3 | 0.4957 | 0 |
| 13 | 11 | 3 | 2 | 0.3980 | 48 |
| 17 | 11 | 3 | 3 | 0.1232 | 48 |
| 48 | 11 | 3 | 3 | 0.0030 | 49 |

[逐步对照](../../docs/.vitepress/theme/data/topic-storage.json)与[实际验证轨迹](../../docs/.vitepress/theme/data/topic-checkpoints.json)显示，48 个停点中有 3 个刚选出最佳模型，第 1、4、11 步。其余 45 个停点均有权重变化。第 13、14 步连答对的题数也变了，另有 43 步只看答对题数发现不了差异。交叉熵与命中的变化方向也可能不同。早期汇总检查误读了最后一份 13 步短跑记录，得到 9 次。发现后改为完整 48 行，另从两份网页数据与运行历史重算，三类合计 48。

- [读者包完整重跑](topic-storage-five.json)在 Windows x64 的 Python 3.12.14、PyTorch 2.8.0+cpu、NumPy 2.5.3 环境中进行。新包 34 个成员，原有训练脚本不变，另增两份程序和三处说明改动。五个实验各跑 23、27、27、19、19 项检查，合计 115 项。48 步连续训练与 17 步后新进程接续得到相同模型、动量、历史和最佳副本。训练期间不提供留出题。最后的独立进程只读入选模型及约定的表示程序和留出题，结果仍为 5/6，多数类基线 2/6。
- [第二轮解包与故障检查](topic-storage-cpu.json)另按实际新包测试。丢掉第 11 步权重换成同样答对三题的第 17 步、转置矩阵、改变数据类型、改写一个偏置或缓冲值、修改历史中的顺序、分数、步号或随机种子等 15 项均被拒绝。第一次尝试中两种不同改动被同一个字段的笼统提示拦下。细分形状、类型与数值后重打包，五个实验与新增检查均重新执行。另查不存在的运行目录。
- 复查时先用[既有五项驱动](part04-project-replay.py)的 `check()` 产生结果，保存为临时目录 `tmp/topics-cpu-20261213/five-fixed.json`，记录副本见上。该环境将 pip 安装到该临时目录 deps 的 NumPy 轮子放入 Python 搜索路径，轮子摘要取自同目录的 pip 报告 numpy.json。[新检查程序](topic-storage-cpu.py)用到这两份本地运行文件。只需查验已提交的结果时，可以在仓库根目录执行 `python -B research/first-edition-review/topic-storage-confirm.py`。它核对本次固定输入、报告与网页数据之间的关系，不代替重新训练或浏览器操作。

## 让补齐位置分别进入两次计算

[第 1608 节](../../docs/zh-cn/course/16-multimodal/audio-inputs.md#same-two-frames)新增两帧算例，[第 410 节](../../docs/zh-cn/course/04-neural-networks/validation-modes-and-regularization.md#change-neighbor)解释为什么评估模式不会固定裁切和批次宽度。[Lab16 程序](../../labs/16-validation-checkpoints/padding_check.py)使用单头、单位投影的注意力，另用标量指数和加法重算。总宽度从 2 到 32，五种有限补值和四种处理方式，共 620 种组合。最大绝对差约 2.13 × 10⁻¹⁴。默认补零、宽度 4 时，四种做法还检查了 48 个偏导，中心差分与自动求导的最大绝对差小于 2.6 × 10⁻¹⁰。另查 5 份无效长度和 4 组命令行无效输入。这些值只说明算子行为。

## 两版网页的实际操作

- [普通版](topic-storage-browser-normal.json)与[分包版](topic-storage-browser-pages.json)各核 134 组状态。在 390 像素宽度，两种保存方式均用键盘走完 48 步。320、1280 各核指定的 8 个停点与两种方式。三档宽度另核初始状态和第一次切换。两版各核 16、19、22 像素字号、两次跨章节定位、表格、命令、两条搜索以及两种宽度的收藏与段落返回。两版各下载六次第四编包，全部与 CPU 检查用包一致。[汇总](topic-storage-checked.json)另核两版九对截图的 SHA-256。实际查看了 320 深色引用、390 浅色复制和 1280 浅色引用三张控件截图。
- [637 项测试](topic-storage-test.json)通过。[普通构建](topic-storage-build.json)与[本地分包](topic-storage-stage.json)完成，仍有大于 500 kB 的分块提示。两站各 554 页、13,093 处站内链接，[9,512 个小节、20,717 个公式节点](topic-storage-index.json)。新增小节之外的标题层级和逐页算式序列与上一轮一致。[726 组搜索](topic-storage-search.json)的命中集合和前 16 位顺序一致，41,670 个分值存在微小差异，最大绝对差小于 7.28 × 10⁻¹²。
- [196 个下载包](topic-storage-downloads.json)核对 824 处相对引用。[实际点击与布局](topic-storage-verified.json)包含站内 167 包、[本地模拟的 29 件独立附件](topic-storage-release.json)。[归档回读](topic-storage-payload.json)与[第二次打包及 748 个本地地址](topic-storage-urls.json)对回相同摘要。6,244 件站点文件去掉两份 .gitignore 后为 6,242 件，合计 800,764,041 字节。传输包验证在独立临时目录完成，没有向线上上传预演包。
- 本次本地预览根为 `topic-storage-20261213`。4319 对应 normal，4320 对应 pages-vEmIW3/pages。以上检查不包含公开访问或真实 GitHub Release 下载。
