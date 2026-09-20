# 实验 09：从二分类到三分类

同一批中文提问，先判断是不是代码请求，再区分概念、数学、代码。文本与标签是原创教学数据，特征为三组手工关键词的命中种数。程序运行真实 NumPy 训练，不调用语言模型；这个例子不用于测量真实文本理解能力。

对应正文：

- [二分类与 sigmoid](../../docs/zh-cn/course/03-math-ml/binary-classification-logistic-regression.md)
- [多分类与稳定 softmax](../../docs/zh-cn/course/03-math-ml/multiclass-softmax-cross-entropy.md)

## 准备与运行

从仓库根目录进入 `labs/09-classification`。使用 Python 3.12 或更新版本，固定依赖 NumPy 2.5.2。安装需要联网，之后脚本完全离线。

Windows PowerShell：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 check_examples.py
.\.venv\Scripts\python.exe -X utf8 classification.py --mode binary
.\.venv\Scripts\python.exe -X utf8 classification.py --mode multiclass
```

其他兼容 Python 版本可替换第一行的 `-3.12`。已经有兼容环境时，可以复用；安装与运行应使用同一个解释器。

macOS/Linux：

```bash
python3 --version
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -X utf8 check_examples.py
./.venv/bin/python -X utf8 classification.py --mode binary
./.venv/bin/python -X utf8 classification.py --mode multiclass
```

第一行确认版本至少为 3.12。检查脚本应显示 `Ran 19 tests` 与 `OK`。如果导入失败，先检查解释器与依赖是否属于同一个环境，不要把自己的文件命名为 `numpy.py`。

## 数据和特征可逐项复核

`classification.py` 的 `RECORDS` 列出九条训练、三条验证文本，以及 id/text/label/split。原始类别顺序是 `["概念","数学","代码"]`，标签为 0、1、2。二分类模式明确转换成“原标签是 2 时为 1，否则为 0”。

`KEYWORDS` 的三组分别为：

1. 什么、解释、含义。
2. 计算、概率、矩阵。
3. 代码、python、报错。

每组数的是出现了几种指定子串。同一关键词重复不多计，英文先转小写；没有分词或语义判断。“为什么”包含“什么”，因此也会命中第一组。训练特征 `X` 为 `(9,3)`，标签 `y` 为 `(9,)`。

这些规则没有从验证目标里学习参数。验证文本不参与梯度，但它们与训练数据很相似，部分特征向量也相同；三条上的高准确率不能代表真实部署效果。

两个意图不同的句子也可能得到同一特征：

```text
请用 Python 代码解释计算过程
请解释不用 Python 代码计算的原因
```

两者都为 `[1,1,2]`。检查脚本真正计算并断言了这个等式；这个分类器无法找回特征没有保存的信息。

## 训练配置与预期输出

两种模式都从全零参数开始，用学习率 0.3 执行 400 次全批量更新。没有随机初始化或抽样，计算使用 float64。

二分类有 3 个权重和 1 个偏置；三分类有 `W.shape==(3,3)` 与 `b.shape==(3,)`，共 12 个参数。每一步损失按训练记录数平均一次。

| 模式 | 初始训练损失 | 第 400 步训练损失 | 验证损失 | 验证准确率 |
|---|---:|---:|---:|---:|
| binary | 约 0.693147 | 约 0.033777 | 约 0.003927 | 1 |
| multiclass | 约 1.098612 | 约 0.056719 | 约 0.014612 | 1 |

二分类验证代码概率依次约为 `[0.001764,0.005487,0.995496]`。三分类每行按概念、数学、代码排列，预测分别为概念、数学、代码。打印舍入到六位，实际日志保留更多精度。

基线由训练类别频率给出。二分类固定代码概率 1/3，阈值 0.5 下全判其他，验证准确率 2/3、损失约 0.636514；三分类固定每类 1/3，损失为 ln(3)，并列时选首个类别，验证准确率 1/3。

这些数值来自当前构造数据的实际计算。验证准确率第 1 步就达到 1，后续损失仍可下降；这反映概率继续变化，不代表又解决了更多验证样本。

## 稳定损失与梯度

`stable_sigmoid` 对正负输入分开取指数，避免计算 exp(1000)。对浮点极值只允许指数下溢到零，不把溢出或 NaN 静默替换成看似合法结果。

二分类严格使用整数硬标签 0/1，令 `s=1-2*y`，单条损失为 `logaddexp(0,s*z)`，logit 梯度为 `s*sigmoid(s*z)`。它们分别与 BCE、`sigmoid(z)-y` 数学等价，但正确且自信时不需要大数相减。对于 `z=50,y=1`，损失与梯度的绝对值仍可保留约 `1.93e-22`。

多分类沿每行减最大值，损失直接用目标对数概率，不从可能已下溢的概率再取 log。`[1000,-1000,0]` 的真实类别若为 1，损失接近 2000，有限；梯度为概率减独热标签。

两种损失函数均支持 `reduction="mean"` 和 `"sum"`，损失与梯度用同一尺度。训练默认 mean。实现不使用概率截断、不删除 NaN，也不额外平均类别轴。

## 保存真实记录，不覆盖旧运行

默认运行不写文件。需要保留结果时，指定一个不存在的新目录：

Windows：

```powershell
.\.venv\Scripts\python.exe -X utf8 classification.py --mode binary --output-dir runs/binary-400
.\.venv\Scripts\python.exe -X utf8 classification.py --mode multiclass --output-dir runs/multiclass-400
```

macOS/Linux：

```bash
./.venv/bin/python -X utf8 classification.py --mode binary --output-dir runs/binary-400
./.venv/bin/python -X utf8 classification.py --mode multiclass --output-dir runs/multiclass-400
```

每次产生：

- `history.csv`：从第 0 步到最终步的训练/验证损失、准确率和当时参数；400 次更新产生 401 行数据。
- `run.json`：完整文本/标签/划分、关键词表与编码规则、类别顺序、初始化与配置、参数排列、最终结果、基线、NumPy 版本和数值梯度检查。

CSV 中 parameters 列是 JSON 数组。二分类依次保存 `w[0:3],b`；三分类先按行展开 `W`，再保存 `b`，此约定也写入 run.json。每行分数可以用这一行的参数重新计算。

输出目录已存在时拒绝覆盖，换一个目录即可。不要把旧目录改名后误称为新一次运行；保留参数与数据才能比较结果。保存文件使用 UTF-8，读取 CSV 后应再用 `json.loads` 解析参数数组。

## 值得自行对照的改动

**改变步数。** 加 `--steps 1`，观察验证准确率已经很高，但交叉熵仍远高于第 400 步。仅用准确率无法看见概率的这些变化。

**核对 reduction。** 对同一批输入分别计算 mean 与 sum，九条样本时总和损失与梯度都应是平均的 9 倍。别把每条三类也算进平均分母。

**加入规则没保留的信息。** 用上面的两个同特征句子调用 `features`。给它们相同参数后，预测概率必须相同；若想区分意图，需要改变表示或任务，而不是声称增加步数能弥补。

**检查类别轴。** 对多分类 logits 每行分别加一个常数，概率和损失应不变；换成每列加不同常数则一般会改变。检查脚本覆盖了前一种不变性，并检查每行梯度和接近零。

## 排错与实验范围

标签必须是 `(n,)` 的整数数组。`(n,1)`、浮点标签、负编号、超过类别数的编号、空批次、NaN 与无穷值都拒绝。通过范围检查后统一转为有符号 int64，避免 uint8 等无符号标签在 `1-2*y` 中回绕。特征是 `(n,d)`，参数形状必须匹配，代码不通过反复 reshape 猜测意图。

数值梯度在多个参数位置、不同步长、特征数 2 而类别数 3 的例子上检查，避免刚好都是 3 时掩盖转置错误。另以中等 logits 的直接概率公式核对稳定损失，以及二分类与两类 softmax 的对应关系。

训练函数不接收验证数据。验证分数是对已完成参数历史的回看，不用来提前停止；测试也检查改变验证标签不会改动训练参数。真实模型选择还需要更完整的验证/测试设计。

数据很小，CPU 足够；不需要 GPU、网络模型或付费 API。日志用于复查当前运行，尚未实现完整续训状态。更大数据上的速度、概率校准、复杂语言能力不在这个实验中测量。
