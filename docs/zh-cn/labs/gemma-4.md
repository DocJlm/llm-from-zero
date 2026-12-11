---
id: lab-gemma-4
title: 用小张量拆开 Gemma 4：像素、音频帧与压缩 KV
description: 在CPU上逐像素验证原始patch重排，处理640点音频帧，并用独立旋转矩阵和梯度检查重建KV；保存数值与条件资源账。
kind: lab
part: 多模态输入与推理资源实验
order: 117
hardware: CPU；PyTorch；无需模型权重或API
code: labs/40-gemma4/run_lab.py
sourceChecked: 2026-09-20
prerequisites:
  - id: model-gemma-4
    title: Gemma 4模型专题
    link: /zh-cn/models/gemma-4
  - id: course-torch-autograd
    title: 自动求导
    link: /zh-cn/course/04-neural-networks/autograd
related:
  - paper-gemma-4
  - lab-gemma-3n
  - resource-memory-ledger
sources:
  - title: Gemma 4报告
    url: https://arxiv.org/pdf/2607.02770v2
    version: 第2—4页与附录，输入和缓存的条件
  - title: Unified像素处理
    url: https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified/image_processing_gemma4_unified.py
    version: patch重排与padding
  - title: Unified音频处理
    url: https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma4_unified/feature_extraction_gemma4_unified.py
    version: 原始帧，无Mel变换
  - title: JAX注意力
    url: https://github.com/google-deepmind/gemma/blob/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/nn/gemma4/_modules.py
    version: 共用原始投影、不同K/V处理与实际缓存
---

# 用小张量拆开 Gemma 4：像素、音频帧与压缩 KV

本实验完成三件能直接检查对错的事：

1. 把图像小块重新排列成大块，确认每个像素都去了正确位置。
2. 把一串采样值分成音频帧，保留最后不足一帧的有效内容。
3. 保存一份紧凑KV，再重建注意力需要的数据，核对输出、梯度和储存量。

输入是原创坐标张量、短数列和小矩阵。它们没有学习图像或语言能力；运行结果证明的是这些计算关系。对应的真实模型路线见 [Gemma 4专题](/zh-cn/models/gemma-4)，论文条件见 [报告带读](/zh-cn/papers/gemma-4)。

下载[模型家族实验包](/labs/model-family-experiments/model-family-experiments.zip)并解压。在能看到 `START.txt` 和 `labs` 的文件夹打开终端，这就是下文运行命令的根目录。本节的程序在 `labs/40-gemma4`。

## 1. 准备和运行

