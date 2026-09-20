# Lab50：线性注意力、Delta与KDA状态

本实验从正特征的归一化加权平均出发，对照显式前缀计算、状态递推和独立标准库算术；再对照KDA误差修正、转移矩阵与块内下三角求解。没有训练语言模型、下载权重、访问API或测量GPU性能。

输入先写入 `fixture.json`，随后才运行。两条序列，每条六个物理位置；每条五个有效位置，中间有padding，并各自包含两篇独立文档。C=2、M=3，一个头；手算三位置的原始输入与全部门参数都在文件内。

## 运行

本批检查环境固定Python3.12.10、PyTorch2.8.0+cpu。只用标准库与PyTorch；不需要NumPy和CUDA。本实验使用CPU float64单线程。已有对应环境时直接运行，不必重装。

若单独创建环境，可先安装Python3.12，再执行：

```bash
python -m venv .venv-lab50
```

Windows PowerShell激活命令是 `.venv-lab50\Scripts\Activate.ps1`；macOS/Linux是 `source .venv-lab50/bin/activate`。本实验固定的 `+cpu` wheel采用PyTorch官方CPU索引，适用于索引提供该Python/平台wheel的环境；不把Windows/Linux的这条wheel约定当Apple Silicon通用安装命令。安装语法沿用本书既有2.8CPU固定环境记录，Mac读者应按PyTorch官方平台安装方式选择匹配wheel，再核实际版本。

在项目根目录：

```bash
python -m pip install -r labs/50-linear-state/requirements.txt
python -X utf8 labs/50-linear-state/linear_state.py
python -X utf8 labs/50-linear-state/check_examples.py
python -X utf8 labs/50-linear-state/verify_saved.py
```

第一条程序默认只打印摘要，`output_dir` 为 `null`，不写文件。检查程序默认也只输出结果。验证器默认读取随实验保留的 `runs/cpu-fixed-v2/`，不覆盖它。

如需保存另一次结果：

```bash
python -X utf8 labs/50-linear-state/linear_state.py --output-dir your-new-run
python -X utf8 labs/50-linear-state/verify_saved.py your-new-run
```

`your-new-run` 相对于当前工作目录，必须不存在。脚本内部始终从自己的目录找到fixture，因此也可在别的目录用完整脚本路径运行。CPU小张量已足够；换GPU既不是完成条件，也不会让这组Python机制代码代表融合内核的速度。

## 文件和数据

- `linear_state.py`：原创建模实现，三路前向与程序报告、状态身份检查、JSON保存。
- `oracle.py`：不导入Torch/NumPy/主程序的逐元素算术、目标函数和中心差分。
- `check_examples.py`：19组行为/数值检查，包含468坐标差分、完整输出Jacobian、真实临时文件恢复与异cwd/拒覆盖。
- `verify_saved.py`：独立重读保存的fixture/report；先核两个检查点的schema、模式、映射、epsilon、dtype、输入/程序SHA和KDA不含z的约定，再用标准库复算输出、最终状态、两个检查点前缀、探针loss及468坐标梯度。
- `runs/cpu-fixed-v2/`：最终真实CPU输出，含原fixture副本、`report.json`、两份位置3检查点、`checks.json`、`verification.json`（含标准库Fraction精确三步分数）。
- `runs/cpu-fixed-v1/`：保留的作者早期输出，不由当前验证器默认读取。该版通用状态容器还为KDA带了无用的全零z；v2去掉它，让实际保存的核心状态与6个数的账本一致。所有有效输出/梯度和fixture未改，未覆盖旧报告；v1代码身份因此与当前主程序不匹配，当前加载器会拒绝它。`program-used.py`保存逐字节匹配旧报告SHA的历史主程序，仅作追溯，运行入口仍是实验根目录的当前程序。

两个成员的文档编号分别为 `[10,10,-1,10,11,11]` 与 `[20,20,20,21,-1,21]`。有效布尔掩码独立保存；`-1`只用于padding。一个文档可跨padding继续，但不能在另一篇已开始后再出现。新文档先清零，再写入当前键值；padding不更新、不读出，输出零。

线性模式Q/K在positive条件下已经是正特征；ELU条件先将fixture中Q/K减2，再用 `ELU(x)+1`。完整比较各自使用相同epsilon（0或1e-6），不把两种epsilon结果当应当相同。

KDA的raw q/k分别为fixture Q/K减1.5，做L2归一化；q另乘 `1/sqrt(2)`，v为fixture V/3。beta、logalpha、非零初态直接取文件。非零初态属于每条序列的首文档；后文档从零开始。梯度核查包含raw q/k的归一化链式法则、v、beta、logalpha、初态的全部132坐标。

