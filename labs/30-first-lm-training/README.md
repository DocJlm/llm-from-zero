# Lab 30：第一次训练自己的微型字符语言模型

这个实验把 Lab 28 的 decoder 接上 24 条原创中文学习笔记，真正执行 200 次参数更新。它不是聊天助手成品，也没有下载预训练权重。损失、生成文字和检查点都来自实际 CPU 运算。

先读第 701、702 章；源码最有用的阅读顺序是 `read_documents → build_vocabulary → make_samples → collate → Trainer.train_step → evaluate → checkpoint/restore`。

## 文件与运行条件

| 文件 | 用途 |
|---|---|
| `data/notes.jsonl` | 固定的 16/4/4 训练、验证、测试文档 |
| `data/README.md` | 原创来源、版本、划分和代表性边界 |
| `train.py` | 数据、训练、评估、生成与完整恢复 |
| `check_examples.py` | 26 组有针对性的行为检查 |
| `verify_saved_run.py` | 独立重建目标、基线、函数式前向与 NLL，并从磁盘恢复 |
| `heldout_probe.py` | 保持训练和验证文本相同，只替换四篇测试正文，实际训练两次并逐项比较最后的检查点 |
| `requirements.txt` | 固定 PyTorch CPU 版本 |
| `outputs/formal-20260920/` | 正式 200 步与 77＋123 对照的原始输出 |
| `outputs/pilot-20260920/` | 20 步工程试跑；保留历史，不作为正式结果 |

正式环境：Python 3.12.10、PyTorch 2.8.0+cpu，计算使用 float64、单线程、确定性算法。实验代码没有 NumPy、Notebook 或模型下载依赖，不调用 API。不修改共享环境。

在第七编实验包或课程仓库中保留 `labs` 目录结构。代码按自身文件位置导入 `../28-transformer-block/decoder.py`，并检查其固定 SHA256：

```text
446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1
```

已有课程 Python 环境可直接使用。新建环境时，以下示例从项目根执行，环境目录不要与已有目录重名。

Windows PowerShell：

```powershell
py -3.12 -m venv .venv-lab30
.venv-lab30/Scripts/python.exe -m pip install -r labs/30-first-lm-training/requirements.txt
.venv-lab30/Scripts/python.exe -X utf8 labs/30-first-lm-training/check_examples.py
```

Linux 的 Python 3.12 CPU 环境：

```bash
python3.12 -m venv .venv-lab30
.venv-lab30/bin/python -m pip install -r labs/30-first-lm-training/requirements.txt
.venv-lab30/bin/python -X utf8 labs/30-first-lm-training/check_examples.py
```

