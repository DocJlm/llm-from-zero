---
id: lab-mimo-v2-flash
title: 用三个token检查MiMo-V2的注意力、缓存与蒸馏梯度
description: 在CPU上计算sink softmax，按实际39/9层结构核算KV，并用有限差分验证反向KL与停止梯度的代理损失。
kind: lab
part: 混合注意力与蒸馏的缩小实验
order: 107
hardware: CPU；Python 3.12标准库；不下载模型权重
code: labs/19-mimo-v2-flash/mimo_v2_arithmetic.py
sourceChecked: 2026-09-19
prerequisites:
  - id: model-mimo-v2-flash
    title: MiMo-V2-Flash的结构、训练与资源
    link: /zh-cn/models/mimo-v2-flash
  - id: course-python-functions-dictionaries
    title: 函数与字典
    link: /zh-cn/course/02-computer-python/functions-and-dictionaries
related:
  - paper-mimo-v2-flash
  - lab-mimo-evidence
  - resource-memory-ledger
sources:
  - title: MiMo-V2-Flash报告
    url: https://arxiv.org/abs/2601.02780v2
    version: v2，结构表1、sink公式1至4、MOPD公式5至9
  - title: 固定模型配置
    url: https://huggingface.co/XiaomiMiMo/MiMo-V2-Flash/blob/1afd314a2406c282e0956375c34a676501c78649/config.json
    version: 1afd314a2406c282e0956375c34a676501c78649
---

# 用三个token检查MiMo-V2的注意力、缓存与蒸馏梯度

不加载309B参数，也能检查论文里几件关键的事：额外的sink到底怎样改变输出？39层局部加9层全局，需要保存多少KV？学生和教师只有三个候选token时，反向KL的梯度能否算对？

本实验运行普通Python算术。分数、value和三个token的概率由我们构造；KV尺寸来自固定报告与配置。输出没有模型生成、训练曲线或硬件吞吐测量。它验证的是机制和计算关系，完整MOPD还需要真实模型、领域教师、轨迹、奖励与训练系统。

下载[模型家族实验包](/labs/model-family-experiments/model-family-experiments.zip)并解压。在能看到 `START.txt` 和 `labs` 的文件夹打开终端，这就是下文运行命令的根目录。本节的程序在 `labs/19-mimo-v2-flash`。

## 1. 准备并保留结果

确认已经安装Python 3.12。在仓库根目录打开终端，先检查版本，再运行：

```text
python --version
python -X utf8 labs/19-mimo-v2-flash/mimo_v2_arithmetic.py --out labs/runs/mimo-v2-first
python -X utf8 labs/19-mimo-v2-flash/check_examples.py
```

Windows也可用`py -3.12`代替`python`；macOS/Linux可使用已安装的`python3.12`。`-X utf8`固定文本编码。代码只用标准库，没有依赖安装、登录或下载步骤。

第一条实验命令新建输出目录，保存`report.json`；它含全部构造输入、结构出处、逐项字节数和梯度。再次使用同一个目录会拒绝运行，换一个新名字即可，避免覆盖第一次实验。

第二条运行16组检查。它们包含能手算的等权例子、按距离枚举的因果窗口、逐位置逐层缓存计数、有限差分梯度、重要性加权期望，以及结果目录的防覆盖行为。

后面的短程序可分别保存为`labs/19-mimo-v2-flash/try_one.py`，然后从仓库根目录执行：

```text
python -X utf8 labs/19-mimo-v2-flash/try_one.py
```

Python会在这个文件所在目录找到`mimo_v2_arithmetic.py`。每次替换短程序时先保留想比较的输出，不要把终端命令粘进Python文件。

## 2. 两个真实位置，加一个零值槽

输入分数有两个元素，形状为`[2]`；value有两行、每行两个数，形状为`[2, 2]`。第一行表示第一个token携带的二维信息，第二行表示另一个token。

