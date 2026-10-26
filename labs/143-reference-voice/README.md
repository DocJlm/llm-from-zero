# Lab143：参考声音里，哪些信息可以带过去

本实验配合MiniMax Speech专题，使用原创程序控制特征理解参考条件、内容泄漏与可逆密度。它不是自然语音模型，也不是MiniMax私有实现。完整CPU至多GPU方案见[training-design.md](training-design.md)，来源与复用见[SOURCES.md](SOURCES.md)。以下命令在解压后的目录运行，输出目录须尚不存在。

## 1. 同一种音色，给它另一段内容

两段声音可以使用同一套音色参数，却播放不同的符号序列。我们希望参考编码器带来音色信息，而不是提前交出目标内容。这里的“符号”只是8种原创程序类别，不对应人类语言音素；12个符号按不同节奏形成36或60帧控制特征。

先看包内`data-v1/targets.jsonl`和`references.jsonl`。1024个目标世界与64段参考分开编号、分开生成，参考序列也不出现在目标序列集合中。请求另外保存两边的ID、校验值、划分和节奏。把文件名改一下，不能使同一目标合法地变成参考。

## 2. 先把世界和参考池分开

16种程序音色、32条目标序列、两种节奏组成1024个目标；另有两条参考序列，每种音色各配两节奏，形成64段参考。目标划分如下：

| 用途 | 数量 | 要检查的问题 |
|---|---:|---|
| 训练 | 576 | 12种训练音色、24条训练内容、两节奏。 |
| 开发 | 112 | 两种开发音色与28条允许内容，不进入参数优化。 |
| 未见音色测试 | 128 | 两种测试音色与32条内容。 |
| 已见音色、新内容测试 | 96 | 12种训练音色与4条测试内容。 |
| 保留 | 112 | 不混入上述成绩，扩展实验另登记。 |

```bash
python -B build-data.py --output my-data
python -B check-data.py --data my-data --output my-data-check
python -B run-reference.py --output my-reference
python -B resource-budget.py --output my-budget
```

检查器不仅重算SHA，还对照登记的生成规则，拒绝错误角色、重写划分、重复ID、改目标文字、参考音色不符、布尔整数和非有限值。即使修改内容后重新计算SHA，语义违规仍会被拒绝。包内14个负例保存了这类边界。

## 3. 密度拉宽以后，高度也要变

将随机变量z变为u=az+b。若a=2，区间长度翻倍，密度应减半，才能保留原来的概率质量：

$$
q_u(u)=\frac{q_z((u-b)/a)}{|a|}.
$$

标准库练习覆盖135组正负尺度、平移、均值和方差，将密度积分与解析KL核对。漏掉雅可比项会使概率质量不再等于1；单个样本的对数密度差为负，却不一定是错误，因为KL需要求期望。

同一份`reference.py`还给出错误率分母的反例：1词句全错、99词句全对，按总词数计算是1%，逐句平均是50%。余弦相似度拒绝零范数和不匹配维度。32组规范化规则只是固定文档的离线真值表，没有请求真实服务。

## 4. 参考编码器与因果前缀

```bash
python -m pip install -r requirements-cpu.txt
python -B check-model.py --data my-data --output my-model-check
```

联合训练方案用两层卷积将参考特征压成16维条件，再交给两层、宽64的Transformer。前缀还含完整目标符号序列与目标节奏；后面的声音位置只读取前缀和此前帧。前缀不能反过来读取未来声音，否则第二层可能经由前缀偷看答案。

实现有joint、frozen和prompt三条路线。frozen先训练12类音色分类器，再冻结参考编码器；prompt直接给独立参考帧作为前缀。prompt预留固定60个参考位置并屏蔽空位，避免同一例子随批内其他参考长度改变位置编号。它提供的信息量和参数量不同，不能将差异全归给“是否联合训练”。

实际参数为joint/frozen各106232，frozen可训练86344；prompt为85256。分类器共20092参数。有限检查验证了未来目标扰动不改变此前预测、padding不改变有效位置、采样不读取目标特征值，以及梯度和冻结边界。训练时仍用教师强制，采样时逐帧重新计算前缀；没有生产KV缓存、EOS学习或自然语音对齐。

## 5. 两个潜在表示，再接一个速度模型

连续表示模型将8维特征编码为4维正态参数。plain直接约束正态后验；flow增加两层交替仿射耦合，保持一半变量不变，再用它计算另一半的尺度与平移：

$$
u_A=z_A,\qquad u_B=z_B\odot\exp(s(z_A))+t(z_A).
$$

每层尺度经过有界tanh，正向logdet是尺度之和，逆向先减平移再除尺度，层次也反过来。诊断将整张4×4雅可比的行列式与程序logdet对照，并检查逆变换。重建使用变换前的z，变换后的u用于与标准正态比较；这条约束路径与后面的Flow生成是不同模块。

重建损失按有效标量，KL按有效帧分别归一化：

$$
L=\frac{\sum_{t,j}\mathrm{MSE}_{t,j}}{N_{\mathrm{frame}}\,8}
+0.01\frac{\sum_t\mathrm{KL}_t}{N_{\mathrm{frame}}}.
$$

plain和flow分别3088、3544参数。后续9028参数的速度网络使用冻结AR的64维状态作为条件，学习噪声到冻结编码器后验均值的路径；它并未学习完整后验分布。完整采样先由AR产生自身历史，再进行Flow积分，不把目标特征或目标潜在变量交给生成循环。

## 6. 完整训练、恢复与声音条件适配

下面给出单个seed的完整更新预算，可分别换为143、144、145。完整训练不是执行本手册的前置条件；包内记录只有有限检查。

