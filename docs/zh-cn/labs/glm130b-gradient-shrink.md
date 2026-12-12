---
id: lab-glm130b-gradient-shrink
title: 用CPU区分缩梯度与缩小参数更新
description: 真实运行标量自动求导、SGD与Adam，检查共享路径、历史矩、裁剪、衰减和半精度溢出，再设计完整模型比较。
kind: lab
part: 开放模型与研究实验
hardware: "CPU，标量自动求导与优化器对照"
order: 141
prerequisites:
  - id: course-torch-autograd
    title: 自动求导：让手算的链式法则变成可检查的程序
    link: /zh-cn/course/04-neural-networks/autograd
related:
  - paper-glm130b
  - paper-glm
  - lab-glm-blank-infilling
  - course-optimizers-learning-rate
  - course-training-stability
  - lab-small-language-model-project
goals:
  - 区分前向数值、局部梯度与参数实际增量
  - 用Adam历史、共享路径与全局裁剪反驳过度概括
  - 定位缩放前已发生的半精度溢出
  - 写出共同数据和目标预算下的单卡与四卡研究
code: labs/127-glm130b-gradient-shrink/README.md
sources:
  - title: GLM-130B原报告
    url: https://arxiv.org/abs/2210.02414v2
    version: v2，2023-10-25；EGS机制来源，非本实验的模型结果
  - title: 官方训练日志
    url: https://github.com/zai-org/GLM-130B/blob/212215c54f8a9da2deed51455868305235664370/logs/main-log-en.md
    version: 固定文字记录；EGS调度及重启历史
  - title: PyTorch detach
    url: https://docs.pytorch.org/docs/2.9/generated/torch.Tensor.detach.html
    version: 2.9 API语义与共享存储说明
  - title: PyTorch AdamW
    url: https://docs.pytorch.org/docs/2.9/generated/torch.optim.AdamW.html
    version: 2.9签名与更新算法
---

<script setup>
import GlmWindows from '../../.vitepress/theme/components/GlmWindows.vue'
</script>

# 用CPU区分缩梯度与缩小参数更新

把某层梯度乘0.1，听起来像让它每次少改一点。但“梯度是多少”和“优化器最后改多少”之间，还隔着归一化、历史状态、裁剪和衰减。本实验用两个数字把这些环节拆开，让你能先手算，再用真实自动求导检查。

e代表一处嵌入输出，w代表后续投影，只是标量教学类比。标量程序使用 CPU 版 PyTorch。第 3 节另附四层模型的短程训练，直接展示保存的读数。两项都不需要预训练权重。

## 1 下载、运行并保存原始结果

下载[Lab127完整练习包](/labs/127-glm130b-gradient-shrink/glm130b-gradient-shrink-v3.zip)，解压后先读`START.txt`。还可查看[输入](/labs/127-glm130b-gradient-shrink/case-v1.json)、[保存的CPU结果](/labs/127-glm130b-gradient-shrink/cpu-report-v2.json)、[Python程序文本](/labs/127-glm130b-gradient-shrink/inspect_gradient.py.txt)、[完整研究设计](/labs/127-glm130b-gradient-shrink/research-design-v1.txt)与[下载校验值](/labs/127-glm130b-gradient-shrink/SHA256SUMS.txt)。程序文本单独下载后需改名为`inspect_gradient.py`，与输入放在同一目录。

先按[自动求导课程](/zh-cn/course/04-neural-networks/autograd)准备Python和PyTorch。保存记录使用Python3.13.7、PyTorch2.9.1+cpu；程序不需要GPU。从解压根目录运行：

```sh
python -B -X utf8 labs/127-glm130b-gradient-shrink/inspect_gradient.py --out labs/runs/my-gradient-check
```

输出目录必须尚不存在。程序保存输入、脚本副本、两者SHA-256和`report.json`。包内v1和v2原件都保留：v2增加输入数值和输出文件名碰撞保护，默认数值结果相同。读者包包含配套Markdown、来源说明和许可，不含上游正文、模型、语料或Python依赖，也不是离线整站。

想试α=0，把输入复制到解压根目录并命名`case-alpha-zero.json`，只改`alpha`为0，再运行：

```sh
python -B -X utf8 labs/127-glm130b-gradient-shrink/inspect_gradient.py --case case-alpha-zero.json --out labs/runs/my-alpha-zero
```

