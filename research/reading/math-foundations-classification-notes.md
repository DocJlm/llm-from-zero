# 第三编 310–311：分类、稳定损失与实测记录

日期：2026-09-19。范围仅包括本批两篇、lab09 与对应证据；不表示泛化、全部指标或数学编完成。

## 最终文件

- `docs/zh-cn/course/03-math-ml/binary-classification-logistic-regression.md`，order 310，id `course-binary-logistic-regression`。
- `docs/zh-cn/course/03-math-ml/multiclass-softmax-cross-entropy.md`，order 311，id `course-multiclass-softmax-cross-entropy`。
- `labs/09-classification/classification.py`：数据、特征、稳定损失与梯度、训练、验证、日志 CLI。
- `labs/09-classification/check_examples.py`：19 组有针对性的检查。
- `labs/09-classification/requirements.txt`：NumPy 2.5.2。
- `labs/09-classification/README.md`：环境、输入输出、函数约定、配置、基线、实际日志与边界。
- `research/reading/math-foundations-classification-validate.py`、`math-foundations-classification-validation.json`。
- 正式复核记录：`math-foundations-classification-binary-stable-run-20260919/{history.csv,run.json}`、`math-foundations-classification-multiclass-run-20260919/{history.csv,run.json}`，均在本研究目录下。

正文两篇每篇 6 道练习及完整折叠答案，8 段 Python 均可独立运行。先修为 309→310→311，未写尚不存在的下一章链接。没有改共享导航/config/build或其他正文。

## 资料阅读边界

本批没有重新泛读整批 Datawhale 教程；使用此前已经逐篇实际读完的材料及对应台账：

| 来源 | 既有记录 | 用于本批 |
|---|---|---|
| thorough-pytorch `source/第三章/3.6 损失函数.md`，提交 `4fe55664dc6b37dd32d551a96e317a61ba69e83e` | `foundations-003.jsonl` 已全文读正文和代码；未运行所有框架示例 | BCE/CE 的输入约定、不能二次 softmax、KL/CE 标签方向、reduction；本批实际代码完全原创 NumPy |
| math-for-ai `docs/ch5/ch5_2.md`，提交 `8a73d6b3c037981f575b877c77b7c7eda9ea32cc` | `foundations-003.jsonl` 全文；307–309 批次局部重读记录另在 | 偏导与链式规则、梯度形状；sigmoid/BCE 推导逐项原创展开 |
| math-for-ai 第 8 章似然与第 12 章分类输出讨论 | `foundations-005.jsonl` 逐篇已读 | 分类分数、概率与标签不同；不以 sigmoid 输出自动保证校准 |
| D2L 1.0.3 `22.11.5 Cross-Entropy` | 前一概率批次已读解析 944–1074 行完整正文与代码，记录在 `math-foundations-probability-notes.md` | 目标类别索引、独热与交叉熵；本批未把同页所有未读内容标为已读 |

