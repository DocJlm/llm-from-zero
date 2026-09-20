# Lab44：潜缓存、多层可见范围与真正的缓存裁剪

对应 905/906 两章。所有输入、参数和数值比较都是原创 CPU 机制实验，没有训练语言模型、下载权重、使用网络 API 或测量 GPU 速度。两个实验共用明确的 `B,H,T,D` 轴含义，但不把 MLA 和混合窗口叠成一个尚未说明的完整模型。

## 环境与运行

正式环境：Python 3.12.10、PyTorch 2.8.0+cpu、CPU float64、一个计算线程。NumPy 2.5.3 是项目既有环境的一部分，本 Lab 不导入 NumPy，不改共享依赖。

若项目环境已就绪，直接运行：

```bash
python -X utf8 labs/44-latent-hybrid/check_examples.py
python -X utf8 labs/44-latent-hybrid/run.py
python -X utf8 labs/44-latent-hybrid/verify_saved.py
```

在 Windows/Linux x86_64、Python 3.12 的独立环境重建时，可以使用前面实验已经核查的 [PyTorch 2.8 CPU 历史安装形式](https://pytorch.org/get-started/previous-versions/#v280)：

```bash
python -m venv .venv-lab44
```

PowerShell 激活 `.venv-lab44/Scripts/Activate.ps1`；Linux shell 使用 `source .venv-lab44/bin/activate`，然后安装：

```bash
python -m pip install -r labs/44-latent-hybrid/requirements.txt
```

这个 requirements 固定了 `torch==2.8.0+cpu` 和 CPU wheel 索引；它不是 macOS 或任意硬件的统一安装包。独立验证器仅需 Python 标准库，不需要 Torch。

主程序默认向标准输出打印完整 JSON，不写磁盘。保存自己的运行：

```bash
python -X utf8 labs/44-latent-hybrid/run.py --output labs/44-latent-hybrid/runs/my-run
python -X utf8 labs/44-latent-hybrid/verify_saved.py labs/44-latent-hybrid/runs/my-run/report.json
```

`--output` 相对当前工作目录。脚本按自身所在目录查找配置，使用脚本绝对路径可从其他目录运行。目标目录已存在时明确报错，原内容不变；不自动选种子或覆盖旧结果。源码/配置改变后，旧报告的源 SHA 校验应失败，应另存新版本。

## 文件与固定输入

- `config.json`：全部固定形状、MLA seed/gain、hybrid 显式输入和投影、窗口、分块及文档编号。
- `common.py`：CPU float64 检查、相邻配对 RoPE、RMSNorm、分块长度检查。
- `latent.py`：MLA 三路计算、追加缓存、条件资源账和归一化反例。
- `hybrid.py`：逐层局部／全局前向、真实缓存裁剪、文档边界、可达集合、输入导数和 sink。
- `run.py`：读取固定数据、执行比较并保留全部原始输出。
- `scalar_oracle.py`：只用 `math` 与列表的独立展开 MLA／多层注意力／布尔路径复算。
- `verify_saved.py`：检查文件 SHA、标量前向、选定中心差分、全部保存梯度的跨路径一致性、缓存与 sink 数值。
- `check_examples.py`：31 组有明确预期和反例的行为检查。

MLA 使用局部 `torch.Generator(seed=20260920)`，标准正态乘 0.3，依次生成 X 与投影。非单位 gain 固定为 `[1.1,0.8,1.2]`。生成数据不消耗全局 Torch RNG。B2/T7/d6/H2/r3/内容键2/位置键2/值2，129 个独立参数。位置标签 `<bos>、我、学习、注意力、记录、完成、<eos>` 只说明数组位置；它们不是训练后得到的词向量。

hybrid 固定 B1/T7/d4，一个 Q/KV 头，键和值各2维，窗口3包含当前 token。输入和四个投影逐数写在配置中，每层权重依次乘1、1.1、1.2。比较 `LL/GL/LG/GG/LLL`，字母按先后执行顺序。每层 `h_next = h + output(attention(h))`，使用普通 RoPE；没有 FFN、norm、dropout、softcap 或训练。

所有主比较使用同一套固定输入，没有换 seed。预声明设计在 `research/reading/latent-hybrid-design.md`，写在实验运行之前。

## MLA 的真实结果与范围

三条路径：展开所有头 K/V；内容投影吸收到查询侧、潜加权后展开值；再把各头值上投影与输出块合成。三条路径都使用同一个归一化后的潜表示和旋转位置键；组合矩阵保留计算图，没有 `detach()`。

正式报告 `runs/2026-09-20-cpu-v1/report.json` 中：

- 三路前向、整段与 `3+2+1+1`、逐 token 的最大差约 `1.11e-16`。
- `sum(output**2)` 作为标量目标，全部输入及全部原参数梯度跨路径/分块最大差 `1.78e-15` 以内。
- 独立标量前向误差 `1.67e-16` 以内；输入、gain、down、key_up、output 五个选定中心差分与解析梯度最大差约 `7.25e-11`，步长 `1e-6`。
- 位置3的输出对未来输入的导数为0；改动未来输入不改变此前输出。
- `U*RMSNorm([3,4])` 与 `RMSNorm(U*[3,4])` 的值和输入梯度不同，U固定对角(2,1)，epsilon1e-6。

形状：输入 `[2,7,6]`、潜缓存 `[2,7,3]`、旋转键 `[2,7,2]`、概率 `[2,2,7,7]`、输出 `[2,7,6]`。三条实现都返回共享潜缓存；“展开缓存”的1344/1120字节是替代布局的计算账，不冒称代码实际保存了这些布局。

CPU float64 的实际共享缓存560字节。两种展开条件预算分别1344字节（位置键每头复制）与1120字节（位置键共享）。完整方形 attention core 的乘加口径为展开2352 FLOPs、潜空间3136 FLOPs，只含内容/位置分数与加权，不含投影、norm、RoPE、softmax、反传与工作空间；潜缓存小不意味着每一项计算更少。

真实 DeepSeek-V3 中的 query 低秩、YaRN、FP8、张量并行等没有进入本小模型。只验证所写公式的计算重排，不声称普通 MHA 转换成任意 MLA 会无损，也不声称整个大模型的缓存压缩率或速度等于本例。

## 多层可达、文档与缓存

原始单文档中，末位6的输入可达集合：`LL`是2…6，`GL/LG/GG/LLL`是0…6。保存的梯度定义为 `d(sum(output[0,t,:])) / d(input[0,j,c])`，形状 `[7,7,4]`；另存每对位置四个输入通道梯度绝对值之和。它不是完整输出通道 Jacobian。禁止路径导数为0；固定权重下允许路径非零，但不把这种观察推广到任何权重。

`isolated` 使用文档编号 `[0,0,0,1,1,1,1]`，RoPE文内位置 `[0,1,2,0,1,2,3]`。正确GL末位对前三位置导数为0。`leaking_global`仅移除全局层的同文档约束，局部层仍正确，末位对前三位置有非零依赖。损失mask不能替代attention的文档mask。

每种情况比较 `full` 与 `compact` 缓存策略，再分别运行全长、3+2+1+1、逐token。所有输出有独立标量复算；检查还运行2+5，核对大于窗口的新增块。`full`保留全部历史；`compact`在每层完成当前块全部查询后，局部层clone最后min(length,w)槽，全局层保留历史。

最终两层LL/GL或LG/GG的K+V有效字节及实际tensor storage均为192/320/448。全长分配即使局部mask也仍为448。只留w−1个旧槽是另一种有效更新约定，不与本例块结束后留w混用。这里未测分配器预留、进程峰值或任何GPU内存；训练图保留可能保存额外历史对象，不能把cache tensor字节当反向峰值。

提前裁剪的故障探针保留两份结果。原输入位置1/2/3的V相同，错误删掉位置1导致输出差恰为0，这是初次负例检查真实发现的退化情况。后续单独固定 `input[0,1,0] += 0.1`，使被删值不同，查询3出现误差而查询4仍相同。这是明确的故障验证，不改五种架构的正式比较输入。报告同时保存两份输入及正确/错误输出。

## sink 与深度共享

sink例子：真实logits `[0,ln2]`、V `[2,4]`、sink `ln3`，得到概率 `[1/6,2/6,1/2]`、输出 `5/3`、sink导数 `−5/6`；无sink为 `10/3`。检查稳定极值、空真实槽、共同平移与只平移真实槽的区别。完整注意力层要求非空可见真实键；允许空真实槽的仅是独立 `sink_attention`。

深度共享只枚举Gemma3n规则启发的25层教学表：前20层各自产生K/V，20…23读18，24读19，独立来源20个、查询层仍25。没有实现完整Gemma3n，也不把此例层数说成某份实际Gemma3n配置。

## 检查与使用边界

31组检查覆盖三路前向/全部参数梯度、分块图与值、独立标量/中心差分、非单位gain、norm与RoPE重排反例、因果隔离、预算/真实storage、缓存连续位置和shape/dtype/非有限拒绝、逐层路径、滚动边界、窗口端点、跨文档故障、sink公式极值和输入边界、跨层来源、RNG隔离、异cwd/保存拒覆盖。

缓存是内部教学对象，调用者应保证同一模型权重、配置、文档元数据及序列。它不加载不可信外部缓存、不实现分页、异步、多卡或批内不同文档边界；hybrid的同一套文档编号供整个batch使用，正式B=1。没有承诺通用缓存管理器的所有外部输入校验。

当前实验已经极小，普通CPU即可。需减少中间量时可缩B，但改T还必须同步chunks、文档编号、固定输入和若干梯度索引。改变dtype或设备需另设版本与误差检查，不在这份冻结包中悄悄换精度。

来源与实际阅读范围见 `research/reading/latent-hybrid-primary.md` 和 `latent-hybrid-sources.json`。本轮复用既有报告研究，并回读采用的原页/公式/固定代码，不声称重读每个家族全部资料。Lab程序和小数据独立编写，未复制上游源码、权重或图表，因此没有随包分发第三方实现；原始PDF仍只在本地参考目录。
