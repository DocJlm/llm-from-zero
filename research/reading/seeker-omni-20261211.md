## 第 20 章的三个检查点，图像位置、历史长度与监督起点

2026-12-11。接续[第 575 页配图](base-figures-20261211.md)的核对。版本固定在 Datawhale [base-llm 的 b46efecd](https://github.com/datawhalechina/base-llm/tree/b46efecd456cde9b3b0a572d289996dd106a1425)，[README 许可段](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/README.md)指向 CC BY-NC-SA 4.0。上游原件留在本地快照。阅读状态不因重复查看而增加文件数。

本次对照[图解与投影示例](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter20/03_simplified_omni.md#L836-L891)、[注意力片段](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter20/03_simplified_omni.md#L985-L1050)、[前向与生成片段](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter20/03_simplified_omni.md#L1117-L1211)。逐行查同版 projector、attention、rope、memmap，另看模型配置、特殊编号、解码块、损失、分块预填充与两段取样等相关源码。正文明确省略了部分实现，下面计算使用同版仓库的 Python 文件，不把缺省片段当作实际运行程序。

[检查脚本](seeker-omni-20261211.py)先核项目中固定的清单和 14 份源文件的 Git blob、大小与 SHA-256。在临时目录载入 11 个配套模块，数据样例只取两个类的 `__getitem__` 方法。CPU 单线程，Python 3.13.7、PyTorch 2.9.1+cpu，随机种子 20261211。第二个新进程用 `python -I -B -X utf8 research/reading/seeker-omni-20261211.py --check` 核到[完整记录](seeker-omni-20261211.json)字节相同。没有取模型权重、运行图像编码器或启动训练。

### 1　两行一共四个位置，还能放错行吗

[视觉特征注入函数](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C20/seeker-omni/seeker_omni/model/projector.py#L4-L31)按行取出整个批次的占位位置，把投影结果也摊成一列。总数相等就逐一相加。先给每行两份一维特征，使用恒等投影。门参数取反双曲正切的 0.5，使实际乘数为 0.5。两行真正要写入的量分别是 1、2 和 10、20。原始嵌入全为零。

| 第 1、2 行的占位数 | 第 1 行实际写入 | 第 2 行实际写入 | 原因 |
| --- | --- | --- | --- |
| 2、2 | 1、2 | 10、20 | 两行都对齐 |
| 1、3 | 1 | 2、10、20 | 总数一致，第二行先收到上一行的 2 |
| 3、1 | 1、2、10 | 20 | 第一行第三处混入另一行的 10 |
| 1、2 | 1 | 10、20 | 总数不同，走逐行分支，第一行多出的特征未使用 |
| 3、2 | 1、2、0 | 10、20 | 逐行只取较小数量，第一行多出的位置仍为零 |

七种占位分布各做了关闭和半开两种门。3、1 的异常例中，第一行输出之和对第二行原特征的梯度绝对值之和为 0.5。门关着时这个量和本次注入的数值都为零，单看初始输出容易漏掉错位。门本身仍可有梯度。模型构造时门参数初值为 0，[端到端入口的新跑分支](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C20/seeker-omni/seeker_omni/steps/e2e/runner.py#L536-L552)又将它填成 1，不能把二者混用。

**结论只到函数的输入边界。** 一图两特征的预期形状是每个图文样本恰有两个占位符。若每行最多两个，总数又等于两倍行数，每行必然正好两个。仅从右端截短一个本来合法的图像区间，不能自行制造 1、3 这样的分布。这里构造的是违反该前提的输入，未发现原训练数据已发生跨样本错写。固定形状的 [memmap 读取](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C20/seeker-omni/seeker_omni/dataset/memmap.py)也不能单凭张量形状证明每行文本里有相同数量的占位。讲课时可先让读者写出行号与行内第几个位置，再检查整批形状。

### 2　历史已有三项，本次两项应该读到哪里

[实际注意力实现](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C20/seeker-omni/seeker_omni/model/attention.py#L58-L129)先拼历史，再按查询头重复键和值，返回未重复的缓存。令查询和键投影为零，值依次为 2、4、8、16、32。所有可见位置等权。前面已经缓存三项，所以本次第一行应对前四项求平均，第二行应对五项求平均。

| 两行的可见范围 | 第一行 | 第二行 |
| --- | ---: | ---: |
| 加上三个历史位置 | 7.5 | 12.4 |
| 直接套左上角三角形 | 2 | 3 |
| 不加遮挡 | 12.4 | 12.4 |

第一行是实际函数的结果，后两行是另设的错误对照。还核过过滤第二个键时的 26/3、58/4，以及只传两个位置的掩码被拒绝。两个查询头只缓存一组键值，单份缓存形状为 1×1×5×2。可对照 [PyTorch 2.9 的 SDPA 约定](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.scaled_dot_product_attention.html)与[右下对齐说明](https://docs.pytorch.org/docs/2.9/generated/torch.nn.attention.bias.causal_lower_right.html)。

随后用真实的两层小配置检查输入两行、每行九个编号、四个查询头和两组键值。改最后一个编号，前八处输出不变。分别在第 5、6、7、8 个编号后停下并接回，保留位置偏移时，后段分数和键值相对整段计算的最大绝对差各不超过 2.99×10⁻⁸。把偏移清零，分数差最小也有 2.16×10⁻⁵。另用[实际预填充入口](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C20/seeker-omni/seeker_omni/model/lm.py#L291-L328)比较不分块与块宽 1、2、4、5、8，图像保护区间均为 [1,5)，两行各追加三个编号，六次结果一致。随机小模型的编号重复，不能评价描述是否有用。

### 3　只有输入没有答案时，损失为零说明什么

[图文取样](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C20/seeker-omni/seeker_omni/steps/e2e/runner.py#L106-L144)先记答案起点，再截断。另核[纯文本取样](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C20/seeker-omni/seeker_omni/steps/e2e/runner.py#L227-L271)屏蔽图像段的行为。用自写的一字符一编号替身，答案为两个字符，之后还有结束标记和换行。这里的长度只属于这个替身。两种取样各跑八种上限，单样本前向，不做反向更新。

- 上限 21 时图文样本只留下一个图像占位。到 23 时图像已完整。上限 21、23、36 都没有保留从零起下标 36 开始的答案，监督数量为 0。
- 上限 37、38 各留下 1、2 个答案字符，损失为有限数，仍没收到结束标记。到 39 才有结束标记，40 和 64 都监督四个位置，含换行。
- [图文损失](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C20/seeker-omni/seeker_omni/model/lm.py#L157-L195)把加权分母限制到至少 1。完全没有目标的图文样本返回 0，纯文本分支的平均交叉熵在本次环境返回 NaN。这里没有模拟同批其他有效样本或额外蒸馏损失。

检查脚本另设了三项针对本例的检查，分别辨认图像区间不完整、没有监督、答案被截。用于教材时，先核实际移位后能参与训练的位置，再核结束边界。只查损失值是否有限会漏掉图文零分母和答案未结束的样例。