```python
from mimo_v2_arithmetic import sink_attention

scores = [0.0, 0.0]
values = [[2.0, 0.0], [0.0, 2.0]]
for sink in (-2.0, 0.0, 2.0):
    result = sink_attention(scores, values, sink)
    print(sink, result["real_mass"], result["output"])
```

你会看到近似结果：

| sink分数 | 真实token的权重和 | 输出的两个坐标 |
| --- | --- | --- |
| −2 | 0.936621 | 都为0.936621 |
| 0 | 0.666667 | 都为0.666667 |
| 2 | 0.213014 | 都为0.213014 |

sink为0时，分母有三个相同的$e^0$。每个真实位置权重为1/3，输出为$(2/3,2/3)$。第三个槽的value为零，所以不用把它写进输入的`values`，但它在分母里占有概率。

程序把分数和sink一起减去最大值，再取指数。它没有改变相对权重，却避免了例如$e^{1000}$的溢出。试着给所有分数连同sink一起加1000，输出应保持不变；只提高sink则会减小真实信息的权重。

这里输入已经是缩放后的注意力分数，也已经筛除了不能访问的位置。代码没有Q/K投影、RoPE、输出投影或发布配置中的value scale，不是整个模型层的前向实现。

## 3. 先确定可以看谁，再归一化

用0开始给长度7的序列编号：`0,1,2,3,4,5,6`。当前位置为4，窗口为3时，允许访问的位置是`2,3,4`。既不能看到未来的5、6，也不保留窗口外的0、1。

```python
from mimo_v2_arithmetic import causal_window_positions, sink_attention

scores = [0.0] * 7
values = [[float(i)] for i in range(7)]
allowed = causal_window_positions(position=4, length=7, window=3)
selected_scores = [scores[i] for i in allowed]
selected_values = [values[i] for i in allowed]
result = sink_attention(selected_scores, selected_values, sink=0.0)
print(allowed)
print(result["output"])
```

输出为`[2, 3, 4]`和`[2.25]`。三个真实位置加一个sink，各得1/4；真实值之和为9，所以输出为9/4。

然后把`values[6]`改成极大的数。如果选择位置的步骤正确，输出仍是2.25。这个检查比“程序没有报错”更有意义：它测试了未来信息确实不能影响当前结果。

在开头位置，窗口还没填满。例如位置0只有一个真实key。本实验把窗口定义为最多128个已有位置、包含当前位置；完整引擎的接口若用“左边可看多少个位置”表达窗口，应先对齐边界定义再比较。

## 4. 用真实层数核算缓存

`kv_budget`按主干39层SWA、9层GA计算。每个SWA层8个KV头，每个GA层4个；K宽192、V宽128。默认每元素2字节、batch为1，局部缓存最多保留128个位置。

```python
from mimo_v2_arithmetic import kv_budget

for tokens in (64, 32768, 262144):
    result = kv_budget(tokens)
    print(tokens, result["main_bytes"], result["main_gib"])
print(kv_budget(262144, batch=4)["main_gib"])
```

前三行的主干字节数分别是14,254,080、780,533,760、6,065,356,800。第四行是22.59521484375GiB，因为四个等长序列的KV正好是一个的4倍。

对长于128的位置数$S$，单序列主干的公式可拆为：

$$
\begin{aligned}
M_{\mathrm{SWA}}&=39\times8\times128\times320\times b,\\
M_{\mathrm{GA}}&=9\times4\times S\times320\times b.
\end{aligned}
$$

`320`是$192+128$，`b`是元素字节数。局部项在窗口填满后保持不变，全局项随长度增长。长度小于128时，要把局部项的128换成实际长度。

对照项假设48层全是4个KV头的全局注意力，其他尺寸相同。256K时对照为30GiB，混合主干约5.6488GiB，比值约5.31。长度64时混合结构反而占更多，因为此时所有局部位置都还留着，局部头数又是全局对照的两倍。