新增一手接口为 [NumPy logaddexp](https://numpy.org/doc/stable/reference/generated/numpy.logaddexp.html)，页面 NumPy 2.5，2026-09-19 打开并读完主文定义、全部参数/返回、See also 描述与示例（网页解析 165–216 行）。没有读取侧栏链接的其他接口或相关页全文，不把整站当已读。该接口页主文没有需要判读的图表。

文档定义 log(exp(x1)+exp(x2))、广播与标量返回；另注意 where=False 且未提供已初始化 out 时可能留下未初始化位置。本书没有使用该 where 路径；稳定 sigmoid 先切出布尔子集再计算指数，避免把两侧危险表达式都求值。

已有 CS231n 局部反传和 D2L 阅读只按历史真实范围使用，不添加新的“全篇通读”声明。本批对所有公式、手算与原创执行结果核对，不复制参考材料的实验分数。

## 任务与数据

关键词列固定为概念线索、数学线索、代码线索；数的是每组出现了几种指定子串，重复片段不重复计数，英文先转小写。三组词与完整 12 条文本、原类别、划分保存在主脚本与每次 run.json 中。

九条训练文本每个原类别 3 条，三条验证文本每类 1 条。二分类把代码映射为 1，其他为 0；三分类保留原始 0/1/2 顺序。验证不进入 fit，全部训练完成后才回看保存的参数。

这是构造数据与人工特征，不把文本分类成功解释成模型理解了语义。验证表达与训练非常接近，部分特征相同；同时给出同特征、不同意图的反例。

根代理指出初稿的“为什么”包含“什么”，使原反例并非同特征。已修改为：

1. 请用 Python 代码解释计算过程。
2. 请解释不用 Python 代码计算的原因。

实际编码均为 [1,1,2]；正文、lab 检查与批次验证脚本都实际核验。另加测试确认“为什么”本身会命中“什么”，不靠语义猜 substring。正文补清代码索引 0/1/2 与数学 x1/x2/x3 的对应。

## 公式与数值选择

310 从 z=xᵀw+b 到 sigmoid，再从 BCE 对 p 的导数乘 sigmoid 导数推到 p−y。实现限定硬 0/1 标签，采用 s=1−2y：

- 损失 logaddexp(0,s*z)。
- logit 梯度 s*sigmoid(s*z)，数学上等于 p−y。
- 好处是 z=50、y=1 时仍能保留约 1.93e−22 的正损失和负梯度，不必先做两个大数相减或 1−1。
- 对 ±1000，错误自信样本的有限损失保留为 1000；正确样本的极小损失可下溢为 0。

311 从 L=logsumexp(z)−z_target 直接求导得到 p−onehot；另在折叠中给 softmax Jacobian。稳定计算按每行减最大值，直接保存对数概率，避免 softmax 下溢后再 log。极端 [1000,−1000,0] 且真实类别 1 的损失为 2000。

不使用 clip、nan_to_num、删 NaN 或概率加 epsilon。mean/sum 的梯度与损失使用同一尺度。X/W/b 形状分别为 (n,d)/(d,C)/(C,)；检查含 d=2、C=3 的非方权重矩阵，防止恰好都是 3 时漏掉转置错误。

当前实现只处理浮点范围可表达的中间结果；不承诺任意接近 float64 上限的两数差或整批求和永不溢出。无穷、NaN 和坏形状会被拒绝或触发明确数值错误。

## 实际训练与日志来源

两模式均全零初始化、学习率 0.3、全批量平均交叉熵、400 次更新、float64、没有随机采样。正式复核命令：

```text
python -X utf8 labs/09-classification/classification.py --mode binary --output-dir research/reading/math-foundations-classification-binary-stable-run-20260919
python -X utf8 labs/09-classification/classification.py --mode multiclass --output-dir research/reading/math-foundations-classification-multiclass-run-20260919
```

这些目录已经由对应命令实际产生，不应再次用同路径运行期待覆盖。

| 模式 | 初始训练损失 | 第 400 步训练损失 | 验证损失 | 验证准确率 |
|---|---:|---:|---:|---:|
| binary | 0.693147 | 约 0.033777 | 约 0.003927 | 1 |
| multiclass | 1.098612 | 约 0.056719 | 约 0.014612 | 1 |

二分类基线代码概率为训练比例 1/3，验证 BCE 约 0.636514、准确率 2/3；三分类基线为均匀分布，验证 CE 为 ln(3)、准确率 1/3。并列时二分类 p≥0.5 判正，多分类 argmax 选首个最大值，约定写入配置。

每个正式目录有 401 行 CSV，保存每一步参数，JSON 保存原数据、关键词、顺序、转换、配置、库版本与差分检查。默认脚本不写文件；新目录独占创建，已存在时返回错误，不覆盖旧记录。

另保留 `math-foundations-classification-binary-run-20260919`，这是最初使用 logaddexp(0,z)−y*z 公式产生的真实试跑，未覆盖。正式结果引用随后改用带符号稳定公式的 binary-stable 目录，验证统计不混入早期目录。两者在这些中等 logit 的教学运行上打印结果一致，但实现对极小正确损失的保留不同。

## 验证与未检查范围

`python -X utf8 research/reading/math-foundations-classification-validate.py` 已通过，结果在 `math-foundations-classification-validation.json`：

- 8 段正文 Python 独立执行，运行时警告提升为错误；两段 400 步训练输出与保存结果的舍入值一致。
- 12 个练习解答人工核算；脚本另检折叠结构，不将块存在误当答案证明。
- 19 组 lab 检查：子串特征、相同特征意图反例、稳定 sigmoid、单条更新、BCE/softmax 手算、±1000、z=50 极小损失差分、平移不变、两类 softmax 与 sigmoid 对应、mean/sum/重复批次、独立前向公式梯度、矩阵梯度、训练下降、基线、验证隔离、标签/形状/非法数、CLI保存。
- 对两套正式历史共 802 行，按行读取参数与保存数据，在这些中等 logit 上用独立的直接概率公式重算训练/验证损失与准确率，通过明确浮点容差。
- CLI 在临时新目录实际保存，重复路径返回码 2，历史 CSV 字节不变。
- 单 H1、围栏、折叠、存在的相对正文链接通过；311 练习 4 的数学/代码分隔符错配按 root 审读意见已修复。
- 实际环境 Python 3.12.10、NumPy 2.5.2。未在 macOS/Linux shell 执行安装命令；未重新联网安装环境，未跑 GPU 或外部模型。

根代理已全文审读两章。全站构建、公式/表格/移动端、搜索由根代理负责，本记录不提前宣称页面验收完成。

根代理独立审读 lab 后发现无符号标签问题：校验接受 np.integer 时，uint8 的 1−2y 在正标签上可能回绕。现先检查范围，再统一转 int64；新增 int8/int32/uint8/uint32/uint64 与 int64 结果完全一致的检查，并拒绝超范围 uint64 后才允许转换。默认数据原本就是 int64，因此默认实际训练与已保存历史不变；旧日志没有改写。
