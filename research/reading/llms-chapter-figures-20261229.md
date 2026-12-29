# 从两幅归一化图查分母，从两条残差线查调用

2026-12-29。范围为 Datawhale 固定仓库中扩展名为 WebP 的 20 份文件。用[核查程序](llms-chapter-figures-20261229.py)按仓库提交取回全部 631,838 字节，核 Git 文件标识、长度、尺寸和逐份 SHA-256。19 个本地引用分布在这两章的主 Notebook 中，另有同目录的 use-gpt。三张生成示意图已经在[生成小节](greedy-rounding-20261229.md)查看并记录，其余 17 张本轮逐张查看。没有把图数算成新读篇数。

[清单与第几格](../manifests/llms-chapter-figures-20261229.json)用从 0 开始的编号，对应[第四章](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/ch04.ipynb)和[第五章](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch05/01_main-chapter-code/ch05.ipynb)。复查了第四章输入和形状、归一化、前馈与残差、生成片段，以及第五章的开头与损失输入，读的是对应段落、代码和相关输出。这次没有重新逐字读完两章，原读记见[第四章](language-batch05m.jsonl#L8)与[第五章](language-batch03a.jsonl#L8)。没有运行第三方代码。

## 第四章的 17 幅图

| 格 | 原图 | 观察与对照 |
| --- | --- | --- |
| 2 | [mental-model](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/mental-model.webp) | 虚框圈出搭结构，下一阶段才接训练循环。右端把有类别的数据与指令数据分开，读图时需要跟踪数据箭头。 |
| 5 | [mental-model-2](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/mental-model-2.webp) | 从底部词元进入嵌入，再经带遮罩的注意力到输出。上面的预期续写不能当作未训练模型已经选中的词。 |
| 10 | [chapter-steps](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/chapter-steps.webp) | 先给骨架占位，再将第 2–5 个部件接入块，最后堆叠。第 11 格中的占位和第 66 格的组装须分开看。 |
| 12 | [gpt-in-out](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/gpt-in-out.webp) | 第一行样本的四个编号与第 13 格一致。图中 768 维向量可看作内部表示，第 14 格打印的返回值已经过输出头，最后一维为 50,257。 |
| 17 | [layernorm](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/layernorm.webp) | 下方五个值进入线性层，归一化的对象是上面的六项。图旁写的方差 0.39 与这一行不符，见下文。 |
| 23 | [layernorm2](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/layernorm2.webp) | 横向取均值得两个数，纵向得六个。图中输入已经压缩到两位小数，第 21 格用原张量计算，有更多有效位。 |
| 33 | [overview-after-ln](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/overview-after-ln.webp) | 勾选骨架与归一化，边注却已经提到完成第 2–4 项。按第 34 格标题，此时才开始前馈部分。 |
| 42 | [ffn](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/ffn.webp) | 从下往上先 768 到 3072，再 3072 到 768。上下两处注释都称第一层，实际收窄是第二次投影。Dropout 画在收窄之后，第 40、43 格可对上。 |
| 44 | [mental-model-3](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/mental-model-3.webp) | 此处 1–4 都已打勾，下一步才引入旁路。与第 33 格对照可见文字先于实作的地方。 |
| 46 | [shortcut-example](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/shortcut-example.webp) | 右图只有前四次加回输入。第 48 格会先比较形状，最后一层从 3 到 1 不做相加。第 50、52 格打印权重梯度绝对值的平均，第一层约从 0.00020 到 0.22。只是两次保存的示例。 |
| 57 | [transformer-block](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/transformer-block.webp) | 两个加号都绕过了相应的归一化。右侧前馈展开图与主图外层都有 Dropout。第 58 格说每条六项，第 59 格实际创建和打印的是两条各四项。 |
| 61 | [mental-model-final](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/mental-model-final.webp) | 勾到第 6 项，留出第 7 项。把“一个块形状能对上”与“嵌入、块、输出头能接上”分成两次检查。 |
| 64 | [gpt](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/gpt.webp) | 图左上标了六行，画出来却是四行。固定版第 68 格输入两条各四项，返回形状为 2 × 4 × 50,257。图中第一行两端的 −0.0055 和 −0.4747 也能对回该格首行。 |
| 80 | [iterative-gen](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/iterative-gen.webp) | 每轮上一次选出的词元被接回，下轮输入多一项。 |
| 82 | [generate-text](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/generate-text.webp) | 右端编号和分数比值的问题见[前一份复算](greedy-rounding-20261229.md)。 |
| 84 | [iterative-generate](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/iterative-generate.webp) | 编号的颜色用来追到下轮输入，示意续写与保存输出分列。 |
| 未在两份主 Notebook 中找到对应本地引用 | [use-gpt](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/use-gpt.webp) | 这里确实有六个编号。相较第 64 格的四项输入，末尾还有 2651、13，右侧也有六行。不能用这张图的输入长度解释第 68 格的返回值。 |

### 哪个分母能算出 0.39

第 17 格图中印出的六个数为 0.22、0.34、0、0.22、0、0。均值 0.13，平方偏差和为 0.111。除以 6 得 0.0185，除以 5 得 0.0222。两者都得不到 0.39。即使每一项允许 0.005 的误差，极差也不超过 0.35，各项与平均值的距离都不超过极差。按较小的分母 5 计算，方差也至多为 $6\times0.35^2/5=0.147$。

另看第 19 格保存的前四位小数，头两项是 0.2260、0.3470。第 21 格打印该行平均 0.1324、方差 0.0231。手算图中已经缩短的数与对未截断张量运算应分开。第 21、25 格用 var 的默认分母，第 29 格的类改为 unbiased=False 并加 eps。第 31 格又改为五维原始输入，因此不宜把两次输出直接放在一起判断。参看 [PyTorch 的方差约定](https://docs.pytorch.org/docs/2.9/generated/torch.var.html)和 [LayerNorm 的计算](https://docs.pytorch.org/docs/2.9/generated/torch.nn.LayerNorm.html)。第 605 课固定同一行，单改检查时的分母。

### 两种脚本里的 Dropout 放在哪里

查了[第四章 gpt.py](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/gpt.py#L138-L208)与[第五章 previous_chapters.py](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch05/01_main-chapter-code/previous_chapters.py#L140-L210)的有关定义和调用。两者均按固定清单核了本地文件标识。前馈内部在第 145、147 行放了 Dropout，外层在第 179、181 行各自对前馈结果再调用一次。前面处理注意力的另一次调用不能数在这个前馈结果上。第四章第 40、56 格也有这两处操作。

再查嵌入。第四章第 66 格和配套脚本定义了 drop_emb，前向相加后直接进入各块。第五章导入的实现第 205 行调用了 drop_emb。只查构造函数会漏掉这个差别。[第 606 课](../../docs/zh-cn/course/06-transformer/decoder-block.md#count-dropout-calls)另用一个标量，分开数独立的两次抽取和重复使用同一张名单。这里没有把这一版的前馈实现当成所有模型的默认设置。

## 第五章的 3 幅本地图

- 第 4 格[阶段图](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch05/01_main-chapter-code/images/img-1.webp)把训练、评估和加载已有权重高亮。与上章第 2 格对读，注意最后装入的公开权重有独立来源。
- 第 6 格[流程图](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch05/01_main-chapter-code/images/img-2.webp)把生成和训练、验证损失连到训练函数。编号从 4 到 6，不能据此推断缺了一段训练。训练后换解码方法可以改变观察到的复述，无法仅凭这一步证明权重里记录的内容减少了。
- 第 14 格[四个位置](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch05/01_main-chapter-code/images/img-3.webp)的上方编号是输入错开一项的期望序列。第 15 格实际指定新增十项，保存的续写不同。又到第 19 格，示例已经是两条各三项的输入，第 21 格实际打印两行、每行三个位置、词表宽 50,257。不要把前图的四行当作这一格的形状。

运行 `python -B -X utf8 research/reading/llms-chapter-figures-20261229.py` 复核本地 Notebook 与清单。加 `--fetch` 需要 Pillow 和网络，将重新读取图像并在检查后释放临时目录。上游原图不进入本项目。本轮没有扩大到两章所有外链或 Notebook 内嵌图形输出。
