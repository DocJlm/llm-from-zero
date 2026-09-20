# Lab70 作者静态检查记录

2026-09-20。状态：**静态实现完成，数值未执行。** 此记录不是 CPU 算法验收或 GPU 复现结果。

## 采用的合同与真实阅读

本轮完整阅读以下四份文档，先读完再写实现：

| 文件（均在 `research/reading/`） | SHA256 |
|---|---|
| `training-systems-flash-attention-notes.md` | `bc9282ab2810d5769a86cee6730b3298e9a7e7b5063a383c77d97f674eb5a9eb` |
| `training-systems-flash-attention-design.md` | `6085ce11ac7708aa8da5c8215f9463b0dae7c6267167409ae978d5c40c7aa11c` |
| `training-systems-flash-attention-independent-design-review.md` | `3518047ce076b7344c008be1661052b4472efc4d5d91ea82e876e7a980e1571e` |
| `training-systems-flash-attention-execution-design.md` | `848dc67d560d50ea158f23b3c63758a5b10536abcbf1116aa6559a688494a77e` |

另只读 `training-systems-flash-attention-reading.md` 开头 12 行了解既有台账，不计该文件全文。两篇 FA 论文、官方 CUDA 源码及图表的全文记录属于既有研究，本轮没有重新通读或观看；没有借此增加自己的全文阅读数量。

原研究设计的保存“复算”与第二 cwd “再运行”已按实施补充收窄：只读保存核验不重复 F/B。GPU C2/C4 只保留为未来设计的修订边界，Lab70 没有 GPU 路径。

## 文件身份

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `labs/70-attention-tiles/mechanisms.py` | 10303 | `5b2e12ed68945660f36092987e32311a2d8031fd391c45ebbc1c17f46f2952b5` |
| `labs/70-attention-tiles/run_lab.py` | 20434 | `689be0b1230eda7f60903f963cbdac8136dd760599e62aabaa701c30f562083e` |
| `labs/70-attention-tiles/config.json` | 1535 | `115f40d41ac4e6972663823939d4fc38c72e8a56a93748c2d8eecf4185d4c11b` |
| `labs/70-attention-tiles/README.md` | 8439 | `95a08a4d43af4509ccc72551bbb3df1f5fe33ae732195bd3a022c6ca85562f06` |

生成来源是两个 Python 文件及 config，README 是解释文档。driver 在执行前固定这三个文件及上述四份依据的完整路径、字节数和 SHA；此区分已写 README。数值执行之前如果源码需要修改，应先更新静态身份和交接，不能把这里的 SHA 当作另一个版本。

## 实际做过的检查

仅执行一次标准库静态检查脚本，使用 `.venv/Scripts/python.exe -B -X utf8 -` 读取文本、解析 AST/JSON、核 SHA、统计固定列表；没有 import 任何本实验模块。

结果：

- `mechanisms.py` 222 行、`run_lab.py` 398 行均通过 `ast.parse`。
- 源码无 `assert`；条件失败使用显式异常。入口的 `__debug__` guard 位于参数解析及数值模块加载之前。
- 静态导入清单只有标准库；没有 Torch、Triton、NumPy、random、time。
- config 原字节 SHA 与入口固定 `CONFIG_SHA` 一致；四份设计的 SHA 均一致。
- 从 AST 字面量读取的 PLAN 为 16 项：8 个 dense F、6 个 tiled F、1 个 Jacobian B、1 个 rebuild B。此为计划核对，不是实际调用成绩。
- 从 JSON 数组结构计数得到 Q/K/V 共 38 坐标。三差分坐标和显式五行合法集合与合同相同。
- `verify_saved` 本身没有 import，未引用 exp、F/B 或 `exec_module`。继续静态追读其调用的 `load_config`、SHA/JSON、`source_manifest`、`check_saved_values`、`check_budget`，均未通向机制执行。它会对已保存标量作加乘除、有限性和容差比较，不重算 softmax。
- 最后文件检查确认还没有 `labs/70-attention-tiles/results/` 目录。