若把`bytes_per_element=1`，本程序的负载会减半。这是假设KV元素确实以1字节保存的估算，**不表示模型权重量化到FP8后KV就自动量化**；量化比例尺等元数据也要另计。`mtp_heads=3`会另列三个局部MTP头的缓存，默认不把它混入主干结果。

这张账本不含权重、梯度、优化器状态、激活、临时工作区与并行复制，也假设局部旧缓存确实被淘汰。不要把理想负载称为设备峰值显存。不同资源下应分别讨论推理、LoRA、全参数微调与从零预训练，参见[内存账本](../resources/memory-ledger)。

## 5. 三个token的反向KL

现在不用真实词表，只设三个候选A、B、C。学生的三个logit是`[0.4,-0.2,0.8]`。logit是归一化之前的分数，经softmax得到概率$p$。教师概率设为$q=[0.2,0.5,0.3]$。

```python
from mimo_v2_arithmetic import softmax, reverse_kl, direct_kl_gradient

logits = [0.4, -0.2, 0.8]
p = softmax(logits)
q = [0.2, 0.5, 0.3]
print(p)
print(reverse_kl(p, q))
print(direct_kl_gradient(p, q))
```

学生约为`[0.328879,0.180492,0.490629]`。它给B的概率比教师低，给A、C的概率比教师高。程序使用自然对数，反向KL为0.2210108607，单位为nat。

对三个logit的梯度约为：

```text
[0.0908889481, -0.2237979845, 0.1329090364]
```

梯度下降执行`新分数 = 旧分数 - 学习率 × 梯度`，所以这一步会降低A、C的分数、提高B的分数。概率之间还通过softmax相互影响，不能把梯度直接当作概率变化量。

`check_examples.py`用有限差分独立检查梯度：每次只给一个logit加减$10^{-6}$，重新计算KL，再除以两次分数间的距离。它还检查所有logit梯度之和接近零；共同平移logit不应改变概率。

这只是单个固定前缀上的三个类别。真实教师应对学生生成的每个前缀给概率，tokenizer和词表也须兼容。程序要求每个概率严格大于0且和为1，没有偷偷归一化或给零概率补平滑；输入不满足时会报错，避免把支持集问题藏起来。

## 6. 采样分布不同，单样本梯度怎么修正

假设采样系统实际用$\mu=[0.6,0.2,0.2]$生成token，训练系统中的学生仍为刚才的$p$。为了纠正出现频率差异，某token的梯度乘以$p(y)/\mu(y)$。

```python
from mimo_v2_arithmetic import (
    softmax, sample_score_gradient, expected_rollout_gradient,
)

p = softmax([0.4, -0.2, 0.8])
q = [0.2, 0.5, 0.3]
mu = [0.6, 0.2, 0.2]
print(sample_score_gradient(p, q, mu, token=0))
print(expected_rollout_gradient(p, q, mu))
print(expected_rollout_gradient(p, q, mu, bounds=(0.5, 2.0)))
```

第一行只算“这次采到A”的贡献，约为`[0.182964,-0.049207,-0.133757]`。它不必等于完整KL梯度，一次采样有噪声。

第二行枚举A、B、C的单样本贡献，再分别乘以它们在$\mu$下出现的概率并求和，结果恢复上一节的完整梯度。因为词表只有三个，我们可以精确求期望，不需要伪造大量采样日志。

第三行使用示范阈值`[0.5,2.0]`。这组阈值是教学选择，报告没有公布同样的完整训练超参数。三个重要性比值约为：

```text
A：0.548131   B：0.902462   C：2.453146
```

C超界后被直接丢弃，得到约`[0.170262,-0.180237,0.009976]`，不再等于完整KL梯度。如果把C的比值夹成2，得到的是另一种结果和另一种算法。

代码中的系数来自：

$$
\begin{aligned}
A&=\operatorname{sg}(\log q(y)-\log p(y)),\\
w&=\operatorname{sg}(p(y)/\mu(y)),\\
\ell&=-wA\log p(y).
\end{aligned}
$$

