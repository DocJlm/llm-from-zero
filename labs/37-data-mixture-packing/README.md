# Lab37：数据混合与文档打包

这组原创 CPU 实验回答两个问题：抽文档的概率怎样变成目标 token 的比例；把几篇文档放进同一行之后，怎样确认它们仍是独立的语言建模任务。

材料为九篇概念、代码、问答短文，各域三篇。程序只抽样、执行固定参数的前向/反向计算，不训练模型、不下载语料或权重、不调用外部 API。数据不来自 Lab34 的污染候选。所有输出都不构成真实助手能力或硬件吞吐测量。

## 文件与实际环境

- `corpus.json`：完整原创文字、稳定 ID、来源说明。
- `config.json`：首次运行前确定的种子、预算、比例、窗口与数值条件。
- `mixture_packing.py`：抽样、状态恢复、打包、注意力与梯度对照；默认不写文件。
- `hand-oracle.json`：独立手数的文档长度与“学/写码”标签、mask 答案。
- `check_examples.py`：21 组行为/数值检查；写文件只发生在临时目录。
- `verify_saved.py`：不导入主程序，从原始文字重新计算正式输出。
- `outputs/cpu-float64-20260920/`：真实固定运行，保留完整事件、状态、logits 与梯度。

正式输出环境为 Python 3.12.10、PyTorch 2.8.0+cpu，CPU 单线程、float64。此 Lab 不直接依赖 NumPy。项目现有环境中的 NumPy 2.5.3 没有参与本实验计算。没有运行 CUDA/MPS，也没有测硬件时间或峰值内存。

Windows/Linux 如需独立环境，在仓库根目录执行（已有匹配环境可跳过安装）：

```text
python -m venv .venv-lab37
```

Windows PowerShell：

```text
.venv-lab37\Scripts\python.exe -m pip install -r labs/37-data-mixture-packing/requirements.txt
.venv-lab37\Scripts\python.exe -X utf8 labs/37-data-mixture-packing/mixture_packing.py
```

Linux：

```text
.venv-lab37/bin/python -m pip install -r labs/37-data-mixture-packing/requirements.txt
.venv-lab37/bin/python -X utf8 labs/37-data-mixture-packing/mixture_packing.py
```

