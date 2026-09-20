# Lab 12：手工两层表示、Tensor 与自动求导

对应 [401 两层表示](../../docs/zh-cn/course/04-neural-networks/two-layer-representations.md)、[402 Tensor](../../docs/zh-cn/course/04-neural-networks/torch-tensors.md)、[403 自动求导](../../docs/zh-cn/course/04-neural-networks/autograd.md)。

本实验在 CPU 上检查具体数值与行为。XOR 权重由人直接给定，**没有训练 XOR 模型**；回归部分只执行一次真实参数更新，没有长训练轨迹。输出保存这两个范围标记，避免把表达能力展示当成训练结果。

## 环境与安装

固定 Python 3.12、NumPy 2.5.3、PyTorch 2.8.0。实际检查环境是 Python 3.12.10、NumPy 2.5.3、torch 2.8.0+cpu。

在课程虚拟环境中，用同一个 Python 执行安装与运行。先检查：

```bash
python -c "import sys; print(sys.executable); print(sys.version)"
```

Windows/Linux CPU：

```bash
python -X utf8 -m pip install numpy==2.5.3
python -X utf8 -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
```

macOS Apple Silicon：

```bash
python -X utf8 -m pip install numpy==2.5.3
python -X utf8 -m pip install torch==2.8.0
```