```bash
python -B train.py --data my-data --stage Encoder --steps 500 --output my-encoder
python -B train.py --data my-data --stage AR --mode joint --steps 2000 --output my-AR
python -B train.py --data my-data --stage AR --mode frozen --encoder-checkpoint my-encoder/checkpoint.pt --steps 2000 --output my-frozen
python -B train.py --data my-data --stage AR --mode prompt --steps 2000 --output my-prompt
python -B train.py --data my-data --stage Latent --mode plain --steps 1000 --output my-plain
python -B train.py --data my-data --stage Latent --mode flow --steps 1000 --output my-latent
python -B train.py --data my-data --stage Flow --ar-checkpoint my-AR/checkpoint.pt --latent-checkpoint my-latent/checkpoint.pt --steps 1000 --output my-flow
```

`--stop-after`在优化更新结束时暂停；保持计划步数、seed、batch和其他合同不变，用`--resume`在新目录接续。检查点保存优化器、RNG、训练ID、参考选择规则、代码与父检查点身份。先完整验证再修改模型；优化器状态深复制，防止恢复后把旧快照的步数一起改掉。八条诊断路径均核了连续3步与1+2恢复；真实CLI另外核了AR和Flow的轨迹、权重、优化器与RNG全等。

PVC冻结AR，只优化16维声音条件。下例为音色14开放4个适配世界；目标904不属于其适配内容。它不再是“未适配声音”的零样本成绩：

```bash
python -B train.py --data my-data --stage PVC --ar-checkpoint my-AR/checkpoint.pt --voice 14 --adapt-worlds 4 --steps 100 --output my-PVC
python -B sample.py --data my-data --ar-checkpoint my-AR/checkpoint.pt --pvc-checkpoint my-PVC/checkpoint.pt --world 904 --output my-adapted
```

分类器与PVC不在训练循环中查看最终测试成绩。其他阶段的开发结果是逐世界教师强制目标的宏平均，不是自然语音质量。`full_design_budget_reached`只表示该阶段达到预设更新数且未裁帧，不能代替其他配置、三seed或整项实验验收。PVC与Flow组合因条件分布改变而明确拒绝，需另设计和训练相应对照。

## 7. 先看控制误差，再谈声音

```bash
python -B sample.py --data my-data --ar-checkpoint my-AR/checkpoint.pt --latent-checkpoint my-latent/checkpoint.pt --flow-checkpoint my-flow/checkpoint.pt --world 0 --flow-steps 20 --output my-sample
python -B score-samples.py --data my-data --sample my-sample/sample.json --output my-score
python -B render-material.py --data my-data --output my-material
python -B check-material.py --material my-material --output my-material-check
```

包内烟雾训练各路径最长连续3更新，AR、AR+Flow、PVC各只有一个8帧样本。前两者是训练世界W0000，未裁切特征MSE约0.986与0.559；适配后的W0904约0.792。三个符号准确率为0、0.125、0.125，不能称学会发音，不能据此比较完整方法优劣。`original_split`保留原始划分，PVC结果须连同其适配协议阅读。

![同一程序音色的独立目标与参考波形](material-v1/waveform.png)

`material-v1`中的两个原始程序信号各11520采样、8kHz单声道PCM16，即1.44秒。完整解码后首帧频率峰分别约134Hz与146Hz，与控制值相符；不同内容改变音高，底层音色安排相同。8维表示只保留三个谐波权重的合计，渲染器按固定比例分配到二、三次谐波，不逐项还原原始三个权重，也不是学习式声码器。

若要画图，可安装`requirements-plot.txt`并运行`python -B plot-material.py --material my-material`。渲染模型控制值时用`--sample`，记录物理范围裁切次数；评分始终使用未裁切特征，不能用裁切藏起错误。文件解码、数值测量、实际试听与自然语音听评各自独立，这批新信号没有实际听评。

## 8. 六个自查问题

<details><summary>为什么不把所有1088段材料一起随机划分？</summary>

64段参考与1024个目标承担不同角色。目标又按音色与内容划分；混洗会让同音色或同内容跨集合，无法回答未见音色和未见内容的问题。
</details>

<details><summary>参考文字不同，是否就证明编码器没有内容信息？</summary>

没有。不同参考是隔离条件之一，还要换参考内容、节奏等因素检查条件漂移。联合训练本身不保证表示已完全解耦。
</details>

<details><summary>为什么前缀也不能读取声音的未来位置？</summary>

若前缀读到未来，后续层可通过前缀间接取得答案，即使声音内部用了三角遮罩仍会泄漏。应检查整个信息路径。
</details>

<details><summary>把重建与KL的总和一起除以8倍帧数，有什么问题？</summary>

重建按8个目标标量计数，KL在这里已经将4维潜在求和为每帧一项。共同除8倍帧数会额外把KL缩小八倍，改变两项权重。
</details>

<details><summary>只优化16个参数，是否仍属于零样本推理？</summary>

不属于原来的无适配设置。PVC读取指定声音的适配数据并更新条件向量，应报告适配数量、内容隔离和更新预算。
</details>

<details><summary>生成器能写WAV且频率正确，是否说明语音自然？</summary>

不能。这里是程序振荡器和原创控制特征，没有人类语言发音。数值正确只支持所检查的物理与数据合同，不能替代自然语音识别或听评。
</details>


## Seed声音原创伴随包

[seed-audio-v1](../106-speech-generation/seed-audio-v1/README.md)增加14组可运行有限核查和独立保存记录复核，覆盖上下文概率、语义提交、奖励平顶与历史表格。DESIGN.md冻结B1/B2材料、划分/对照、C真实媒体/盲听/计时和D CPU至多GPU资源与恢复；新增B/C/D入口尚未实现或执行。原代码、材料和结果不重写，不把算术通过当新的语音模型成绩。
