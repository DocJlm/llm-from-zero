# 实验 08：检查梯度，再训练一条直线

从手动反向传播走到两参数回归。程序在 CPU 上执行真实的小数组计算，使用六条明确构造的练习用时数据，不调用大模型、不访问外部数据，也不产生模拟训练日志。

建议顺序：

- [导数与梯度](../../docs/zh-cn/course/03-math-ml/derivatives-and-gradients.md)
- [链式法则与计算图](../../docs/zh-cn/course/03-math-ml/chain-rule-computation-graphs.md)
- [线性回归与梯度下降](../../docs/zh-cn/course/03-math-ml/linear-regression-gradient-descent.md)

## 运行完整例子

Python 至少为 3.12；依赖固定为 NumPy 2.5.2。进入 `labs/08-gradient-regression` 后执行以下命令。安装依赖需要联网，之后脚本可离线运行。

Windows PowerShell：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 check_examples.py
.\.venv\Scripts\python.exe -X utf8 gradient_regression.py
```

如果已安装其他兼容版本，将 `-3.12` 换成实际版本。已有兼容环境也可以复用，安装和运行应使用同一个解释器。

macOS/Linux：

```bash
python3 --version
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -X utf8 check_examples.py
./.venv/bin/python -X utf8 gradient_regression.py
```

第一行确认版本至少为 3.12。检查脚本应报告 `Ran 17 tests` 与 `OK`。它先核对手算、数值梯度和错误边界，不用“损失下降了”代替梯度正确性检查。

## 数据与配置都在哪里

`gradient_regression.py` 的 `RECORDS` 明确列出编号、题数、目标分钟数、划分：

| 划分 | 题数 x | 目标分钟数 y |
|---|---|---|
| 训练 | [1,2,4,5] | [3,5,8,11] |
| 验证 | [3,6] | [6,12] |

这六条是编写的教学值，不是采集到的学习者记录。模型预测 `w*x+b`，参数顺序固定 `[w,b]`；损失为每条残差平方的平均。所有计算使用 float64。

默认参数从 `[0,0]` 开始，学习率 0.05，执行 600 次全批量更新。没有随机初始化、随机切分或随机抽样。第 0 行对应更新前，第 600 行对应完成 600 次更新后，因此完整历史有 601 行数据。

主要输出：

```text
step w b train_mse validation_mse
0 0.0 0.0 54.75 90.0
1 2.5 0.675 3.093125 9.118125
10 2.01018 0.635107 0.199964 0.463881
100 1.917348 0.984673 0.163429 0.390822
600 1.900001 1.049998 0.1625 0.3825
最小二乘参数： [1.9  1.05]
均值基线的验证 MSE： 14.0625
数值梯度检查：通过
分支例子的损失与导数： (100.0, 140.0)
```

打印时舍入到六位小数。平台的浮点运算可能存在极小差异，检查使用容许误差，不要求保存文件逐字节相同。

验证 MSE 0.3825 只说明这两条构造验证记录上的误差。验证集不进入 `fit`；训练函数完成后，`attach_validation` 才评价每个已保存的参数位置，既不修改参数，也不根据验证值决定停止。

## 保存的是这次执行产生的记录

默认运行只在终端显示结果，不写文件。需要保存时，加一个新的输出目录。

Windows：

```powershell
.\.venv\Scripts\python.exe -X utf8 gradient_regression.py --output-dir runs/lr005
```

macOS/Linux：

```bash
./.venv/bin/python -X utf8 gradient_regression.py --output-dir runs/lr005
```

新目录中会出现：

- `history.csv`：每次实际计算的 `step,w,b,train_mse,validation_mse`，不补插值、不生成不存在的更新。
- `run.json`：六条原始教学记录、学习率、步数、初始化、参数顺序、损失定义、数值类型、NumPy 版本、最后一行、最小二乘参数、基线和数值梯度校验结果。

目录已经存在时，脚本拒绝写入，不覆盖旧结果。再次运行请换名，例如 `runs/lr005-repeat`。CSV 和 JSON 都使用 UTF-8；字段是机器可读名称，文字解释保存在本 README 与课程中。

## 三个值得做的对照

**1. 一步走太远。** 把学习率改成 0.2，只运行一步：

```text
gradient_regression.py --learning-rate 0.2 --steps 1
```

这行展示脚本及参数，请在前面加上对应系统的虚拟环境 Python 命令。预期训练 MSE 从 54.75 增加到 837.59。方向来自正确梯度，但步幅过大。如果持续训练到溢出，程序会报告数值错误，而不是把无效数写进“成功”日志。

**2. 多条路径共享一个变量。** 找到 `branch_loss_and_gradient`，它计算 `(x**2+3*x)**2`。在 `x=2` 时，两条贡献为 80 和 60，相加得到 140。可先在自己的副本里把第二个 `+=` 改成 `=`，检查脚本应失败；这比只看训练曲线能否下降更容易定位错误。

**3. 改单位，保留预测。** 比较 `1.9*x+1.05` 与 `(1.9/100)*(100*x)+1.05`，预测相同。但若放大输入后仍从零参数用原学习率训练，梯度和更新尺度会改变。检查脚本展示：输入乘 100 后，原步长的一步损失超过十亿；标准化只从训练集拟合统计量，再映射回原坐标时，可得到同一最小二乘直线。

这些对照改变的是实现或优化条件，不用来声称某个学习率适合其他数据。

## 接口与排错

`regression_loss_and_gradient(theta,x,y)` 接受 `theta.shape==(2,)`、`x.shape==y.shape==(n,)`，且 `n>0`。它拒绝二维列数组与一维数组混用、空数据、无穷值和 NaN，防止广播后默默算出 `(n,n)` 个误差。

`central_gradient` 使用独立正负参数副本，每次只扰动一项，原参数保持不变。步长需为正的有限数；小到浮点输入不变时会报错。这个函数检查数值近似，不保证任意函数在检查点可导，尤其不能把 `abs` 在零处的中心差分零当成导数存在。

`fit` 的所有梯度使用同一份旧参数，算完才更新整个参数向量。历史中的每条训练损失都可以用同行的 `w,b` 和原数据重新计算。`steps=0` 允许只检查初始化，不会执行更新。

数值检查采用多个参数点和两档步长，另用前向多项式检查分支导数。若失败，先检查平均的分母、参数顺序、残差方向和分支累加，再考虑浮点误差；不要直接增大容差。

任务仅有两个参数与几条记录，CPU 已足够。增加记录可继续使用相同接口，但不应把这个数组规模的耗时外推到大模型。脚本不提供完整续训状态恢复；保存历史用于复查这次计算，后面的训练工程章节再处理更复杂的检查点约定。
