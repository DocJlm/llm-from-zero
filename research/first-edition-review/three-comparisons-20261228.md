# 两次总分相同，测试题的对错能换多少

[复算程序](three-comparisons-20261228.py)固定私有作者 `66fe0817a` 的六页初稿、三个下载包和校验表，[结果](three-comparisons-20261228.json)另外列出修订后六页的摘要。逐页重读了下列三组带读、实验与 18 个自查问题，对照三份 Vue 组件、各包的运行与检查代码，复查与本轮数字有关的论文段落和表格。五份 PDF 对回原清单，页码见下。未重新训练论文模型，也未将局部核读追加为新的全文通读。

## 从两列通过数能推到哪里

[Phi 带读](../../docs/zh-cn/papers/phi-textbooks.md#paired-passes)与[书架卡](../../docs/zh-cn/labs/catalog-neighbors.md#which-cards)。核 [Phi-1 第 7、13 页](https://arxiv.org/pdf/2306.11644v2#page=13)的检查点、相似度定义、表 3 行列和图注，及 [Phi-1.5 第 3、4 页](https://arxiv.org/pdf/2309.05463v1#page=3)的网页配比、ARC-Challenge、BoolQ 与表 3 判分说明。向量距离门槛固定，变的是语法树匹配率。原[笔记](../reading/phi-textbooks-20261114.md)中“哪五道题”的说法容易让人误以为只动了五题。五题是一个子组的净变化。

按[原始转录](../phi-family-v1/pruning-table.json)检查 Phi 两列的 24 个显示百分数，每一个在末位半单位范围内只有一种通过数。在每个组分别枚举由对转错、由错转对的数量，检查重合、只对一次和两次都错的合计。下表的组合数只计算两组的四格**计数**，没有对调题号来扩增。每一行的取值均从下界起每次加二直到上界。

| 阈值 | 原通过 → 重训通过 | 翻转题数的可能范围 | 两组计数组合数 |
| --- | --- | --- | ---: |
| 0.95 | 83 → 83 | 10–86 | 364 |
| 0.90 | 83 → 74 | 13–129 | 875 |
| 0.85 | 83 → 76 | 13–127 | 738 |
| 0.80 | 83 → 74 | 9–129 | 672 |

[交互组件](../../docs/.vitepress/theme/components/PhiPairing.vue)通过两次都答对的数目求其余三项。[单元测试](../../tests/phi-pairing.test.mjs)从另一边枚举失去的通过题数。书架实验从 ZIP 运行全部 15 个阈值与检查程序。3/5 时 E07 在删减后有 T07、T09 两张同为 1/6 的最高分卡，取 T07 仍错。由对变错的是 E04、E06、E08。阈值零会令 E07 交空答案，计分仍然错。

## 配方里写的占比怎样换成训练量

[早期 Granite 带读](../../docs/zh-cn/papers/granite-early.md#code-share)与[印章配比](../../docs/zh-cn/labs/label-mixture.md#largest-gap)。重核 [13B 第 9 页表 II](https://www.ibm.com/downloads/documents/us-en/10a99803c92fdb35)的 300B、400B 行，[3.0 报告](https://github.com/ibm-granite/granite-3.0-language-models/blob/5960b7fb3308588bf5f86348278ec9d6015ab647/paper.pdf)第 2 页两阶段训练量、第 10 页图 4 彩色图例和第 11 页式 6–8 及代理模型预算。图中的紫色先指代码，再指指令。按训练量加权得到 17.5% 和 17.2%，限于配方中的代码类别。图 5 与其余旧核范围见[早期阅读记录](../reading/granite-early-20261114.md)。

实验包用展开的验证目标核 15 个配比，另运行三条评分命令。1/1/2 的候选列最大为票根，差值列最大为借书卡。换成 1/2/1 后最大差下降，最大原始损失上升。显示 1.081142 减 0.745969 得 0.335173，而未舍入的差打印为 0.335174，正文说明了末位的来历。

## 训练、验证与监督目标怎样配对

[Minitron 带读](../../docs/zh-cn/papers/minitron.md#equal-budget)与[通道剪枝](../../docs/zh-cn/labs/label-channel-pruning.md#two-losses)。核 [Minitron v2](https://arxiv.org/pdf/2407.14679v2#page=19)第 2 页表 1、第 6 页线性映射说明、第 17 页表 13、第 19 页表 17、18 的目标、层数和预算。表 18 的 4.2 个百分点属于只用输出分布的两种训练量，等预算下换监督信号则差 0.6 个百分点。与[原有权重形状及消融笔记](../reading/nemotron-minitron-20261114.md)范围分开。

从下载件跑两个校准入口、六个候选、114 个矩阵检查和 36 个梯度检查。重放前核对包中的自动求导脚本与原脚本仅有实验路径调整。在临时解压目录运行单线程 CPU PyTorch 2.9.1，float64 下 24 项损失的最大绝对差约为 1.36 × 10⁻¹⁶。训练标签最小值来自 0、3，验证标签最小值来自 1、2，更新一步前后都如此。未使用 GPU。

运行 `python -B -X utf8 research/first-edition-review/three-comparisons-20261228.py` 需要作者提交、固定 PDF、现有 PyTorch 环境和本次的六页修订。完整输出还会对比 Python 标准输出摘要，改了运行时或后续改稿应先区分输入变化。三个 ZIP 取自 Git 对象，核过现用校验表和包内 CRC，运行后临时目录已释放。