使用Python与CPU版PyTorch。验证记录使用Python3.12.10、PyTorch2.8.0+cpu，核心小张量为float64。已有可用PyTorch环境可以直接运行；新环境可按 [PyTorch安装入口](https://pytorch.org/get-started/locally/) 选择CPU版本。

在仓库根目录运行：

```bash
python labs/40-gemma4/checks.py
python labs/40-gemma4/run_lab.py --output labs/40-gemma4/results/my-run.json
```

第一条执行28项行为检查。第二条保存你自己的结果，包含输入形状、数值误差、反例、张量storage和资源公式结果。已有文件会被拒绝覆盖；再次实验请换一个输出名。

项目附带的 `results/observed.json` 是已经执行得到的结果。代码文件分工如下：

| 文件 | 内容 |
|---|---|
| `mechanisms.py` | 原创像素、音频、KV计算与预算公式 |
| `oracles.py` | 独立像素索引、标量求和与显式旋转矩阵 |
| `checks.py` | 正确行为、反例、边界和梯度检查 |
| `run_lab.py` | 构造输入，运行并保存结果 |

代码不导入上游Gemma实现，也不下载权重。独立核对程序有意写得慢一些，让一个坐标、一项加法都可追溯。

## 2. 像素合并：先用数值标出位置

真实Unified路线把16×16小块以3×3组成48×48大块。我们把小块缩为2×2，图像取3×12×12，仍以3×3组合，输出4个6×6RGB大块。

用下面的规则给每个像素赋值：

$$
I_{c,y,x}=1000c+20y+x.
$$

$c$ 是通道编号0、1、2，$y,x$ 是行列编号。看到1001就知道它来自通道1、第0行、第1列。这些只是定位用数值，不是合法照片颜色范围。

大块内部按“行→列→RGB”展平，第一个块的前6个值应为：

```text
[0, 1000, 2000, 1, 1001, 2001]
```

这6个数对应左上角前两个像素的RGB。输出形状为：

$$
[4,\ 6\times6\times3]=[4,108].
$$

块坐标顺序是 `(0,0),(1,0),(0,1),(1,1)`，这里写的是 $(x,y)$。

在仓库根目录执行下面的Python片段，可以单独检查：

```python
import sys
sys.path.insert(0, "labs/40-gemma4")
from mechanisms import merge_rgb
from oracles import coordinate_image, pixels_direct

image = coordinate_image()
patches, xy = merge_rgb(image)
direct = pixels_direct(image, side=6)
print(patches.shape, xy.tolist())
print(patches[0, :6].tolist())
print((patches - direct).abs().max().item())
```

最后应输出0。`merge_rgb` 通过展开与维度重排实现；`pixels_direct` 从原图按坐标逐个取数。如果二者都只是复制同一个reshape，即使犯同样的轴顺序错误也可能“通过”，所以这里用不同算法核对。

### 2.1 相同平均值，不同排列

程序在每个大块内翻转左右像素。每块里的数没变，均值相同；位置却变了。给展平向量 $p$ 一个明确依赖位置的投影：

$$
z=\sum_{j=0}^{107}j\,p_j.
$$

保存结果中，两种输入的均值差为0，投影最大差为1890。这说明原始重排和均值池化不同。

它并不说明训练好的ViT池化丢掉了所有空间信息：ViT会先根据上下文算表示。本实验只比较合并这个操作在不同输入表示上的含义。

### 2.2 投影以后，padding不会自动消失

`TinyVision` 实现缩小的输入链：

$$
\begin{aligned}
h_1&=\operatorname{LN}(p),\\
h_2&=\operatorname{LN}(h_1W+b),\\
h_3&=\operatorname{LN}(h_2+e_x+e_y),\\
z&=\operatorname{RMSNorm}(h_3)U.
\end{aligned}
$$

$p$ 是108维原始块；中间宽度6，最后输出宽度5。$e_x,e_y$ 是两条轴的可学习位置向量。所有参数是代码按明确数列构造的测试参数。

我们追加一个全零padding块，坐标为 `(-1,-1)`。这个坐标只让位置项归零；偏置和归一化参数仍可能产生非零输出。保存结果里，padding向量的绝对值之和约0.36616。最后用有效位置mask筛选，5个输出中只保留4个。

这个检查对应真实输入流程的重要一步：soft token先计算，再按有效位置放入序列。不能因为原始padding是0，就省略有效位置选择。

输入链与逐元素公式的最大差约 $2.08\times10^{-16}$。另外分别对一个像素和一个投影权重做中心差分：

$$
\begin{aligned}
L&=\sum z^2,\\
\frac{\partial L}{\partial w}
&\approx\frac{L(w+\delta)-L(w-\delta)}{2\delta}.
\end{aligned}
$$

它们与autograd吻合。测试不仅检查前向形状，也确认数值变化能沿正确像素和权重传回梯度。

## 3. 音频：一帧内补零，和补一个整帧

本实验保持真实640点帧宽。假设两条录音长度分别为641和17：

```text
录音A：640点 + 1点       → 2个有效帧
录音B：17点              → 1个有效帧

拼批次后：[2, 2, 640]
mask：   [[True, True],
          [True, False]]
```

在第2帧中，录音A保留最后1个采样、补639个零；录音B的整帧都是批次对齐生成的padding。

```python
import sys
sys.path.insert(0, "labs/40-gemma4")
import torch
from mechanisms import frame_audio

waves = [
    torch.arange(641, dtype=torch.float64),
    torch.arange(17, dtype=torch.float64),
]
frames, valid = frame_audio(waves)
print(frames.shape)
print(valid.tolist())
print(frames[0, 1, :3].tolist())
```

最后一行是 `[640.0, 0.0, 0.0]`。第一个值真实存在，即使其所在帧不完整也不能删除。

### 3.1 接到语言向量

设一帧 $a\in\mathbb R^{640}$，先做不带可学习scale的RMS：

$$
\hat a_i=
\frac{a_i}
{\sqrt{\frac1{640}\sum_{j=1}^{640}a_j^2+10^{-6}}}.
$$

然后乘矩阵 $W\in\mathbb R^{640\times3}$，得到本实验的3维向量：

$$
z_k=\sum_{i=1}^{640}\hat a_iW_{i,k}.
$$

实际12B输出宽度3840，我们只缩小投影输出宽度，保留帧划分含义。逐元素求和与矩阵实现的最大差约 $1.28\times10^{-16}$；最后部分帧的有效采样仍有梯度。

空录音在原创接口中约定为0个有效帧；不等长批次、0/1/639/640/641点都分别检查。接口要求16000Hz，遇到其它采样率明确报错。这段代码不执行重采样。

真实HF参考RMS中还可能使用float32内部计算。本实验使用float64验证公式，因此不宣称与实际bf16/float32后端逐位一致。

## 4. K/V：先把16维向量转清楚

这一部分用5个位置、每头16维。原始投影 $r_t$ 归一化为 $v_t$，K再乘非均匀scale $\gamma$，并做部分RoPE：

$$
\begin{aligned}
v_t&=\operatorname{RMSNorm}(r_t),\\
k_t&=R_t^{(1/4)}(\gamma\odot v_t).
\end{aligned}
$$

16维分成两半，旋转配对是 $(0,8),(1,9),\ldots$。只转前两对时，被旋转的坐标为0、1、8、9。角频率的指数分母仍是16：

$$
\theta_{t,j}=\frac{t}{1000000^{2j/16}}.
$$

如果把分母误写成4，第二对的角度就会不同。测试除了检查旋转前后长度不变，还用显式16×16旋转矩阵核对指定坐标和角度。只检查向量长度是不够的，很多错误旋转同样保长。

### 4.1 保存20个数，重建32个数的用途

每个位置保存16维V，另外保存K的4个旋转坐标，共20维。重建时：

- 未旋转坐标直接取 $\gamma_jv_j$；
- 旋转坐标从额外保存的4个数取回。

随后仍做完整的因果注意力。这个缩小头采用归一化Q/K风格的点积约定，函数没有再除 $\sqrt d$；这是明确选择的计算图，不是未注明的默认Attention。

```python
import sys
sys.path.insert(0, "labs/40-gemma4")
from mechanisms import tied_kv, pack_kv, unpack_kv, causal_attention
from oracles import head_fixture

raw, scale, positions, query = head_fixture()
key, value = tied_kv(raw, scale, positions)
compact = pack_kv(key, value)
restored_key, restored_value = unpack_kv(compact, scale)
full = causal_attention(query, key, value)
restored = causal_attention(query, restored_key, restored_value)
print(compact.shape)
print((full - restored).abs().max().item())
```

输出紧凑形状为 $[5,20]$。保存结果中，独立旋转矩阵与标量注意力oracle的输出误差约 $2.22\times10^{-16}$，原始投影梯度误差约 $7.11\times10^{-15}$。

另一个反例把最终K直接当成V，输出最大差约1.26681。即便两者从同一原始投影开始，后面的scale和旋转也不能忽略。

## 5. 存储：800 bytes与1440 bytes都是真的

本实验float64每个数8 bytes：

| 被计算的对象 | 量 |
|---|---:|
| 原始完整K+V，$5\times32$个数 | 1280 bytes |
| 紧凑表示，$5\times20$个数 | 800 bytes |
| 从紧凑表示取出的V视图，逻辑上$5\times16$ | 640 bytes |
| 这个V视图仍引用的底层storage | 800 bytes |
| 另行重建的完整K | 640 bytes |
| 紧凑表示和返回的完整K同时保留 | 1440 bytes |

因此“20比32少37.5%”是正确的，同时“直接重建后，手里两份返回张量比原始K+V还大”也成立。

这里只数指定张量的payload与底层storage，不是进程峰值。程序里的scatter、自动求导图、临时注意力矩阵仍可能占其它空间。实现真正的省内存推理，需要让算子直接使用紧凑表示，或分块重建、及时释放；本实验保留完整重建是为了看清等价关系。

`value_view.clone()` 能得到只占640 bytes的新storage，但复制发生时旧storage也仍在。一个view的 `numel` 变小，不会自动缩小它背后引用的整块内存。

### 5.1 用完整条件算不同尺寸的KV

下面是代码按固定配置计算的**KV数值所占空间（payload）的公式结果**。统一batch=1、长度32768、每元素2 bytes；GiB=bytes/$2^{30}$。不含权重、元数据、量化scale、媒体输入、激活和工作区。

| 型号 | 所有层全长K+V | 真正保留局部窗口，并按共享来源保存 | 再紧凑保存适用全局KV |
|---|---:|---:|---:|
| E2B | 1.312500 GiB | 0.193359 GiB | 0.193359 GiB |
| E4B | 3.062500 GiB | 0.519531 GiB | 0.519531 GiB |
| 12B | 10.500000 GiB | 0.812500 GiB | 0.625000 GiB |
| 26B-A4B | 6.875000 GiB | 0.820312 GiB | 0.585938 GiB |
| 31B | 27.500000 GiB | 3.281250 GiB | 2.343750 GiB |

第二列与后两列是不同储存假设。E2按12个局部来源层、3个全局来源层计；E4按20个局部、4个全局来源层计。其它型号没有这里的跨层共享。E2/E4不采用全局K=V压缩，最后两列相同。

一个独立的局部层，若实际只保留窗口 $w$：

$$
M_{\mathrm{local}}
=B\min(T,w)\,H_{\mathrm{KV}}\,(2d)\,s.
$$

其中 $B$ 是batch，$T$ 是序列长度，$H_{\mathrm{KV}}$ 是KV头数，$d$ 是头宽，$s$ 是每元素bytes。若实现分配全长，应把 $\min(T,w)$ 改成 $T$。

启用紧凑表示的全局层则为：

$$
M_{\mathrm{global}}
=BT\,H_{\mathrm{KV}}\,(1+p)d\,s.
$$

改变上下文长度后，全局项线性增长；真正的局部环形缓存达到窗口以后不再增长。这是存储关系，不能由此推出训练注意力矩阵或prefill临时量也固定不变。

## 6. 参数账怎样独立检查

实验还按固定尺寸逐张量计数：

- E2/E4 PLE分别为2348810240、2818572288参数。
- 12B视觉输入第一段35176704，加输出投影后49922304。
- 原始音频投影为2457600。
- 26B单层路由专家与共享FFN矩阵，总量779108352，单token选中部分65421312；仅这些矩阵的比值为11/131。

这些是整数公式，并没有创建对应的大张量。测试用独立的张量形状清单核对视觉参数加总；FFN账明确不含router、norm、Attention与Embedding。不能用它直接预测整模型速度。

## 7. 排错与扩展

若像素形状正确但oracle不同，先打印第一个大块的前几个值。RGB顺序、大小块的行列顺序都可能出错。不要只拿随机张量比较均值，均值看不见排列问题。

若音频最后一帧消失，检查mask是按“是否有原始样本”判断，还是错误地要求凑满640点。若时长翻倍，先核采样率，不要把帧宽直接当毫秒。

若KV输出不同，按顺序检查RMS的eps和scale、RoPE坐标配对、频率分母、被保存的旋转坐标，以及因果mask。测试还验证：改变第4、5个位置的原始投影，不会改变前3个位置输出。

可以继续尝试三个有明确问题的对照：把旋转比例改成0和1；把上下文从32768增到65536；在紧凑表示上另做量化并观察输出误差。前两个已有边界检查，最后一个需自己补量化元数据和误差评测，不能沿用当前未量化的精确等价结论。

## 8. 练习

### 1. 第一块第2个像素的RGB为什么是1、1001、2001？

<details><summary>展开解答</summary>

它在第0行、第1列，三个通道分别为0、1、2。代入 $1000c+20y+x$，得到1、1001、2001。若代码输出0、1、2开头，可能先把整个通道展平，而不是按每像素RGB排列；总形状仍可能完全正确。

</details>

### 2. 怎样构造“均值检查能通过，空间投影检查失败”的输入？

<details><summary>展开解答</summary>

在每个大块内交换左右两列，保留数值多重集合。均值不变，但按空间顺序展平后的向量改变。用不同位置不同权重的投影，例如 $z=\sum j p_j$，便能分辨。只有所有投影权重相同或输入具有相应对称性时，这个投影也可能看不见交换。

</details>

### 3. 1281个采样需要几帧？30秒录音的750帧是否就是整个提示长度？

<details><summary>展开解答</summary>

1281点需要3帧，最后1个采样所在帧有效。30秒、16kHz是480000点，除以640为750帧，但提示还含文字、模态边界和可能的图像位置，因此整个提示不止750个位置。

</details>

### 4. 为什么检查RoPE前后向量长度相同，还不足以证明实现正确？

<details><summary>展开解答</summary>

错误的配对或错误角度也可能形成正交旋转，同样保长。必须检查指定配对和频率。本例第二对是坐标1、9，角度为 $t/1000000^{2/16}$；用显式矩阵作用于基向量可以核对该坐标的sin/cos输出。

</details>

### 5. V视图逻辑640 bytes、底层800 bytes；clone后是不是立刻少160 bytes？

<details><summary>展开解答</summary>

clone产生新的640-byte存储。只要紧凑表示或原视图仍被引用，旧800-byte存储还在；同时保留时反而增加内存。要降低常驻量，需要所有旧引用可以释放，并考虑额外旋转K坐标是否仍需保存。不能仅从新张量numel判断总体内存。

</details>

### 6. 12B条件KV从32768位置增到65536，紧凑总量变成多少？

<details><summary>展开解答</summary>

在batch1、2 bytes、局部确实只留1024窗口的条件下，40个局部层合计固定0.3125GiB；8个紧凑全局层从0.3125GiB变成0.625GiB，总计0.9375GiB。若局部层仍分配全长，结果不同；以上也未计重建K和其它工作区。

</details>
