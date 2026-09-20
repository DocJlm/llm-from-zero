# 第三编 304–306：资料范围、设计与验证

日期：2026-09-19。仅覆盖本批三章和 lab07，不表示整个第三编或新增参考教材已通读。

## 本批交付

| order | 页面 | 知识依赖 |
|---|---|---|
| 304 | `docs/zh-cn/course/03-math-ml/probability-from-counts.md` | 303 的数组与计算；用计数提出频率/概率、事件、联合/条件、独立/互斥、链式规则、全概率与贝叶斯 |
| 305 | `docs/zh-cn/course/03-math-ml/random-variables-and-distributions.md` | 304 的事件与分布；随机变量、期望、总体/样本方差、标准差、伯努利/类别、密度与 CDF、正态，折叠补充零协方差不保证独立 |
| 306 | `docs/zh-cn/course/03-math-ml/logarithms-entropy-cross-entropy.md` | 305 的期望；指数/对数、bit/nat、自信息、熵/交叉熵、逐条 NLL、零概率、KL 方向及非负性小推导 |

交叉熵基本公式在 306 完成；softmax、logit→概率的稳定实现、对数不等式的导数证明、链式求导与优化留给依赖已满足后的章节。未放未制作页面链接。每章均有 6 个完整展开答案，304→305→306 已接通。

配套文件为 `labs/07-probability/{README.md,requirements.txt,probability_examples.py,check_examples.py}`。README 包括从实验目录运行的两个系统命令组、固定依赖、预期结果、函数边界和三个可自行改动的小实验。

## 已读 Datawhale 资料的使用

math-for-ai 固定提交 `8a73d6b3c037981f575b877c77b7c7eda9ea32cc`。此前全文阅读的记录在基础组 `foundations-003` 等 JSONL；本批不重复增加“已读篇数”。

- 本批再次完整读了 `docs/ch6/ch6_3.md` 的本地文字，核乘法/加法、条件、联合与贝叶斯。原文似然与后验的界限需解释，不能把给定数据后的似然直接称为参数的概率；经验样本频率不自动等于真实概率。
- 复核此前 `ch6_1` 至 `ch6_7` 的逐篇阅读笔记，使用 `ch6_4.md` 的期望、方差、协方差、熵/KL 主题。不是本批重新全文通读全部这些页面。原材料部分公式图与编号缺失已有旧记录，本章关键公式独立写出并手算。
- 采用前面的 Python 练习记录字段含义，但概率章明确另外构造 20 条逐题记录，每条题数为 1；305 另构造四次两题练习。没有把两批不同教学数据暗示成同一场真实实验。

## 新核查的一手网页

以下是实际阅读范围，不把打开入口、工具返回元数据或未读图页算作全文。行号对应本次网页工具解析结果，只用于定位阅读范围，不是源码行号。访问日均为 2026-09-19。

