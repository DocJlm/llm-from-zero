# Lab52：遮住哪些词，怎样分几轮补回来

这份 CPU 实验把三件事分开：给网络看什么、哪些位置计入损失、生成时先填哪些位置。网络只有 98 个参数，使用固定数组，没有训练。概率结论另用能完全枚举的小分布验证。

## 运行

在项目根目录，用已安装 PyTorch 2.8.0 CPU 版的 Python 执行：

```bash
python labs/52-diffusion-language/run.py
```

新环境可以先安装固定依赖：

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu -r labs/52-diffusion-language/requirements.txt
```

默认只打印检查摘要，不创建运行目录。保存结果时指定一个**尚不存在**的目录：

```bash
python labs/52-diffusion-language/run.py --output labs/52-diffusion-language/runs/my-run
python labs/52-diffusion-language/verify_saved.py labs/52-diffusion-language/runs/my-run
```

第二条命令只用 Python 标准库。它检查完整文件清单、源码与 fixture 身份、报告字段和配置；重新计算前向、全部 584 个差分坐标、输入 Jacobian、11 条解码轨迹和精确概率表。修改配置后不能继续拿旧结果当成同一次实验。

从其他目录运行时，用 `run.py` 的绝对路径。程序按自己的位置寻找输入。已有输出目录会直接拒绝，避免覆盖先前证据。

## 固定输入怎样数

`fixture.json` 保留实施前获审阅的输入与随机数带。`status: design_only_pending_review_not_lab_run` 是那份原始设计快照的历史字段；它不表示后来运行未发生，也不会被运行脚本偷偷改写。实际运行状态在新目录的 `report.json` 中。

两条物理行包含三篇文档：

| 行 | 词 | 文档 |
| --- | --- | --- |
| 0 | BOS A B EOS / BOS C EOS / PAD | 10、11 |
| 1 | BOS D A B EOS / PAD PAD PAD | 20 |

三份回答各有 2、2、3 个目标，共 7 个；本次遮住 5 个。EOS 计入回答，真正 PAD 不计入。预训练对照允许遮住提示里的普通词，目标数变为 9。不能把 2 条物理行当成 2 份回答来平均 SFT loss。

词表里 A/B/C/D/EOS 可以预测；MASK、BOS、PAD 只用于输入。`predict` 不接收真实标签。被遮位置的原词要先被替换，之后才进入 embedding。

## 主要观察

- 固定有效 token 数的分母、按回答长度归一化再平均、随机 mask 数的分母，会得到不同目标。固定两个 CE 为 .7/1.3、t=.25 时，三种示例期望分别为 1、1.75、4（最后一种还条件于非空 mask）。
- 完全不抽中 mask 是合法事件：loss 为 0，所有参数及输入扰动的梯度也为 0。它不会被重抽；数据本身没有目标则报错。
- `same_position` 与 `previous_in_document` 独立于注意力方向。双向模型可以看同文档右侧可见词；不能看被隐藏的原词、另一篇文档或 PAD。
- AA/BB 各半的分布，准确的单位置边缘在一次独立并行采样时仍产生一半 AB/BA。分步重新条件化可以避免这个问题。候选词概率作为 confidence 选择位置，也可能改变联合分布。
- 7/3 个空位放在同一批，四轮的余数均分预算分别是 `[2,2,2,1]` 和 `[1,1,1,0]`。每行单独计算，固定词和固定 EOS 后缀不被改写。
- EOS 只在最后展示时截断；完整画布仍会填完。记录保留未截断结果，不能把这种过程当成自回归遇 EOS 立即停止。

详细数字在 `report.json` 中；读取 `training` 看每种 loss、梯度与对齐，`exact_oracles` 看精确分布，`trajectories` 看每轮概率、候选、选中位置及前后画布。`mask_count_network` 记录完全枚举与 2048 次固定随机抽样，两者的差是实际采样误差，不作为调 seed 的依据。

## 实现与核查

`mechanisms.py` 是 PyTorch 实现；`oracle.py` 用独立标量循环写注意力、softmax、tanh、CE 和采样。两者没有共用网络数学函数。主网络的参数数目为：embedding 24、位置表 24、Q/K 投影 12、V/O 投影 18、输出矩阵 15、输出偏置 5，合计 98。

可微输入是遮盖后表示的 48 个连续扰动坐标，不能将它们解释成 token id 的导数。MASK 的表示也是合法输入；要求为零的是被禁止的输入路径，而不是所有 MASK 位置的表示梯度。

四组完整差分为两种位置对齐 × 两种主要分母，每组检查 98+48 个坐标，共 584 个。输入 Jacobian 还覆盖双向/因果控制四种组合。独立第二形状使用 d=2、d_k=3、d_v=2，检查实现没有把这些维度写死成相等。

参数、随机数和比较条件在运行前固定。不计算大型模型训练、不下载权重、不执行上游远程代码，没有真实语言任务质量或 GPU 吞吐结论。98 个 float64 参数仅占 784 bytes 数值存储，这不等于整个 Python 进程的内存。

## 常见问题

`FileExistsError`：换一个新的输出目录，保留旧结果。

`loss requires 0 < t <= 1`：t=0 可以讨论为干净输入的极限，不能直接放进 1/t。没有抽到 mask 与 t=0 也不是一回事。

`uniform tape ... shape`：步数、batch 或长度改变时，要为每个步骤/行/位置提供相应随机数；不允许默默挪用剩余随机流。

`invalid document position`：每篇文档独立以 BOS 开始，位置号重置，PAD 只能在行尾。shift 的前驱不能越过文档边界。

`... schema` 或 `... identity`：保存记录与当前源码/配置不属于同一版本。验证器不会仅看自报的“检查通过”字段。

## 资料范围

本实验原创实现机制，参考 LLaDA [2502.09992v3，§2、附录 A](https://arxiv.org/pdf/2502.09992v3) 与 Dream [2508.15487v1，§3–4](https://arxiv.org/pdf/2508.15487v1)。固定官方代码用于核对不同训练分母、Dream shift、更新数量与候选 confidence 的含义，见本项目研究台账。

完整算法与练习讲解在 911 章节候选稿。这里不是 8B/7B 模型复现，源论文或当前官方代码的结果也不能冒充本实验测量。
