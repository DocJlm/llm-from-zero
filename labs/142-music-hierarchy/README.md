# Lab142：一拍八层，怎样接成一段声音

## 1. 先把同一个短动机换一种演奏方式

四个音符可以先由柔和的合成音色演奏，再换一组谐波；同样的动机还可以调整速度，把AB结构改成ABA，或交换左右声道。这里先用程序生成这些条件明确的例子，再观察量化与生成模型分别改变了什么。

本实验有三层：标准库做残差量化和Music3窗口算术；NumPy仅用训练集拟合码本；PyTorch训练原创小型全局/局部模型与连续特征Flow。真实Music3需要自己的模型与运行环境，本包没有它的权重。

## 2. 世界整体分组，两份描述不会变成两个独立样本

192个世界来自4动机×3速度×2结构×4音色×2声道安排。A、B各8拍，ABA为24拍。事件先用有理数记时间，再映射采样点；特征25Hz，每世界160–400帧。八维特征分别描述音高、包络、三个谐波系数、声像、合成打击声与段落标记，是教学控制量，不是Music3潜在表示。

世界按固定哈希整体分为128训练、32开发、32测试。每世界有简短和结构化两份描述，共384请求；两种描述对应**相同数值条件**。当前小模型读的是这些数值条件，不是自然语言分词结果，因此不能拿它比较提示格式理解能力。训练每世界只进入一次样本池，评价按世界配对，不把两个格式当独立观测。

```bash
python -B build-data.py --output my-data
python -B check-data.py --data my-data --output my-data-check
python -B run-reference.py --output my-reference
python -B resource-budget.py --output my-budget
```

每次使用新的输出目录。数据校验拒绝15类错误，包括布尔索引、跨划分、错误事件采样点、篡改内容后重算SHA，以及重复JSON键。

## 3. 先选一个中心，再编码剩下的差值

对向量x，第一层选中心q₀，剩下r₁=x−q₀；下一层再为r₁选中心。八层之后应该满足：

$$
x=\sum_{j=0}^{7}q_j+r_8.
$$

`rvq-example.json`使用手写码本，其中包含零向量，故多加一层时可以选择不变，残差不会被迫增大。拟合码本没有这条逐样本保证，应该查看真实各层误差，不把两种情况混为一谈。

安装NumPy后，运行实际训练集拟合：

```bash
python -m pip install numpy==2.3.5
python -B fit-codebooks.py --data my-data --output my-codebooks
python -B check-codebooks.py --data my-data --codebooks my-codebooks --output my-codebook-check
```

首层16中心，后七层各8中心，每层10轮Lloyd更新；只使用128个训练世界的32620个特征向量。初始中心取固定训练行，空簇按误差最大、行号稳定的规则补齐，实际迭代误差与替换记录都保存在`codebooks.json`。检查将开发/测试数组单独污染后直接调用拟合函数，确认码本不变；这些污染数组本身不会通过数据校验器。

192世界的重建加残差与原向量最大差约2.22×10⁻¹⁶。它证明数值分解和保存的编号一致，不证明量化误差为零，更不证明声音好听。

## 4. 时间向前走，深度也要遵守先后

原创AR模型145864参数：全局2层、局部1层、宽64、4头、FFN128。全局只看到之前完整帧；每帧的局部分支先看全局状态，再看c₀、c₁……，依次预测下一码本。当前c₇不能倒流进预测本帧c₀至c₇的状态。

教师强制时，把不同帧的局部短序列合并为一个批次计算；采样时则一帧一帧、一码本一码本生成。因此教师强制的一次局部forward，不能直接拿来推算采样调用数。这里采样重新计算全局前缀，没有生产KV缓存；它使用已知长度，不实现Music3的预备帧/EOS或CFG。那些生产规则由标准库参考与研究记录单独讲解。

Flow为76785参数，接收一份全局和七份局部隐藏态，学习融合后预测八维特征速度；它可以联合看一段时间的特征。`mean`固定平均权重，参数少8个；`codes`改用冻结AR的码本嵌入。不同分支可见的信息不同，不能把所有差异只归给“连续或离散”这一名称。

```bash
python -m pip install -r requirements-cpu.txt
python -B check-model.py --data my-data --codebooks my-codebooks --output my-model-check
```

诊断覆盖两级因果性、padding、不同长度微批的全局分母、两项有限差分，以及带dropout的优化器/RNG恢复；18类坏检查点被拒绝。两模型各最长连续3更新，含恢复重放合计12更新。一次最终诊断19次AR整段调用、12次Flow调用；AR内部的global/local计数不要再加一遍。

初次隐藏状态检查使用逐位相等，因带梯度与无梯度执行路径约6.66×10⁻¹⁶的舍入差异失败；最终明确使用1e-10绝对容差，原失败保存在研究记录。检查点恢复要求旧优化器快照不被共享张量改写。