输出含B×T×M个数。用来检验反向的目标是

`0.5 * sum_valid((output-target)^2) / (10*3)`，其中 `target[b,t,m]=(1+b-2*t+m)/10`。

只有10个有效位置，共30个有效输出标量。padding不进入分子或分母。这个目标是导数探针，没有训练、准确率或语义能力含义。

## 真实结果与解释

三步手算输出为 `[2,0,1]`、`[6/7,12/7,1]`、`[10/12,19/12,16/12]`。正式结果的KDA三路、四种分块在输出/末态/梯度上的最大差为约1.11e-16；独立标准库KDA中心差分最大误差约1.85e-11。

正特征线性差分误差约1.78e-10以内。ELU条件含恰好为零的raw输入；ELU在零点C1连续、二阶导不连续，固定h=1e-6的中心差分最大误差约1.37e-8。最初统一4e-9容差的检查失败；保留h和数据，确认边界后仅对ELU差分采用2e-8容差。主实现间的代数等价容差仍为2e-12。错误和修复过程写入维护笔记，没有换种子或抹去失败。

线性2694个禁Jacobian条目、KDA误差式与UT各3828条均为0；合法依赖有非零控制。这里的条目是“每个输出标量对各个输入标量”的偏导，覆盖未来、跨批成员、跨文档和padding。初态梯度另外纳入全部梯度/差分比较，不混入时序禁路径计数。

调序反例的正确状态为 `[[-0.124,-0.3664],[-0.332,2.7448]]`，错误次序与它最大差0.504。标量alpha下只核两个线性状态算子的可交换性，加法写入保持相同；不声称整个含写入更新可以随意换序。

核心数值状态：单头线性S/z共8个float64（64字节）；单头KDA S有6个（48字节）。B=2分别128/96字节。这不含元数据、投影权重、输出、训练计算图及其他混合层的KV，不能写成全模型内存。

## 恢复边界

检查点保存cursor、每个成员的current_doc、seen_doc_ids、doc_valid_count、S/z、模式/映射/epsilon/dtype，以及原fixture与程序SHA。来源身份在fixture内，fixture SHA绑定它；不把报告自身SHA放进报告，避免循环依赖。报告另记录独立oracle SHA。

cursor=3表示物理位置0/1/2已处理，下一位置是3；当前文档是10/20，有效计数2/3。加载核配置/输入/源码身份、形状、有限数、前缀元数据。这里的输入SHA对应实验目录中的固定fixture文件；标准入口从这份fixture构造运行时张量。`checkpoint`不接收此前参与计算的任意Q/K/V，因而不能证明调用者没有改过那些张量，也不重算状态；独立验证器另外复算保存的前缀状态。SHA用于核对版本，不能单独证明状态由相同输入和规则产生。

独立审校后，验证器补齐了检查点配置检查，避免错误的epsilon等元数据仍被报告为通过。`runs/cpu-fixed-v2/`及其历史验证记录保留原字节，数值没有重写；新检查记录在`research/reading/linear-state-repair-validation.json`。报告追踪主程序、oracle与fixture身份，新的验证记录另外保存当前验证器SHA。原验证器和README的逐字节副本在`research/reading/linear-state-repair-before/`，仅供追溯；当前默认入口仍核验v2报告。

连续6位置与真实磁盘3+加载+3计算相同。JSON恢复不保存自动求导图，不支持跨这个磁盘边界反向；内存分块没有detach，另外核完整梯度。这里没有训练优化器/RNG需要恢复，不承诺异步服务、多卡或其他精度的位级一致。

## 常见错误和未覆盖范围

- `no positive finite key denominator`：有效查询分母非正或非有限，检查输入映射和极端舍入；epsilon不把空历史变合法。
- `document cannot reappear`：本接口管理连续文档流，不管理多请求交错状态表。
- `checkpoint identity/config mismatch`：程序、fixture、模式或其他条件已变；不要删检查来接续旧状态。
- `output directory already exists`：选择新的目录；正式输出拒覆盖。
- `KDA requires nonzero q/k`：有效向量不能归一化为单位向量；padding向量会先替换成不参与计算的安全值。
- `UT Gamma underflow`：这份UT只为温和小输入写出等价关系，不是生产长上下文稳定kernel。独立反例保留 `exp(-1001)/exp(-1000)` 的0/0风险。

只完成单头机制，不含投影训练、FFN、短卷积、输出门、MLA混合层、语言生成、任意mask、GPU融合算子或性能基准。没有在通读来源之外增加论文“已读”数量。原始论文/代码版本见fixture和课程元数据；所有实验Python为本书原创，未复制第三方实现。