不要把输入命名为`report.json`或程序同名，也不要复用旧输出目录。程序拒绝重复JSON键、布尔值冒充数值及非有限输入；这些拒绝帮助保留一次实验的真实身份。

## 2 前向不变，反向为什么改变

默认e=2、w=3、目标1。输出we=6，损失`(we−1)²/2=12.5`。链式法则给e梯度15、w梯度10。

EGS令`h=αe+(1−α)detach(e)`。数值上h仍为e，自动求导却只沿第一条支路回来。α=0.1时，e梯度1.5，w梯度仍10。直接使用h=0.1e则不同：输出0.6、损失0.08，梯度−0.12/−0.08。它改变了前向问题，不是同一种操作。

到[带读页的梯度交互](/zh-cn/papers/glm130b)切换独立参数与共享参数。若输出也使用同一个e，预测为e×h；原参数梯度12，EGS0.1后是6.6，不是1.2。原因是输入支路贡献0.6，输出使用支路仍贡献6，自动求导把两者加到同一个参数上。

`detach`也不是复制一块新存储。此例没有原地修改它；若改写共享存储，前向数据可能一起变化。报告`gradients`与`shared_output_path`分别保存上述检查，不能只截一行梯度就推所有共享结构的结论。

## 3 梯度进入优化器以后发生什么

无动量、无衰减、无裁剪的SGD按“学习率×梯度”改参数。学习率0.01下，原e下降0.15；EGS0.1后下降0.015，输入学习率乘0.1也下降0.015。这个相等依赖这里列出的条件。

Adam还用梯度的历史均值和平方均值调整尺度。历史为0、无衰减时，15与1.5的第一步都约下降0.01；把输入学习率改成0.001，才使其约下降0.001。下面切换优化器、历史和裁剪，观察三行的实际Δ。

<GradientShrinkLab mode="updates" />

已有共同一次Adam更新后，默认三行的第二步e下降量约为0.009998、0.007492、0.001000。它们共享同一份前序参数和历史矩；不是给三个条件分别先训练到不同位置再比较。α=0时，已有历史仍可推动e，学习率0则阻止这一步。

再启用全局裁剪。默认原梯度15/10合计范数约18.0278，裁后约0.8321/0.5547；EGS的1.5/10范数约10.1119，裁后约0.1483/0.9889。w的原梯度没有变，但裁剪系数变了，所以它的实际更新也可能改变。

衰减是另一条途径。程序单列“α=0、无历史、AdamW衰减0.1”，即使e梯度为0，学习率0.01仍使e从2下降到1.998。这个对照不混入上面无衰减的三行比较。报告中的`first_steps`、`after_shared_history`与`global_clipping`各自保留起点、原梯度和结果。

### 梯度缩到一成，词表实际改了多少？ {#word-update}

把标量换成一张有 262 行、每行 128 个数的词嵌入表。现在有 33,536 个数，怎样看出整张表改了多少？先用更新后的表减去更新前的表，再把所有差值平方、求和、开平方。下图称这个量为“参数改变量的范数”。同样的算法也能衡量一整张梯度表的大小。