上面固定的是 PyTorch 官方 CPU wheel 的 `2.8.0+cpu` 版本。macOS 不使用这个 wheel，不能直接套用此依赖锁；其独立安装应查 [PyTorch 2.8 版本说明](https://pytorch.org/get-started/previous-versions/#v280)。本实验数值核验范围是所记录的 CPU 环境，不作所有平台位级一致保证。后面的 `python` 指代你选定环境的 Python。

## 运行与保存

```text
python -X utf8 labs/37-data-mixture-packing/mixture_packing.py
python -X utf8 labs/37-data-mixture-packing/check_examples.py
python -X utf8 labs/37-data-mixture-packing/verify_saved.py
```

第一条默认仅打印小摘要。第三条默认核对附带的正式输出。要保存自己的运行，使用一个尚不存在的目录：

```text
python -X utf8 labs/37-data-mixture-packing/mixture_packing.py --output my-lab37-run
python -X utf8 labs/37-data-mixture-packing/verify_saved.py --run my-lab37-run
```

`--output` 相对当前工作目录，而输入材料总是相对脚本位置。换到其他目录后，可以使用脚本和输出目录的绝对路径。程序以独占方式创建文件，目录已存在就明确报错，不删除、覆盖或续写。正式附带输出也不应覆盖。

输出包括：

- `report.json`：环境、源文件 SHA、实际词表、语料计数、计划与实际曝光、完整注意力和梯度结果。
- `config.json`、`vocabulary.json`：本次采用的配置与字符 ID 规则。
- 三个 `*-events.jsonl`：每次有效目标呈现的编号、抽样编号、来源 ID、领域、文档内偏移、输入与目标 ID。
- 三个 `*-midpoint.json`：消费 77 个目标后的真实采样状态，可恢复剩余 179 个。

采样器公开的 `state()`/`restore()` 是 JSON 数据，不保存模型。它包含独立 Random 状态、当前文档和游标、已消费量、抽样次数以及材料/词表/配置身份。运行与检查都会比较连续 256 和 77+179 的逐目标事件及最终状态；检查器还把中途状态真正写入磁盘后再读取。

## 数据与采样约定

字符按 Unicode 码点排序映射；PAD=0、BOS=1、EOS=2，字符 ID 从 3 开始。正文中的空格、换行都计数。101 种字符加 3 个特殊符号，词表 104。未知字符报错。所有九篇只用于训练协议教学，不包装成训练/验证/测试泛化实验。

每篇由 `[BOS] + 字符 + [EOS]` 构成，有效目标含每个正文字符与最后 EOS。三域有效目标总量为 37、72、85，共 194。概念/代码/问答平均长度为 37/3、24、85/3。

三种采样器都先按领域概率抽领域，再在该域均匀有放回抽文档：

1. 全体文档均匀抽样：领域概率由各域文档数决定，本例恰好都为 1/3。
2. 目标份额设为 `[0.5, 0.25, 0.25]`，反算文档概率 `normalize(q / mean_length)`。
3. 目标份额由有效目标总量的平方根归一化，再同样反算文档概率。

种子固定为 20260920，总有效目标预算 256，消费不足整篇时保留待续游标。固定抽 12 次**完整文档**的期望按 `12 * p * mean_length` 精确计算；`256 * long_run_q` 是固定目标预算下的长期规划参考，不是有限停止规则的严格期望。

正式实际目标量：

| 方案 | 概念 | 代码 | 问答 |
| --- | ---: | ---: | ---: |
| uniform_documents | 45 | 112 | 99 |
| desired_tokens | 139 | 57 | 60 |
| power_tokens | 84 | 47 | 125 |

没有为贴近计划比例调整 seed。目标份额方案的 256 次呈现只覆盖 124 个不同原始位置，重复呈现 132 次；这是有放回与前缀停止的实际结果，不是数据质量结论。

## 打包与模型条件

正式 packing 取 c01/k01/q01，分别 8、15、20 个有效目标。完整文档按顺序贪心装入宽度 48，不足时补 PAD。单篇超宽则报错。`explicit_prefix(c01, 5)` 单独展示截断会丢掉 3 个目标且不含 EOS，未用于正式 packing 对照。

打包行：`inputs/labels/segments/positions` 都为 `(1,48)`；logits `(1,48,104)`，attention `(1,48,48)`。有效目标 43，跨文档忽略位置 2，PAD 忽略位置 3。独立 padding 对照为 `(3,20)`，有效目标相同，PAD 17。按有效目标/槽位记账得到 43/48 与 43/60，不能把比值当硬件速度。

手工公式参数：embedding `104×8`、position `48×8`、Q/K/V 投影各 `8×8`、输出头 `8×104`，合计 2240；所有参数在 `TinyAttention.__init__` 明确给出，没有随机初始化或训练优化器。

mask 的 `True` 表示允许。文档内块因果要求同段且不看未来；普通因果可读前面其他段。PAD 查询只读自身，真实查询不读 PAD。段编号按**每次出现**分配；重复来源 ID 也会得到不同段。位置每篇从 0 起。跨文档与 PAD 的目标为 -100，但 -100 从不进入输入词表。

比较结果：

- 块因果 + 位置重置，与独立逐篇有效 logits 的最大差 `1.1102230246251565e-16`。
- 普通因果下，扰动第一篇输入向量使第二篇有效 logits 最大改变 `0.16976891968920302`；第二篇平均损失对前篇输入向量的最大梯度绝对值 `0.010492932830847521`。
- 块因果的上述两个值都为 0；共享参数仍由各篇共同更新，此检查只讨论输入位置依赖。
- 块因果但不重置绝对位置，与正确版本最大 logits 差 `0.29366824399181557`。
- 打包平均 CE 为 `4.66188521679385`，逐篇平均按 8/43、15/43、20/43 加权完全对应。
- 正确加权梯度与打包梯度最大差 `1.734723475976807e-17`；错误各权重 1/3 时最大差 `0.018240323470177306`。

这组数用固定 CPU float64 手写注意力计算。没有验证融合 GPU kernel、任意位置编码、dropout、异步多 worker 或多卡训练。正式程序是单进程数据流，没有采样预取队列；实际预取的恢复还需要记录队列/分片位置，不能只拷贝此状态结构。

## 检查实际保证什么

21 组检查覆盖手数长度、未知字符、权重边界、幂指数端点、固定抽数期望、零/非法预算、三方案磁盘恢复、缺游标/RNG反例、不兼容状态、全局 RNG 隔离、曝光闭合、手工标签/mask、重复来源段编号、空正文 EOS/非法打包、全语料无目标丢失、显式截断、PAD安全行、CE忽略/分母、真实文档依赖和位置/梯度对照、参数中心差分、异工作目录与拒覆盖。

独立复算器不调用 `mixture_packing.py`：从 `corpus.json` 重建字符 ID，另写采样循环核对 768 条事件及磁盘断点，按行明确选取允许的键计算注意力，直接使用 logsumexp 核算 CE，并对逐篇损失求导，比较全部参数梯度。也重新核对普通因果/块因果的输入依赖和不重置位置的反例。它复用相同数学约定和 PyTorch 自动微分，不是另一家框架或真实模型复现。

常见错误：把目标份额当文档概率；漏算 EOS；把补齐长度当损失分母；只设 -100 而未隔开注意力；重复来源误用相同段号；恢复只存 seed 或 RNG 却忘了半篇游标。检查失败时先逐事件/逐位置对照，不删掉反例或修改 seed。

## 来源与授权

文字语料、程序、小例子和 hand oracle 均由本项目原创，没有复制上游代码、数据集或模型参数。设计参考已阅读的 [Smol Training Playbook](https://huggingface.co/spaces/HuggingFaceTB/smol-training-playbook) 固定提交 `179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9` 的数据配比、文档 mask 与 loader 讨论，接口核对 [Python Random](https://docs.python.org/3.12/library/random.html)、[PyTorch 2.8 CE](https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.cross_entropy.html) 与 [SDPA](https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.scaled_dot_product_attention.html)。没有把这些资料中的大规模训练效果写成 Lab37 结果。