| 来源 | 本次实际范围 | 用于核对 |
|---|---|---|
| [Pishro-Nik：Conditional Probability](https://www.probabilitycourse.com/chapter1/1_4_0_conditional_probability.php) | 正文解析 25–130 行，包括条件定义、骰子/二孩示例、乘法与链式规则；未查看图片/视频，未扩展到全书 | 条件事件概率需为正；使用条件链式分解不要求独立 |
| [同作者：Independence](https://www.probabilitycourse.com/chapter1/1_4_1_independence.php) | 25–60 行定义与前段例子，部分阅读 | P(A∩B)=P(A)P(B)；独立与互斥分开 |
| [同作者：Bayes' Rule](https://www.probabilitycourse.com/chapter1/1_4_3_bayes_rule.php) | 正文 25–62 行公式与低基础比例例子；图未查看 | 从两种联合分解得到后验；本书改用原创练习库误标计数，没有照抄医学例子 |
| [同作者：Variance](https://www.probabilitycourse.com/chapter3/3_2_4_variance.php) | 25–46 行定义、单位与平方差展开，部分阅读 | 方差/标准差单位与 E[X²]−E[X]² |
| [NumPy var](https://numpy.org/doc/stable/reference/generated/numpy.var.html) | 75–189 行接口、参数、Notes 与相关示例，NumPy 2.5 文档 | ddof 默认 0、n−1 的总体方差估计、无偏性与抽样条件 |
| [NumPy Generator.choice](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.choice.html) | 108–208 行参数、返回与例子 | p 归一化、replace、生成器；频率不要求等于指定概率 |
| [Python statistics](https://docs.python.org/3/library/statistics.html#statistics.NormalDist) | 509–575 行 NormalDist、mu/sigma、pdf/cdf 相关部分；非整页全文 | sigma 为标准差；密度与累计概率分别调用，页面版本 Python 3.14 |
| [Python math](https://docs.python.org/3/library/math.html#math.log) | 指数/对数接口 275–328 行，以及 533–534 行 log(0)/溢出行为；非整个标准库页 | log 默认自然底、log2、exp；无效参数不能当零处理 |
| [D2L：Information Theory](https://en.d2l.ai/chapter_appendix-mathematics-for-deep-learning/information-theory.html) | 教材 1.0.3；436–579 行自信息、熵及性质；794–846 行 KL 定义/性质；849–944 行示例；944–1074 行交叉熵、目标类别索引与 NLL。其余未系统阅读；图未检查 | p 加权、q 给对数分数；CE=H+KL；每个条件输入单独预测；原例实现疑点见下 |

曾打开随机变量章节入口，但没有读到其完整正文，未将它作为本批已读依据。最初尝试的非 www 域名、错误条件概率路径不可访问；正文引用已经使用上表可访问的实际 URL。

### 不能照搬的地方

Pishro-Nik 条件概率页用“P(B)=0 表示永不发生”解释有限例子。这个说法不能不加限定地推广到连续变量。本书 304 限定有限计数，305 单独解释连续单点概率为零并不表示实际不能出现。

D2L 旧代码里 KL 使用绝对值和 nansum，又把从正态分布抽出的带负值数列直接传作概率数组。排序后的随机样本并不因此成为合法概率质量函数；取绝对值/忽略 NaN 会遮住错误。本书未采用这段实现，原创函数显式检查归一化、符号、有限数与支持集，验证方向和零概率。

D2L 同页开头以 2 为底谈信息量，而交叉熵代码采用框架默认自然对数。两种定义只差比例，但教学不能混报单位。306 每个手算、接口和输出分别注明 bit、nat 和每条平均。

该网页还残留 PyTorch 没有内置 nansum 的旧注释。本批没有据此写当前 PyTorch 行为，也没有实际运行上游三框架代码；只核数学定义与相关实现逻辑。声明的通读范围不包括整本 D2L 或全部补充资料。

## 原创内容与边界

- 用 20 条明确构造的记录区分频率、等概率抽取这些记录的真实概率，以及对未来数据的估计。复习/答对相关没有写成已确认因果。
- 在同一个 2×2 表上手算条件、联合、边缘、独立检验与贝叶斯，分母变化可直接计数。
- 用练习库 9/108 的误标例子说明低基础比例；未使用真实模型性能或医学建议。
- 方差先解释完整四条，再解释独立同分布且方差有限条件下的 n−1。枚举两次伯努利抽样的四种结果，展示无偏是重复抽样的平均性质。
- 连续密度用 0–0.5 的均匀分布手算矩形面积，明确高度可大于 1。CDF 差写成 a<T≤b，另说明离散端点的区别。
- 熵、CE 与 KL 手算用 p=[0.75,0.25]；四行逐条预测另给标签和索引，不用总体标签比例冒充条件预测的损失。
- 所有数值是定义计算、人工分布抽样或原文概念核查，没有真实语言模型调用、训练日志、吞吐或显存实测。

## 实际验证

运行 `python -X utf8 research/reading/math-foundations-probability-validate.py` 通过，报告保存在同目录 `math-foundations-probability-validation.json`。

- 12 段正文 Python 在独立命名空间执行，警告提升为错误；没有前一段遗留变量才可运行的问题。
- 18 个练习答案已人工核算；脚本检查其折叠块存在与结构平衡，不把“答案块存在”冒充证明答案正确。
- lab07 的 16 组 unittest 通过：联合/条件、贝叶斯、零条件组、非法计数、独立/互斥、方差 n/n−1、枚举无偏、单位/缩放、密度区间、对数下溢、熵/CE/KL、非法分布、标签/形状、零目标概率、重复样本不改平均损失、采样计数守恒。
- 正文 CE 函数另外检查零权重、目标概率为零、非法分布与维度；逐条 NLL 用乘积的负对数独立核对。
- lab 演示在仓库根目录和实验子目录均执行成功；README 修改第四行预测后的损失增量 ln(0.6/0.51)/4=0.040630 已核算。
- 已检查单 H1、围栏/折叠平衡、本地正文相对链接；不运行会修改共享目录的 catalog/build。
- 实际版本为 Python 3.12.10、NumPy 2.5.2。沿用前批已核查固定 NumPy 版本的 Python ≥3.12 约束；不声称它为最新版。

未运行 macOS/Linux shell 命令或新建环境联网安装；未测任意巨大数值稳定性；未检查本批一手参考网页中的图和视频。主代理负责整站构建、导航、搜索、数学渲染、图片和移动端验收。

根代理已通读三篇初稿，并生成、查看及插入两张原创数学图：305 概率质量/密度对照、306 固定 p 的交叉熵曲线。图脚本与数值记录由根代理维护（`research/plot-probability-foundations.py`、`research/reading/probability-figure-values.json`）；本子任务未独立查看图片。最终网页中的图表可读性由根代理验收。