[官方历史版本页](https://pytorch.org/get-started/previous-versions/)提供 2.8.0 的系统安装分支。本实验只需 torch，不需 torchvision/torchaudio。Python 3.12 的该版本 macOS wheel 为 arm64；没有把它承诺为 Intel Mac 的安装方案。

NumPy 2.5.3 的包元数据要求 Python>=3.12，torch 2.8.0 要求>=3.9；两者组合以 Python>=3.12 为准。这里固定 3.12 进行检查。

`requirements.txt` 记录两项固定依赖；Windows/Linux 应先按上面的 CPU 索引安装 torch，再按需检查固定依赖，避免让默认索引替你选择不同构建。不要为了运行这个 lab 全局升级其他课程实验的版本。

若使用项目根目录已有的虚拟环境，但没有激活，可以直接运行。Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/12-torch-basics/torch_basics.py
.\.venv\Scripts\python.exe -X utf8 labs/12-torch-basics/check_examples.py
```

macOS/Linux 对应 `./.venv/bin/python`。已经激活环境时，两条命令中的解释器可写 `python`。

运行只用 CPU，并在当前实验进程将 PyTorch 计算线程设为 1。没有网络调用、外部数据、GPU 或付费 API。

## 原始输入和手工参数

XOR 原始四点顺序固定为：

```text
X = [[0,0], [1,0], [0,1], [1,1]]
y = [0,1,1,0]
W1 = [[1,-1], [-1,1]]
b1 = [0,0]
W2 = [[2], [2]]
b2 = [-1]
H = relu(X @ W1 + b1)
Z = H @ W2 + b2
prediction = Z[:,0] >= 0
```

输入、权重和运算使用 float64，标签为 int64，全部位于 CPU。参数和原始点随结果完整保存。

期望计算：

- 激活前 `[[0,0],[1,-1],[-1,1],[0,0]]`。
- 隐藏表示 `[[0,0],[1,0],[0,1],[0,0]]`。
- 分数 `[-1,1,1,-1]`，预测 `[0,1,1,0]`。
- 形状为 `(4,2) → (4,2) → (4,1)`。

连续输入时，这组参数计算 `2*abs(x1-x2)-1`。它只是在四个二值点上符合 XOR，不代表学习出了真实的连续分类规则。

## Tensor 行为检查

独立小矩阵使用 0–5、0–11 的顺序数值，便于核对每个元素：

- `torch.from_numpy` 与可写的 float64 数组共享存储；`torch.tensor(array)` 和 `clone` 的数值独立。
- 默认条件下从 CPU Tensor 调用 `numpy()` 也共享存储。
- 只测试受支持输入，不尝试通过 Tensor 写入只读 NumPy 数组；这种写入官方不支持。
- 2.8 的负步幅 NumPy 倒序切片转换会被拒绝，先 `copy()` 后可转换。
- `(2,3)` 表转置成 `(3,2)`，步幅由 `(3,1)` 变成 `(1,3)`；本例直接 `view(-1)` 失败，`reshape(-1)` 按转置后的逻辑顺序复制。
- `(3,4)` 表每隔一列取一次，得到形状 `(3,2)`、步幅 `(4,2)`；非连续，但可以共享存储 view 成一维。这避免错误概括“非连续就不能 view”。
- `to` 或 `contiguous` 在无需转换时可能返回原对象；需要独立副本应明确使用 clone。

这些观察只覆盖所列具体布局，不把一个例子的 data_ptr 比较当成所有张量的别名判定算法。

## 自动求导检查

| 算例 | 输入与规则 | 结果 |
|---|---|---|
| 链式法则 | w=2，u=3w+1，loss=u² | loss49，u梯度14，w梯度42 |
| 两条分支 | x=2，loss=(x²+3x)² | loss100，梯度140 |
| 梯度累积 | 同一x=2，分别新建x²计算图 | 梯度4、8；清零后4；设None后4 |
| detach | x=2，a=x²，loss=a+a.detach() | 值8，梯度4 |
| clone | x=2，a=x²，loss=a+a.clone() | 值8，梯度8 |
| 多输出上游贡献 | x=[1,2]，q=x²，上游[1,3] | 梯度[2,12] |
| 回归首步 | x=[1,2,4,5]，y=[3,5,8,11]，w=b=0 | loss54.75，梯度−50、−13.5 |
| 首步更新后 | 学习率0.05，在no_grad中更新 | w2.5，b0.675，新loss3.093125 |

ReLU 在 0 的反向结果为 0，是本实验 PyTorch 2.8 的实现约定。数值差分核查使用光滑函数点，不把不可导点的差分与该约定混为一谈。

梯度累积演示每次重新前向建立新图；另有检查确认对需要已释放中间记录的平方图再次反传会报错。没有通过普遍开启 retain_graph 来绕过错误。

## 保存完整输出

默认只打印摘要。需要保存时，提供一个尚不存在的新目录：

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/12-torch-basics/torch_basics.py --output-dir runs/torch-basics-example-01
```

生成 `report.json`，包括原始输入、手工权重、中间表示、存储/形状结果、手算与自动梯度、首步前后参数、版本及脚本 SHA-256。保存的是计算输出，没有虚构训练曲线。

已有目录直接报 `FileExistsError`，不覆盖任何旧结果。再次保存时换新目录。JSON 中的微小浮点尾数，例如 3.093125000000002，不表示理论公式改变；比较使用适当容差。

## 23 组针对性检查

`check_examples.py` 覆盖：

- 手工 XOR 与独立 NumPy 运算一致，连续延伸与非法输入边界。
- 仿射四角恒等式与两层合并；去掉 ReLU 的结果。
- dtype/device/shape、错误广播、类型不匹配与 item 多元素错误。
- NumPy 双向共享、复制、负步幅边界。
- 转置与 reshape 不同、具体 view 失败/成功、修改后的别名行为。
- 叶张量、中间 retain_grad、类型转换后的非叶状态、整数不能求导。
- 链式/分支手算与中心差分；ReLU 零点约定。
- 梯度累积清理、重复反传生命周期、detach/clone/no_grad 的区别。
- 叶参数原地更新的约束、回归首步、带上游向量的反传。
- 新目录保存、拒绝覆盖与默认不生成结果文件。

仿射反证是正文里的数学证明；代码检查几个具体权重的恒等式，不冒充对无限实数参数的穷举证明。习题答案也依靠人工推导与审读，不以折叠容器数量代替正确性检查。

## 排错

**ModuleNotFoundError。** 打印 sys.executable，确认安装与运行的解释器相同。

**NumPy/Tensor 改一边，另一边也变了。** 先查是否用了共享转换或视图；需要快照时明确复制。

**参数 grad 是 None。** 检查是否需要梯度、是否为叶张量、是否真的与损失相连、是否刚清空；不要直接把 None 解读为零导数。

**第二次梯度变大。** 确认是否有意累加，是否在下一次独立更新前清理旧梯度。

**反传报原地修改或图已释放。** 检查更新是否处于 no_grad、是否改动了反传仍需要的共享值、是否重新前向计算；不要靠 .data 绕过检查。