[下载四层模型补充包](/labs/glm-windows/glm-windows.zip)。如果刚做完[补空与断点练习](./glm-blank-infilling#leak-by-layer)，直接沿用那次的 `my-train.json`，它已经包含这里的三种条件。只想核对保存的读数时，第一条命令就够了。想自己训练时，按包内 `START.txt` 准备 CPU 版 PyTorch 和 NumPy，运行后两条。

```sh
python -B -I -S labs/126-glm-blank-infilling/short_cpu/read_runs.py --window 1
python -B -X utf8 labs/126-glm-blank-infilling/short_cpu/short_train.py --out my-train.json
python -B -I -S labs/126-glm-blank-infilling/short_cpu/read_runs.py --train my-train.json --window 1
```

从种子 17 的第一步开始。三组用相同的初始权重和四段输入。原条件的学习率是 0.000002。第二组只在输入词嵌入这一条路上把梯度乘 0.1。第三组只把这张表的学习率乘 0.1。先选“裁剪前的梯度范数”，再选“参数改变量的范数”，观察哪一条缩到了一成。

<GlmWindows mode="step" />

<details class="check-question"><summary>梯度从 0.8974 降到 0.08974，为什么表的改变量几乎一样？</summary>

第一次更新前的两份历史矩都是零。做完偏差修正，Adam 对一个分量的主要计算是把梯度除以“梯度的绝对值加一个很小的数”。只要梯度绝对值远大于这个小数，分子和分母一起缩小，商就变得很少。输入表在这里还关闭了权重衰减。

第一步整张表的改变量，原条件约 0.00019197，只缩梯度约 0.00019166，只缩学习率约 0.00001919。三个数都来自更新前后的权重。这个解释有第一步和小分母项两个前提，不能直接套到整个训练过程。

</details>

<details class="check-question"><summary>为什么没碰位置表，它的梯度也会跟着变？</summary>

在第一个窗口，原条件与只缩词嵌入梯度的条件下，第一维位置表的原始梯度范数都是 0.83317。两组的全局梯度范数分别约 7.84132、7.79032。为把全局范数压到 1，所有参数都要乘同一个组内系数。两组的系数不同，位置表裁后的范数就变成约 0.10625、0.10695。可以在 `steps` 的 `grad.anchor` 与 `clipped.anchor` 核对。

</details>

<details class="check-question"><summary>把输入梯度缩到零，输出那条路也断了吗？</summary>

先看标量报告的 `shared_output_path`。同一个 e 既提供输入又乘在输出上，α 变成 0 时，输出支路仍给它留下 6 的梯度。四层实验专门把输出头分开，让这条路不再改输入词表。与绑定版相比，多出的参数正是 262×128＝33,536 个。

</details>

<details class="check-question"><summary>第八步的差值能单独归因于这一次缩放吗？</summary>

三组仍拿到同样的四段、18 个目标，但之前七次更新已经改变了权重和历史矩。要只问某一步的缩放效应，可以从同一个保存点分出两份完全相同的状态，再改变一个选项。上面标量实验里“共同一次 Adam 更新后”的对照就是这个做法。

</details>

在[后续模型的训练安排](/zh-cn/models/chatglm-glm4#_2-让短对话更好-训练和推理各做了什么)里重新找一次版本名。这里核的是 GLM-130B 的一个梯度操作。要把结论写到另一个版本名下，还得找到那个版本在相同位置执行该操作的说明或源码。同一家族的名称不能替你补上这条证据。

### 两边各算一次平均，为什么合起来会变 {#uneven-targets}

第一个更新窗口有四段补空题。左边的进程负责两段，共 19 个需要预测的目标。右边也是两段，却只有 15 个目标。假设左边每个目标对某个参数的梯度都是 1，右边都是 0。这时应该得到多少？

- 每个目标占一票，结果是 19/34，约 0.559。
- 两边各占一票，先在左边算出 1，右边算出 0，再平均，结果是 0.5。

先确定要哪一种。这里要和一个进程把四段一起算、再除以 34 的结果对齐。[PyTorch 的分布式数据并行](https://docs.pytorch.org/docs/2.7/generated/torch.nn.parallel.DistributedDataParallel.html)在这份代码里会把两个进程的梯度平均。于是每个进程先把本地损失**求和**，再乘 2/34。设两边梯度之和分别是 $G_0$ 和 $G_1$，最后合并得到

$$
\frac{1}{2}\left(\frac{2G_0}{34}+\frac{2G_1}{34}\right)
=\frac{G_0+G_1}{34}.
$$

如果两边先分别除以 19 和 15，右边每个有效目标得到的权重就比左边更大。即使两个进程收到完全一样的同步结果，仍然可能和整批参照不一致。

想自己核对，先用上面的读取命令查看第一个更新窗口的 `Left/right targets`。再在解压目录的 `research/reading/glm-replicas-20261211.json` 找到第一行结果。比较 `global.max_abs` 和 `local.max_abs`。两项都是与单进程整批梯度相比，取所有参数分量中最大的绝对差。前者约为 4.16 × 10⁻¹⁶，后者约为 0.02325。

要亲自启动两个 CPU 进程，请另用一个支持 Gloo 的独立环境。在 64 位 Windows、Python 3.13.7、PyTorch 2.7.1+cpu、NumPy 2.3.5 上复跑，五种条件各八个窗口的报告与包内记录相同。旧说明中 NumPy 1.26.4 是当时实际导入的版本。[该版本的官方支持范围](https://github.com/numpy/numpy/releases/tag/v1.26.4)到 Python 3.12 为止。用 3.13 复做时，可在新环境里按下面的组合准备。

```sh
python -m pip install numpy==2.3.5
python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
python -B -X utf8 labs/126-glm-blank-infilling/short_cpu/two_replicas.py --out my-pair.json
python -B -I -S labs/126-glm-blank-infilling/short_cpu/read_runs.py --pair my-pair.json --window 1
```

打开自己的 `my-pair.json` 对照，保留实际差异。实验固定每种条件的初值，比较裁剪前的梯度，一次参数更新也没做。不能把用时当作两张显卡的训练速度。再回到[第 1210 节的微批例子](/zh-cn/course/12-training-systems/data-parallel-training#three-plus-one)，看看把左边的两段拆成两个微批时，哪些分母也要一起变。

## 4 梯度已经溢出，缩小还能救回来吗

程序另设固定负对照e=10、w=100、目标1，输出1000，损失以FP32计算为499000.5。反向到缩放节点时，FP16梯度已是inf；乘0.1仍为inf。相同标量关系在FP32下，到达节点的梯度是99900，缩后9990。

这说明应记录“第一个非有限值在哪里出现”，不能仅看到输入层梯度异常，就认为在任何位置乘小数都能恢复。α=0时，已经出现的inf乘0可能成为NaN，而不是可靠冻结。

这里是CPU上的半精度标量反向，不是GPU混合精度模型训练。GLM-130B真实运行还涉及多层网络、损失缩放、材料和恢复历史；[原文带读](/zh-cn/papers/glm130b)保留这些条件。负对照故意保存非有限结果，不把它写成一次成功训练。

## 5 把机制问题写成完整模型研究

完整协议比较baseline、输入EGS0.1、输入学习率0.1三个条件，各用17、29、43三个初始化seed，共9个主FP32运行。沿用[Lab121](/zh-cn/labs/small-lm-project)固定TinyStories材料：训练15902篇、验证4098篇、确认2000篇；那次去重效果比较因两组相同而停止，这不妨碍在新协议下比较优化机制，也不能冒充新盲测材料。

模型采用[Lab126](/zh-cn/labs/glm-blank-infilling)的教学补空布局，字节词表262、4层、宽128、4头，输入输出解绑，共901376参数。EGS只放在词嵌入输出上，再加两维位置表；输入权重不衰减，以避免另一个变化混入输入步长比较。它不是GLM-130B的一维RoPE、GeGLU或DeepNorm结构。

预先冻结128000个样本出现、损坏位置和片段顺序；每窗口64段，共2000窗口。真实有效B目标数D由准备程序算出，不能把每段最大长度当作实际监督数。主终点比较共同预算的最后状态；失败要留下窗口、参数、数据偏移和首次异常位置，不能只保留幸存seed。

可选FP16轨道再增加9个计划运行，单独记录损失缩放与跳步。它的预算是2000个尝试窗口，溢出跳步仍消耗该窗数据、学习率按窗推进，成功更新另计；连续20次跳步等条件触发停止。两轨共 18 个完整规模的计划运行，均未执行。

## 6 从CPU短程到单卡和四卡

当前标量程序每次执行24次反向与13次标量优化器更新。补充包已用每批 4 段、共 8 个窗口检查输入标签、未来位置、参数组、梯度与保存恢复。三种条件分别运行了三个种子。进入完整训练前，还需用真实最长布局完成单卡 2 窗口预检。参数、梯度和两个Adam矩的FP32元素载荷16P=14422016B，只是内存中的一部分，激活、缓存和运行库另测。

完整单卡每微批2段、累积32；Linux/CUDA/NCCL四卡每rank微批2段、累积8。不同段的监督数不同，应将局部NLL和按共同D与DDP平均规则缩放。每张卡仍持完整参数和优化器，不能直接将16P除以4。

完整设计还规定初始化与材料SHA、验证/确认时机、学习率、精度、检查点RNG和各rank恢复。没有测量前不填吞吐、峰值或硬件费用。先保存默认/α0两份CPU报告，解释一个“梯度变小却不同比例减小更新”的反例，再核对四层实验和完整研究之间还缺哪些证据。