上述静态脚本全部通过。期间仅修改未执行的新源码和 README 的说明，没有发生数值失败、修改输入追结果、重试数值调用或生成虚构结果。

## 人工静态审阅的具体内容

### 算法独立性与空行

`dense_forward` 按整行独立计算稳定 softmax，不调用摘要合并。`jacobian_backward` 明确按 k、j 双循环构造完整行 softmax Jacobian，不用 `D=G·O` 公式。`rebuild_backward` 使用既有分块前向的 O/LSE，自行逐块重新算分数与概率，再按 D 公式累加 dQ/dK/dV；没有补做完整前向。

两条路径只共用 mask 判定、缩放定义、零数组初始化等基本约定。mask 的结果另与五份显式合法集合核对。空摘要的 m 为 `None`，先用分支处理空块；整行空直接保持零输出和 null LSE。反向不会把 null 传给 exp，也不会对该行调用未定义 softmax。

前向旧摘要与新块摘要的分子、分母同时乘相同缩放。事件分别复制 before/block/after，防止后来更新把历史日志一并改变。反向 dQ/dK 有 scale，dV 没有额外 scale；共享键的梯度跨查询块累加。

### 输入、调用和检查

两个结构扰动从原 config 分别 deepcopy，不相互叠加。第二个扰动还核第 0 行变为 `[7,-3]`，避免“没有真正改动却全部不变”。合法分数加 1000 只在 mask 成立后进入 score；检查输出不变与 LSE 增加 1000，空行保持 null。

三个中心差分各正负一次、总六次 dense F；它们包含于 14F，不是额外再加六次。反向均复用已有缓存。八组数学检查只使用这些产物；保存身份和实际计数为另两组。没有以“十组检查”代替真实 F/B 成本。

矩阵形状、有效行、有限性、概率和与范围、空行结构、零梯度结构、38 个解析坐标、三个差分容差都有显式检查。有限差分的两个比较共用基线 Jacobian 梯度决定的容差分母。这里只确认代码写出了合同，并未声称运行后误差会通过。

### 保存与失败边界

结果目录使用 `mkdir(exist_ok=False)`，在加载机制和执行 F/B 前拒绝覆盖。先保存原 config、来源清单和初始 report，再做数值调用。每次调用边界先记 attempted、正常返回后立即记 completed；返回后的有限性检查或写盘仍可能失败，不能将 completed 等同于整组验证通过。

已返回案例挂在 driver 的 `cases`，调用内统计对象挂在 `calls`。普通异常由外层保留 current_stage、异常、已有案例、统计和次数；函数未返回的局部数组不承诺全部保存。若写盘本身失败或进程被强杀，此协议不作完整保存保证。程序没有自动重试。

成功后 `artifacts.json` 绑定 config/source_manifest/report；verify 同时比较当前已知仓库源和固定设计，不能从结果目录载入代码。输入目录被转换为绝对路径，来源定位锚定 `__file__`。这些是静态路径检查，尚未在另一个 cwd 执行 CLI。

### 工作集与日志

分块前向只构造当前 Br×Bc score tile；反向只构造当前概率块。输出、梯度、最终摘要副本、事件历史、稠密参照及差分副本另占内存。`max_score_tile_entries` 只是分块的逻辑槽数，反向记录的是重建概率块；稠密路径的该统计为零不代表它不分配整表。README 明确没有实际内存、SRAM、速度或训练效果测量。

## 尚未做的验证

本轮 **0 次 F、0 次 B、0 次 exp/算法数值预演、0 次 CLI、0 次训练/随机/计时、0 次 Torch/Triton/GPU 导入或执行**。AST 成功不证明 runtime、算法、有限差分、保存写盘或 CLI 行为已通过。

下一步由负责人审阅固定源码、备份后执行唯一首次运行。若失败，保留原源码身份、已完成结果和真实次数，先解释再修；本记录不授权自动扩大执行。没有修改旧研究、Lab69 或其它实验，没有操作 Git。
