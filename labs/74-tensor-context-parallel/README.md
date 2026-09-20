# Lab74：切开参数与上下文，还能得到同一个结果吗

一个两层MLP的中间特征太宽时，可以让两位逻辑owner各算一半。第一层切出来的是不同特征，要拼接；第二层算出的是同一输出的部分贡献，要相加。把token也分开保存后，输入、输出和bias梯度的归属又会变化。

本实验有两个固定fixture：一个MLP，以及一条4-token因果attention。候选用标准库标量循环和解析反向，参照用独立的PyTorch float64 dense运算与autograd。它们在单进程CPU中核对布局和梯度；没有真实rank进程、通信后端、优化器更新或性能测试。固定输入已完成一次参考运行，原始文件保存在 `results/reference-v1`；下文区分输入的手算关系与保存结果。

## 固定输入与目标

MLP为`X[4,2] → A[2,4] → exact GELU → B[4,2]`，含中间bias `a[4]`和输出bias `c[2]`。所有值写在`config.json`，不随机初始化。目标为`sum(G * Z) / 4`，G也是给定数组，因此真正上游是G/4。

逻辑参数共有22个：A 8、a 4、B 8、c 2；还比较X的8个导数。两owner分别持有A的2列、a的2项和B的2行；c各存一份，所以物理记录里有24个参数数值，逻辑参数仍是22个。

- **dense**：完整输入与权重，一份标量目标，一次autograd。
- **TP**：完整token输入在两owner复制。各片产生输出贡献，求和后只加一次c；反向把各片dX相加。复制输出只是一份逻辑输出的布局副本，不加出两份相同损失。
- **TP+SP**：仍是这两个owner。输入token行先各持两行，再逻辑AG；输出贡献逻辑RS后各持两行，再加本地c副本。反向AG上游行、RS输入梯度；c收到不同token的贡献，需要SUM。

精确GELU采用erf定义，参照明确`approximate="none"`。SP的c梯度手算为rank0 `[0.3125,0.125]`、rank1 `[-0.125,0.0625]`，SUM为`[0.1875,0.1875]`。这些是给定G/4的行和，不是运行成绩。程序只检查已有贡献，不额外执行一次错误AVG网络。

attention固定单头，Q/K/V均为`[4,2]`给定输入，没有投影权重。两query owner各持全局位置`[0,1]`和`[2,3]`，仍要看到所有合法KV。全局因果规则是`key_position <= query_position`，含自身，共10个合法位置；无PAD或空行。

attention目标同样为`sum(G * O) / 4`。dense参照使用一次autograd；CP候选临时拼齐完整KV，按本地query做稳定softmax，保存P后做解析反向。dQ由query owner持有；两个owner对相同全局K/V坐标的贡献求和，再归还原KV owner。共核24个输入导数，没有可训练模型参数或更新。

CP候选显式保留完整KV便于看依赖，不能称为节省内存的ring实现。诊断只从已保存P读出远端合法key的正概率质量，没有再跑一次“各段独立attention”。

## 运行

需要Python 3.10或更高版本，以及项目中已有的PyTorch **2.8.x+cpu** 环境。脚本不会下载数据、安装依赖或联网；实际Python/Torch完整版本、CPU/float64和线程数写入报告。使用安装该版本的解释器运行：

```bash
python labs/74-tensor-context-parallel/run_lab.py run --output labs/74-tensor-context-parallel/results/my-run
```

输出目录必须尚不存在。重新运行应使用新目录并保留旧记录，不覆盖失败包。程序拒绝`-O/-OO`，guard位于其余import和创建目录之前。

```bash
python labs/74-tensor-context-parallel/run_lab.py verify --result labs/74-tensor-context-parallel/results/my-run
```

verify只用标准库核文件SHA、固定来源、保存结构和检查记录，**不导入Torch、不重做F/B、autograd或候选数学函数**。换工作目录时使用脚本与结果的绝对路径即可；源码/配置/合同按脚本所在仓库定位，相对结果路径仍按当前cwd解释。结果文件里的路径不会用于加载代码。

## 一次运行包含多少工作

| 路径 | 完整前向 | 完整反向 | 反向方式 |
|---|---:|---:|---|
| MLP dense | 1 | 1 | autograd |
| MLP TP | 1 | 1 | 标准库解析 |
| MLP TP+SP | 1 | 1 | 标准库解析 |
| attention dense | 1 | 1 | autograd |
| attention CP | 1 | 1 | 标准库解析 |
| 合计 | 5 | 5 | 2次autograd、3次解析 |