固定 `+cpu` 包来自 PyTorch CPU 索引。macOS 不使用这份 Windows/Linux `+cpu` wheel；按 [PyTorch 2.8 官方历史安装说明](https://pytorch.org/get-started/previous-versions/#v280)安装该平台的 `torch==2.8.0` 后，可验证 CPU 路径，但不把不同包、平台的输出承诺为与正式记录逐位一致。本实验的输入接口主动拒绝 GPU/不同浮点 dtype；不存在 `--device` 开关。

下文的 `python` 指已经选好的解释器，也可以换成上面的完整解释器路径。`-X utf8` 使中文输出在重定向时也使用 UTF-8。

## 先做检查，再跑固定训练

从项目根：

```bash
python -X utf8 labs/30-first-lm-training/check_examples.py
python -X utf8 labs/30-first-lm-training/train.py --output labs/30-first-lm-training/outputs/my-first-run
```

默认训练 200 步。省略 `--output` 则只在终端打印摘要，不写文件。指定输出目录时，目录必须尚不存在；已经存在即报错，不覆盖结果。所有相对 `--output`、`--resume` 路径都以**调用命令的当前目录**为基准。

也可以在实验目录运行：

```bash
python -X utf8 train.py --until-step 20 --output outputs/my-short-run
```

数据与 Lab 28 的路径由脚本自身定位，不依赖当前目录。20 步是工程检查用的短运行：它保持完整计划的配置，只提前保存；不计算测试基线或模型测试损失。程序打印的最近评估时点可能早于保存步，例如保存 77 步时最近评估是 60 步。

不建议为了让某一句生成变得通顺而反复改 seed、语料和步数。先记录失败现象，明确新的对照问题，再另建实验。

## 真正保存到磁盘，再恢复

项目根执行：

```bash
python -X utf8 labs/30-first-lm-training/train.py --until-step 77 --output labs/30-first-lm-training/outputs/my-step77
python -X utf8 labs/30-first-lm-training/train.py --resume labs/30-first-lm-training/outputs/my-step77/last.pt --until-step 200 --output labs/30-first-lm-training/outputs/my-resumed
```

`--until-step` 是总更新步数上限；从 77 到 200 还需 123 次更新。不能倒退，也不能超过固定预算 200。

自动对照命令：

```bash
python -X utf8 labs/30-first-lm-training/train.py --audit-resume --output labs/30-first-lm-training/outputs/my-audit
```

它独立执行连续 200 步，再执行 77 步、序列化/加载、继续 123 步，比较模型、优化器、采样器、随机状态、逐步日志、评估和最佳快照。对照中的序列化先在内存完成；保存目录另外包含同一个第 77 步检查点。独立验证器会真的打开该磁盘文件恢复。

验证已有正式结果：

```bash
python -X utf8 labs/30-first-lm-training/verify_saved_run.py
```

默认只打印。要保存核查结果，指定尚不存在的文件（父目录需存在）：

```bash
python -X utf8 labs/30-first-lm-training/verify_saved_run.py --output my-lab30-verification.json
```

也可用 `--run` 指向另一份完整的 `--audit-resume` 输出。验证器核对的是本书固定数据与 200 步配置，不是通用任意实验验证器。

## 数据和目标：三个不同的数量

词表有 283 项，其中 279 项是训练文档出现过的码点，另外四项依次为 PAD=0、UNK=1、BOS=2、EOS=3。只在训练文档上建立词表；验证和测试的原字符及未知位置写进报告，未见字符映射为 UNK。

每篇单独加 BOS/EOS，再以最多 32 个输入位置切段。每次取最多 33 个连续 ID，输入为前面的至多 32 项，标签为后面的至多 32 项。片段不跨文档；每篇的所有字符与 EOS 恰好评分一次。较后片段看不到更早片段，不重新加 BOS。

| 划分 | 文档 | 片段 | 有效目标 | UNK 目标 |
|---|---:|---:|---:|---:|
| 训练 | 16 | 32 | 782 | 0 |
| 验证 | 4 | 8 | 194 | 20（10.3093%） |
| 测试 | 4 | 8 | 198 | 34（17.1717%） |

每批最多 4 个片段、主进程同步取数、末批不丢弃。此次刚好每轮 8 批；测试另外覆盖不满一批的情况。每批短片段仅在右侧补 PAD，标签填 -100。当前因果注意力让有效位置无法访问右侧 PAD，PAD 标签不参与损失。此合同不适用于未经处理的左 padding。

一次更新对当前批有效目标取均值；完整评估先加各批损失总和和数量，最后除一次。UNK 包含在分母内，EOS 也包含；BOS 与 PAD 不作为真标签，但仍是输出词表的类别。报告是有损 UNK 映射后的 token 评估。

200 步遍历同一数据 25 遍，记录 19,550 次目标呈现。原始不同目标位置仍只有 782，不能把重复训练当新增语料。

## 固定配置与内存口径

2 层、宽度 32、4 个头、FFN 隐藏 128、位置上限 32；输入输出词表权重不绑定；沿用 Lab 28 线性/Embedding 正态初始化 std=0.1。总参数为 `26496+64*283=44608`。

AdamW：lr=0.003、betas=(0.9,0.95)、eps=1e-8、weight_decay=0.01、foreach=False。所有参数同一组，包括偏置和 norm；这是明确教学选择，不是生产参数分组建议。全部梯度的二范数裁剪上限 1，遇到非有限值报错。每步更新后清空梯度；学习率恒定，没有 scheduler。

原始权重、梯度、Adam 两份矩估计四份 float64 张量总计 1,427,456 字节，约 1.36 MiB。激活、注意力、最佳快照、Python/PyTorch 运行时都未计入，不是程序峰值内存。训练时间在报告中按实际墙钟记录，不用于推断其他设备速度。

## 报告和检查点字段

| 文件/字段 | 含义 |
|---|---|
| `report.json` | 环境/配置/哈希、完整数据统计、200 步记录、固定评估、基线与全部生成 |
| `history.csv` | 每次更新之前的小批均值、有效目标、样本索引、裁剪前梯度范数、学习率 |
| `evaluation.csv` | 第 0、20……200 步更新后的完整 train/validation NLL 总和、目标数、均值、PPL、UNK 比例 |
| `vocabulary.json` | ID 顺序的完整词表 |
| `last.pt` | 当前完整训练状态，正式目录中为第 200 步 |
| `step-77.pt` | 自动对照保存的第 77 步完整状态 |
| `best-for-generation.pt` | 验证选中步的模型与配置，没有那个时点的优化器/采样器，不可精确续训 |
| `sha256.json` | 同目录输出文件的 SHA256，便于检查变化 |

`last.pt` 包含模型/优化器、步数、模型与训练配置、源程序/词表/数据 SHA、完整历史、固定评估、最佳模型快照、Python/Torch RNG，以及独立洗牌发生器的当前状态、排列、轮次、游标。每次恢复主动深复制状态，避免两次复用同一解码对象时，优化器 tensor 被第一次训练改掉。

先构造对象、加载状态，最后恢复 RNG；用 `weights_only=True` 读取自己产生或明确可信的文件。这个选项不表示任意来源文件都可以信任。本网络没有 Dropout，所以缺全局 RNG 不必然立即改变本例前向；独立洗牌 RNG 在跨轮时确实影响数据顺序。异步 worker/prefetch、多 GPU、混合精度的状态未实现。

`selected.step` 由验证 NLL 选出，平局保留最早；此例为 60，最终状态仍为 200。只对选定模型计算最终测试指标。审校软件重算同一测试值不参与选择。

## 正式结果与失败现象

正式运行里 train NLL 从约 5.84 降到 0.189937；验证最低在第 60 步，NLL=5.026523、PPL≈152.40，至第 200 步回升为 5.651028。验证选中模型的测试 NLL=5.356824、PPL≈212.05。

训练频率加一平滑的 unigram 基线，验证 NLL=5.365913，测试 NLL=5.536468；均匀基线为 ln(283)=5.645447。它们在同样的标签上计分，没有把训练频率用测试数据重估。

验证未知与已知目标的独立拆分显示，两组从第 60 到 200 步均变差；但原始主要指标仍保留全体目标。过拟合判断不能只靠训练批均值，也不能靠删掉难预测目标。

报告保留初始化、验证最佳、最后状态各自的贪心与固定抽样，共六条完整生成。前缀“今天我”、最多新增 48 项、抽样温度 0.8、独立 seed991；PAD/BOS 禁止新生成，UNK 显示为“〈未知〉”，EOS 终止。默认严格拒绝未知前缀。

历史超过 32 项时截取最近 32 项，位置每次从 0 编号；没有 KV cache，不等于长上下文。第 200 步贪心开头复述训练句，后面仍错；第 60 步样例也不通顺。不挑选好句替代完整结果。

## 检查范围与排错

26 组检查包括：文档划分；训练词表隔离；OOV 位置；每个原目标恰好一次；文档边界；右 padding 因果不变；ignored 梯度；UNK 参与损失；加权均值；基线手算；短批与跨轮 RNG；非法游标；真实更新/清零；完整恢复与重复恢复；遗漏状态反例；eval/生成不改变训练；EOS/裁剪/禁选项；非法配置；输出不覆盖。

独立验证器不调用模型的 `forward`、实验 `evaluate` 或基线函数来复算指标：直接从保存张量重写归一化、注意力、残差、FFN、GELU 的 erf 公式与 log-sum-exp。恢复步骤则有意调用公开 Trainer，以检查实际接口。额外测试从不同工作目录运行 CLI 并重复恢复，不写入正式目录。

常见报错：

- `output directory already exists`：指定另一个新目录。
- `Lab28 decoder ... SHA256 changed`：需完整且匹配的课程版本，不能静默换模型。
- `checkpoint source/data/vocabulary hash differs`：当前程序或语料与检查点不同。匹配版本后再恢复；更改任务时另起实验。
- `not a complete ... checkpoint`：不要把 `best-for-generation.pt` 当完整训练状态。
- `prefix character ... not in ... vocabulary`：前缀有训练未见字符，错误包含具体字符与位置。
- loss/梯度非有限：程序停止；先查数据、标签范围和 dtype，不用继续训练掩盖异常。

20 步试跑完成后只修正了“短运行不应计算测试基线”的报告控制逻辑，因此其程序 SHA 与正式版不同。试跑历史保留，但不能直接由当前严格 SHA 检查恢复；正式目录及以后相同代码产生的检查点可恢复。没有改数据、模型、种子或学习率追求更漂亮的文字。

## 实现依据与后续资源升级

数据、案例、训练组织、检查和复算代码为本书原创；直接复用本书 Lab 28 原创 decoder，不复制第三方训练脚本。优化器与裁剪接口依据 PyTorch 2.8 文档，恢复合同沿第 411 章和 Lab 16 已核实现。安装依据官方历史版本页；源材料实际范围记录在 `research/reading/first-lm-training-sources.md`。

扩大训练前先明确目标：更多不同文本主要增加覆盖；更大网络增加参数与优化器状态；更长窗口增加注意力与激活开销。GPU 迁移需修改 Lab 28 的 CPU/float64合同、设备搬运与随机状态，并重新做因果/损失/续训检查。本实验不提供未经运行的 GPU 成绩，也不把反复记住几十条笔记描述为通用语言能力。