## 5. 一个交界处有四种不同操作

`window-examples.json`计算Music3固定端口的200帧窗口、100帧步长。跨段传递取[L−344,L−172)，不是最后172个位置；去噪期间混合旧状态，结束后恢复旧潜在；波形又按左86、右258裁切。

300帧分两窗，301帧分三窗。7500帧的74窗按固定取整与裁切，得到13247488个44.1kHz采样，约300.397秒。这是几何计算，不是模型生成时长实测。参考程序实际检查502帧数方案、32个手写RVQ算例、7组常速Flow、9组预备帧/EOS计数、2个歌词合同，以及10个拒绝用例。

Music3的30步Flow在默认两分支CFG下每窗需要60次主干预测；本包微型Flow不使用CFG，指定4步就调用4次。端口不同，不能把一个数字套给另一个。

## 6. 先核对程序信号，再安排听评

```bash
python -m pip install -r requirements-media.txt
python -B render-material.py --data my-data --world 0 --output my-material
python -B check-material.py --material my-material --output my-material-check
```

![原创程序信号的左右声道包络](material-v1/waveform.png)

示例W0000为90BPM、AB结构，生成85333个8kHz双声道PCM16采样，约10.666625秒。图上前后段左右能量交换来自显式声道安排。检查完整解码WAV、数值音高和声道能量；这些检查不替代实际听辨。

`synthesis.py`是确定性谐波/包络渲染器，不是学习式声码器。它可以用`render-material.py --sample my-sample/sample.json`把模型特征转换为程序声音；超出物理范围的控制值会裁切，并记录裁切次数。评分始终使用未裁切特征，不能用裁切隐藏失败。

## 7. 完整训练入口与实际小结果分开

完整方案见[training-design.md](training-design.md)。下面是可选的完整CPU路线，可分别换seed142/143/144：

```bash
python -B train.py --data my-data --codebooks my-codebooks --stage AR --steps 2000 --seed 142 --output my-AR
python -B train.py --data my-data --codebooks my-codebooks --stage Flow --ar-checkpoint my-AR/checkpoint.pt --steps 1000 --seed 142 --output my-Flow
python -B sample.py --data my-data --codebooks my-codebooks --ar-checkpoint my-AR/checkpoint.pt --flow-checkpoint my-Flow/checkpoint.pt --world 0 --frames 267 --steps 20 --output my-sample
python -B score-samples.py --data my-data --samples my-sample/sample.json --output my-score
```

训练入口每100步和本次结束时计算开发集的教师强制目标，保存其世界数和裁切范围。它不是生成音乐评分；完整评价还需全样本采样、失败分母、拍点/结构指标和听评。`--stop-after`在更新结束后暂停，使用相同计划参数和`--resume`写入新目录恢复。

连续运行与一步后恢复的AR/Flow两步轨迹、权重、优化器和RNG已逐项一致。包内烟雾记录只训练AR和Flow各2更新，并用8帧、4Flow步跑一次采样。W0000属于训练集，八帧未裁切特征MSE约0.891，音高控制误差约88.32半音，不能称学会了音乐。某个短前缀的段落阈值准确率为1，也不代表整首结构正确。该采样仅使用数值条件和新采样码，不把目标编号或目标特征送入生成循环。

## 8. 六个自查问题

<details><summary>有384条请求，为什么训练与评价仍以192个世界分组？</summary>

两份描述是同一世界的配对版本，且小模型读取相同数值条件。把它们拆到不同集合会泄漏同一目标；把它们当独立样本会虚增样本量。
</details>

<details><summary>重建加残差等于原向量，是否意味着量化无损？</summary>

不是。真正只保存编号时通常没有保存残差。恒等关系检查了分解过程；量化失真要单独计算最后残差或重建误差。
</details>

<details><summary>局部预测c₇时，能提前看到c₇自己的嵌入吗？</summary>

不能。预测c₇的最后输入是c₆；如果提前放入c₇，就会把答案泄漏给预测器。c₇完成后才参与后续时刻的整帧反馈。
</details>

<details><summary>为什么两种长度的微批不能直接平均各自loss？</summary>

有效帧数不同，局部均值对应不同分母。应累计首码本分子除全局帧数，残差分子除全局有效残差码数，Flow则按有效特征标量归一化。
</details>

<details><summary>复制末尾172位置，再直接拼WAV，会错在哪里？</summary>

固定参考取的是末尾前一段[L−344,L−172)。复制、逐步混合、结束恢复与86/258裁切各有职责；少掉任何一步都可能造成重复或边界错位。
</details>

<details><summary>程序能够写出WAV，是否已经完成音乐生成质量验证？</summary>

没有。原素材是规则合成信号，模型样本也只是短特征序列。有效文件、数值误差、结构遵循与真实听感需要各自的证据。
</details>