求导时，$w$和$A$当作固定数。检查程序先保存这两个数，再扰动logit计算损失变化，用这个办法验证单样本梯度。若每次扰动后又重算$A$并让它一起变化，就没有在检查同一个代理损失。

实验没有结果奖励项、领域教师调度、真实轨迹长度平均、异步采样或专家路由重放。要扩成MOPD训练，必须补全这些数据与系统条件；三token的精确期望不代表完整Agent训练已经无偏。

## 常见问题

`ModuleNotFoundError`通常是把短程序保存在了别处。将`try_one.py`和`mimo_v2_arithmetic.py`放在同一目录，按上面的命令执行。

`FileExistsError`表示结果目录已经存在，换一个输出目录即可。实验不会自动删除旧结果。

概率输入报错时，先检查是否把logit当作概率，或忘了总和必须为1。概率为0时的KL边界需要单独处理，本实验选择显式拒绝，而不是让`log(0)`进入后续计算。

小数最后几位不同可以先检查Python版本和浮点误差，但数量级、掩码位置或梯度方向不同，不能用“误差”略过。先回到等权的手算例子，再逐步增加复杂度。

## 练习与解答

### 1. 把真实权重除以它们的和，让和重新变成1，会怎样？

::: details 展开解答
这样会抵消sink对真实概率总量的缩放。对固定分数，重新归一化后的真实权重就是不含sink的普通softmax，失去这个零值槽减少信息贡献的作用。报告的输出保留真实权重和小于1的情况，不做这次补归一化。
:::

### 2. 位置4、窗口3时，为什么不能直接取数组最后三个元素？

::: details 展开解答
完整数组长度7，最后三个是4、5、6，包含未来位置5、6。应该按当前查询位置截取2、3、4。注意力的掩码与查询位置有关，不能把整条序列末尾当作每个查询的末尾。
:::

### 3. 短于128的序列，混合KV与全局对照的比例是多少？

::: details 展开解答
全部局部位置都保留，维度、字节数与长度可约掉。混合头位置系数为$39\times8+9\times4=348$，全局对照为$48\times4=192$，因此混合是对照的$348/192=1.8125$倍。窗口节省只有长度增长到超过窗口后才逐渐体现，不能把长上下文倍率套在短句上。
:::

### 4. 把学生logit按0.1的学习率更新一次，怎样检验方向正确？

::: details 展开解答
计算原始KL和梯度，令每个新logit为$z_j-0.1g_j$，重新softmax，再计算同一个固定教师下的KL。这个例子应下降，同时B的概率增加。不要直接给概率减梯度，那会绕过softmax并可能破坏概率和为1；也不要用训练后重新变化的教师比较。
:::

### 5. 既然精确期望能恢复梯度，为什么一次采样不一定朝相同方向？

::: details 展开解答
期望是按所有可能token的概率加权求和，一次采样只得到其中一项。不同项可能方向相反，有限样本会波动。增大样本数通常能降低估计噪声，但若重要性权重很极端，方差仍可能很大；如果还丢弃越界项，目标期望本身也发生了变化。
:::

### 6. 如何设计一个最小例子，区分丢弃和clamp？

::: details 展开解答
取$p=[0.25,0.75]$、$q=[0.5,0.5]$、$\mu=[0.9,0.1]$，上下界设0.5与2。两个比值约0.278与7.5，都越界。丢弃得到全零梯度；clamp则保留0.5与2作为权重，通常仍有非零更新。检查程序使用这个例子，防止把两种算法写成同一种。
:::

如果想继续做研究实验，先在小词表、多前缀数据上比较离线教师样本与学生自产前缀，再加入可核查的奖励。把每次增加的机制、控制条件和成本分别记录；原报告完整训练所缺的条件，见[带读页](../papers/mimo-v2-flash)。

接下来可从两层发布文件头倒推普通版和 Pro 的缓存差异，并把输出与表中展示值逐项核对。[Lab190](./mimo-evidence-ledger#cache-cases)