“一次前向”是一条完整fixture路径，不是把两owner局部块隐去。报告保存每个局部块和每阶段的attempted/completed。没有预热、扫描、差分、随机采样或更新。

当前解析实现复用前向CDF，参考运行的标准库候选函数实际调用sqrt 5次、erf 32次、exp 42次，attempted与completed相同；它们单独计数。这不统计Torch内部算子的超越函数实现，也不声称整个Torch路径只有这些算术操作。

七组检查覆盖固定输入、MLP数值、MLP归属、attention数值、CP归属、调用预算和保存身份。MLP两候选各比较U/H/Z/L及30个导数，合计142值；CP比较有限raw score/P/O/L及24个导数，共65值，合计207个数值对。容差事前固定为`1e-12 + 1e-10 * abs(reference)`，先检查finite。mask、owner和坐标关系另做结构检查。

## 已保存的参考运行

`results/reference-v1` 使用 Python3.12.10、PyTorch2.8.0+cpu 和 float64。五条路径各完成一次F/B；7组检查通过，207个数值对通过事前容差。MLP两候选142值的最大绝对误差为`2.220446049250313e-16`，CP65值为`5.551115123125783e-17`。0优化器更新、随机抽样、差分与真实通信。

SP的两份dc及SUM与前面手算相符。CP从同次P读取的远端合法key质量：query2约`0.8022241853595719`、query3约`0.5260778685345443`；这些不是新增attention运行。原始完整数组、梯度、owner和比较逐项保留；这份小例的通过不扩大真实后端/性能范围。

参考包已经从另一工作目录用绝对路径完成一次只读verify，未导入Torch或重算F/B。报告时间戳只表示保存过程，不作为benchmark。独立结果审读与后续正文/网站验收记录另存于研究目录。

## 怎样读保存结果

- `input.json`：冻结设计输入的**原始字节**，包含当时的设计状态字段；运行是否完成看报告与manifest。
- `progress.json`：逐路径前向、反向、检查阶段保存的进度。
- `report.json`：完成后与最终progress相同，含完整输入、数组、owner、mask、全部梯度与207项比较。
- `manifest.json`：最后写入的完成标记，绑定输入、report、progress及实际生成源码/配置/冻结合同。
- `failure.json`：异常类型、阶段与traceback；存在时不能作为完整成功包。

看MLP的`owners`、`Z_partial`、`c_partials`及SP的输入/上游AG、输出/dX分片；看CP的`kv_gather`、每query owner的`dK_partial/dV_partial`及归还的`kv_gradient_shards`。raw score只保存有限的未mask分数，因果mask单独保存；内部使用的负无穷不会写成非法JSON。

每条路径先登记pending/running，再调用；未执行路径保留pending和零调用计数，不能把它看作数值结果0。失败时保留已完成路径、当前已可用数组、部分累计值和实际调用成本。未完成阶段中预分配的零及部分累计值不是完整输出；数组的`*_complete`和路径phase状态用于区分。文件系统不能再写或进程硬终止时，不承诺恢复全部内存状态。

README可补充阅读说明，不纳入生成代码的严格身份；Python源码、config和三个冻结合同必须匹配。verify证明已保存字节/记录关系，不是重新独立计算207个数学结果，也不是防恶意重写整包的签名系统。

## 常见问题

- **缺少Torch或版本不符**：确认当前解释器使用项目既定的2.8.x+cpu环境；本脚本不会自动换后端或安装版本。
- **目录已经存在**：换新目录，保留旧包和失败位置。
- **坐标/owner检查失败**：先看全局位置和参数切片，再看误差；碰巧相等的值不能证明归属正确。
- **SP bias差一倍**：检查是否把不同token贡献取了AVG，或把复制目标重复相加；不要先放宽容差。
- **CP后半段不符**：看合法远端KV是否保留、因果mask是否使用全局位置、同坐标KV梯度是否SUM。
- **保存核验失败**：读取具体文件/SHA，不从结果目录导入旧代码来绕过身份检查。

这两份小例不能证明真实通信重叠、内存峰值、任意shape/mask、混合精度、Megatron/TE兼容或分布式容错。没有LayerNorm/dropout/RNG恢复、在线softmax或额外8进程组表实验。来源与完整边界见[研究笔记](../../research/reading/training-systems-tensor-parallel-notes.md)和[固定设计](../../research/reading/training-systems-tensor-parallel-design.md)。
