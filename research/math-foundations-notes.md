# 第三编 301–303 制作与核查

日期：2026-09-19。范围只包括从表格到张量、NumPy 数组、点积与矩阵乘法三章及 lab05；不表示整个第三编完成。

## 数据与教学选择

沿用现有 Python 课实际使用的字段 `id/learner/question_count/correct`，三条原创记录为 `[10,8]`、`[10,6]`、`[5,4]`。此前设计表中“笔记的手工特征”仍可留给主题分类；这三章不忽然更换成另一套未经介绍的文本 schema。

301 保持标准 Python 即可执行，从字段顺序到轴语义，再到 `(2,3,2)` 两轮记录。分开解释二维向量与二维数组，数学下标从 1、代码索引从 0，以及空表、缺席与零题的区别。

302 用 `axis` 指定被合并轴，避免“按行/按列”的歧义；明确整数赋值截断、数组与列表的 `*` 不同、视图与副本、reshape 与语义独立。以 `(3,1)-(3,)` 得到 `(3,3)` 展示合法但错误的广播。

303 从实际错题数 `[1,-1]` 权重引入点积，再给输入/权重/输出各轴。另用两条三特征记录手算 `2×3 @ 3×2` 的四个元素，三个循环逐项对应求和。明确线性与仿射，范数/距离及单位、零向量余弦边界；高级内容不提前扩成完整线性代数。

## 既有全文资料怎样用于本批复核

不是新增加的“已读数量”。以下资料此前已经全文阅读，记录在 `foundations-002/003/004/009.jsonl` 等基础组台账：

| 来源 | 固定版本/路径 | 本批用法 |
|---|---|---|
| Datawhale math-for-ai | `8a73d6b3c037981f575b877c77b7c7eda9ea32cc`；`docs/ch2/ch2_2.md` | 本批再次阅读全文，核矩阵乘法单元素式、相邻维度、转置；没有照用原文的“一定不相等”式措辞 |
| 同上 | `docs/ch2/ch2_7.md` | 本批重查开头至前 80 行的线性定义与表示段；其余既有全文记录仍在，不把局部重查重记为全篇新阅读 |
| 同上 | 第 3 章内积、范数/距离、夹角；518 页整书既有笔记 | 核对欧几里得长度、点积与方向、零向量无余弦方向；本批没有重新全文读书或重看全部图页 |
| powerful-numpy | `3da1c9c2c19d6f018607a85c4fa795b5d63c97c1`；`src/introduction/ch-all.ipynb` | 采用先数组后统计的教学顺序；已有完整 Notebook 记录复核，避免旧 API、axis 措辞、reshape/resize 与目标损失问题 |
| 同上 | `src/introduction/CheatSheet.md` | 本批重查速查表相关条目；不沿用 `matnul/aixs` 拼写与不完整复制说明 |

## 当前 NumPy 官方接口核查

2026-09-19 打开官方 stable 文档（页面标识 NumPy 2.5），核查本章实际使用的定义、参数、Notes 和相关示例。这个列表表示接口核查，不把整站、全包源码或未打开的链接算作通读。

- https://numpy.org/doc/stable/user/absolute_beginners.html ：数组/轴含义、shape/ndim/size/dtype，索引与一维、行、列形状。
- https://numpy.org/doc/stable/user/basics.broadcasting.html ：右侧轴对齐、相同或一方为 1；输入无需实际复制，结果仍消耗存储。
- https://numpy.org/doc/stable/reference/generated/numpy.mean.html ：axis 与 keepdims；整数输入均值默认 float64。
- https://numpy.org/doc/stable/user/basics.copies.html ：基本切片视图、高级索引读取复制、赋值与读取区别。
- https://numpy.org/doc/stable/reference/generated/numpy.reshape.html ：元素总数、一个 `-1`、默认 C 索引顺序与视图/副本。
- https://numpy.org/doc/stable/reference/generated/numpy.matmul.html ：2D、1D 临时轴、前置批次广播与标量不接受。
- https://numpy.org/doc/stable/reference/generated/numpy.transpose.html ：1D 不加轴、nD 默认反转轴顺序。
- https://numpy.org/doc/stable/reference/generated/numpy.linalg.vector_norm.html ：向量长度默认平方和开根；axis；不混用矩阵范数。
- https://numpy.org/doc/stable/reference/generated/numpy.testing.assert_allclose.html ：rtol/atol、形状检查、标量例外；本批使用同形数组与显式绝对误差。
- https://pypi.org/project/numpy/2.5.2/ ：固定实验版本要求 Python >=3.12。页面已显示还有 2.5.3，正文不声称 2.5.2 为最新版；沿用既有实测版本保证本批可复核。

正文与例子均原创，不复制上游段落与图。数学推导用本项目数字独立计算。说明中的引用接口行为和手算结果分别有文档与执行证据。

## 交付文件

- `docs/zh-cn/course/03-math-ml/tables-vectors-matrices-tensors.md`，order 301
- `docs/zh-cn/course/03-math-ml/numpy-shapes-axes-broadcasting.md`，order 302
- `docs/zh-cn/course/03-math-ml/dot-products-linear-maps.md`，order 303
- `labs/05-array-shapes/{README.md,requirements.txt,array_shapes.py,check_examples.py}`
- `research/reading/math-foundations-validate.py` 与 `math-foundations-validation.json`

## 检查范围

25 段正文 Python 逐段独立运行；样本打印输出与手算逐项对照。lab05 演示在仓库根目录运行通过，又从 lab 子目录执行验证，12 组有针对性的 unittest 通过，含不同矩阵形状、空/单记录、坏字段、意外广播、复制、按轴求和、参数共享、仿射零输入和批次与单轮一致性。

运行环境版本只记录于维护 JSON，不进入读者硬件配置。macOS/Linux shell 命令未在对应系统实际运行；不标成跨系统实测。没有训练模型、没有 GPU/速度基准、没有虚假学习效果。

根代理已经通读三篇、完成 390px 移动端顺序跳转并报告公式零错误。按根代理反馈，301 首表已改短中文列名并加 `compact-numbers` 容器，字段名移到表后；该视觉修改的最终复验仍由根代理完成。未改共享配置、全站生成目录或部署状态。
