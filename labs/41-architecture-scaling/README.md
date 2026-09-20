# Lab41：参数、算量、缓存与规模函数

这个实验先用684参数的原创CPU小模型核对矩阵形状，再做固定预算的函数计算。没有训练语言模型，没有下载模型权重或语料，也没有GPU、网络API或计费动作。

与正文的对应关系：901解释参数/FLOPs/内存分项；902推导固定预算的参数与token分配，比较历史论文的条件。默认函数 `L=1+4/sqrt(N/1e6)+8/sqrt(D/1e6)` 在运行前已写进设计和 `config.json`，其值不是真实训练NLL。

## 环境与运行

正式运行条件：Python 3.12.10、PyTorch 2.8.0+cpu、CPU float64、单线程、种子20260920。实验不导入NumPy；工作区虽有NumPy 2.5.3，它不参与本实验计算。`requirements.txt`只固定所需Torch版本，`verify_saved.py`只用标准库。

已有本项目环境时直接运行，不必修改共享依赖。单独复现可在Windows/Linux x86_64、Python 3.12新虚拟环境使用PyTorch官方CPU轮子：

```bash
python -m venv .venv-lab41
```

Windows PowerShell激活：

```powershell
.venv-lab41/Scripts/Activate.ps1
```

Linux shell激活：

```bash
source .venv-lab41/bin/activate
```

然后安装固定版本：

```bash
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
```

该命令沿用前面PyTorch基础实验已经核过的[官方历史版本安装说明](https://pytorch.org/get-started/previous-versions/#v280)。这里没有扩大到其他系统/设备的实际安装验收，也不需要装CUDA。

在仓库根目录：

```bash
python -X utf8 labs/41-architecture-scaling/budgets.py
python -X utf8 labs/41-architecture-scaling/check_examples.py
python -X utf8 labs/41-architecture-scaling/verify_saved.py
```

第一条默认只打印简要结果，不保存报告。检查程序包含22组算术与行为检查；独立校验器默认复算本仓库随附的 `runs/2026-09-20-cpu-v1`。所有程序按自身文件定位配置，换工作目录也能运行；例如用Python和脚本的绝对路径，不必先切回仓库。

保存你自己的运行时，指定一个尚不存在的目录：

```bash
python -X utf8 labs/41-architecture-scaling/budgets.py --out labs/41-architecture-scaling/runs/my-run
python -X utf8 labs/41-architecture-scaling/verify_saved.py labs/41-architecture-scaling/runs/my-run
```

`--out`路径相对当前工作目录解释。目录已存在会报错，不覆盖旧报告。源码、配置或来源说明改变后，默认正式报告会因SHA不同拒绝通过；需要先审查改动，再另存新运行，不改旧记录冒充同一版本。

## 可以逐项核对的输入与输出

`config.json`保存全部输入。小配置为词表11、位置表8、宽度6、层数2、查询头2、KV头1、键宽4、值宽3、FFN中间宽度12。无bias投影、每层两个scale-only RMSNorm、最后一个RMSNorm，默认Embedding与输出头绑权。注意查询总宽度8并不等于隐藏宽度6。

四份修改的独立参数数：

| 配置 | 参数数 |
| --- | ---: |
| 普通FFN、绑权、1个KV头 | 684 |
| 仅取消绑权 | 750 |
| 默认基础上换同中间宽度门控FFN | 828 |
| 默认基础上改为2个KV头 | 768 |

每份实际创建PyTorch模块，保存 `named_parameters` 的形状与元素数。输入为固定ID数组 `[[0,1,2],[0,3,4]]`，只检查输出 `[2,3,11]` 的形状与有限值，没有将随机初始化logits当语言能力。GQA参考前向中的 `repeat_interleave` 用来展示数学对应，会临时复制K/V；缓存账另按紧凑KV头保存的条件估算，不宣称这段前向已经实现高效缓存。

默认 `B=2,T=8,steps=100` 是算术工作负载，不是实际训练100步。其主要矩阵前向投影19,392 FLOPs，注意力核心7,168，合计26,560；按反向约2倍前向，100步估算7,968,000 FLOPs。直接以独立 `N=684,D=1600` 套6ND为6,566,400。两项的计入范围不同，不要求相等。

默认每缓存标量2字节，对应假设BF16/FP16标量宽度：纯权重1,368字节，紧凑全层全历史KV448字节；FP32参数、梯度、Adam两矩状态四组大张量共10,944字节。实际检查模型是float64，这些2/4字节账是给定精度下的计算，不是进程内存实测。激活、工作空间、分配器和分布式复制未计入。

固定函数预算 `C=6e16` 的解析最优：N约50,000,000，D约200,000,000，函数值2.131370849898476。601点网格最优N约50.119M；独立黄金分割搜索得到x约50.000003。网格/浮点误差应保留，不要把数改成完全相同。

相同函数值下25M模型需要约582.843M tokens。生命周期例按训练6ND、推理2N/token，推理总量约548.53M时抵消更多训练计算；该数不包含实际服务延迟、显存、prefill/decode或质量保证。

## 文件与口径

- `budgets.py`：原创参数计算、实际tiny模块、矩阵标量计数、条件FLOPs/KV账、函数、重复数据算术、只读Lab28对照。
- `config.json`：小配置、工作负载、预设函数、网格、几何衰减和固定Lab28 SHA。
- `sources.json`：三篇原PDF的版本/SHA/实际阅读范围；选取的少量原文数字来源。
- `check_examples.py`：22组检查，含独立手算、实际模块、异cwd、默认不保存、拒覆盖和输入边界。
- `verify_saved.py`：不导入生产程序，按维度重新列矩阵、黄金分割找最优、闭式几何级数复算、CSV与源SHA核验。
- `runs/2026-09-20-cpu-v1/report.json`：实际CPU算术报告，含完整配置/源SHA/参数表/函数与原文算术各自分栏。
- 同目录 `surface.csv`：601点预设函数取值；`config.json`、`sources.json`是该次运行输入快照。

`paper_arithmetic`只复算少量公开事实，不重建论文的原始训练点：Chinchilla舍入N/D与报告预算、附录F不同运算口径；Data-Constrained的舍入模型/token预算和有效D；Kaplan与Chinchilla不同拟合协议下的指数。没有复制上游源码、图或完整表，原PDF仅保存在不提交的参考目录。

Lab28的 `decoder.py` 只读导入，SHA固定为 `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。核对原始bias/LayerNorm/绑权配置的1936与1880参数；不调用其 `main`，不写旧实验输出，不改变旧CPU float64约定。

## 排错与低资源替代

如果 `ModuleNotFoundError: torch`，先确认所用Python是否是安装Torch的环境。完整保存校验只需要标准库，可以先读正式报告并运行 `verify_saved.py`；它复核保存的算术，不会重新创建模型。

`query_heads must be divisible by kv_heads`说明本实验采用等大小分组共享，不是任意两组头数都支持。`length exceeds...`说明本配置的学习式位置表有限；不要把账目计算函数接受大数误认为模型已经支持长上下文。`source differs from pinned SHA`表示只读旧接口发生变化，要检查接口与口径，不应直接关闭校验。

普通整数参数账本身不需要分配对应的大模型。当前默认只分配极小模型；如果要用计算器核大配置，可调用 `parameters/compute/storage`，不要直接用大配置创建 `TinyModel`。函数模型只在有限正数的正常教学范围使用，不是面向任意极端浮点数的通用数值库。

没有GPU吞吐、GPU峰值显存或新增训练效果可以从这份报告中读出。实际规模实验需要另立数据、配置、预算、调度与评价计划，不能以本Lab的函数网格代替训练证据。
