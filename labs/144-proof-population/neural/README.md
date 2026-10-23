# 从规则候选到实际生成的 token

这里是Lab144的神经训练入口，配合上一级CPU证明内核使用。它没有MiniMax预训练权重；小模型从本书原创数据开始学习。先读[CPU核心](../README.md)，再按本页运行。所有命令在`labs/144-proof-population`执行，输出目录必须尚不存在。

## 1. 生成错了，应该留下什么

输出一串不能解析的token也是实际结果。`sample.py`保存原始token、原策略对数概率、结束标记、解析错误和输入/输出计数；不会用参考答案替换失败输出。候选池、裁判、局部修补和排序的接入见[在线搜索说明](ONLINE.md)；本页保留训练阶段本身的范围。

模型是2层、宽96、4头、前馈宽384、上下文256的因果Transformer，输入输出嵌入共享，共279168个可训练参数。数字编码保留正负号与每一位，不能把大整数先转成浮点特征再称精确证明。

## 2. 长证明怎样放进256个位置

固定词表有320项：四个控制标记、256个UTF-8字节，以及60个常见JSON字符串。可逆编码保留中文、转义、整数与原始证书；它不是前一版本的JSON词法计数。

训练把目标切为至多128个token的段，每段输入保留此前上下文且总长不超过256。每个目标token恰好监督一次，提示词和右侧填充不计算损失。生成每一步取最后256个token，完整输出继续保存。训练分段时的上下文重置与生成滚动位置并不完全相同，这是小模型基线的限制；很长的证明会丢失较早条件，不能把“没有截掉目标”说成“保留了全部条件”。

## 3. G先学习完整参考证书

```bash
python -B neural/train.py --data data-v2 --stage G --updates 2000 --global-batch 16 --seed 144 --out runs/g-144
```

G只从train题的参考证书学习；dev单独报告教师强制损失，test/unseen不会进入训练。2000是完整设计预算，非已跑结果。默认global batch16指16个训练窗口；每次更新用全局有效目标token数归一化。AdamW学习率3e-4、weight decay0.01、梯度裁剪1.0，正常完整计划先100更新warmup再余弦降低。短诊断少于100更新时warmup缩为该诊断总更新数，并写入context。

本批G实际只跑3更新。若要复核短恢复，三个命令保持同一总预算，分别采用`--updates 3`、再加`--stop-after 1`、再换新目录加`--resume <一轮目录>/checkpoint.pt`。三个命令的global-batch、seed、dev-problems和其他参数须一致。

## 4. V和F的数据从哪里来

```bash
python -B neural/prepare.py --data data-v2 --stage V --source runs/g-144/checkpoint.pt --out corpora/v-144
python -B neural/train.py --data data-v2 --stage V --source runs/g-144/checkpoint.pt --corpus corpora/v-144 --updates 2000 --seed 144 --out runs/v-144
python -B neural/prepare.py --data data-v2 --stage F --source runs/g-144/checkpoint.pt --verifier runs/v-144/checkpoint.pt --out corpora/f-144
python -B neural/train.py --data data-v2 --stage F --source runs/g-144/checkpoint.pt --verifier runs/v-144/checkpoint.pt --corpus corpora/f-144 --updates 1000 --seed 144 --out runs/f-144
```

prepare逐题实际采样G，另混入显式标记的10种受控候选。两者来源分别保存，不把受控正确例称模型生成。精确内核只在离线教学标注中使用。

V输出`[verdict, errors]`。每项错误包含步骤位置、代码和原因；四类结论与内核约定对应。损失为0.3乘类别部分token均值加0.7乘错误部分token均值，某批次没有该组token时该项为0，不能除以零。

F的输入包括G候选与V实际生成的批评。即使批评不能解析也保留原始token，不补造理由。当前F学习整份REWRITE；教师目标是明确标记的离线参考证书，须由内核接收。`--accept minor_gaps`在指定缺结论对照中保留有限缺口，prepare和train须同时使用该设置。严格模式和缺口对照分开。局部PATCH另有单字段操作与适配模型，兄弟摘要和在线调用见ONLINE.md；不能把REWRITE训练本身等同局部修补。

## 5. 奖励全相同，不能假称更新了模型

```bash
python -B neural/train.py --data data-v2 --stage G-RL --source runs/g-144/checkpoint.pt --updates 1000 --max-attempts 10000 --global-batch 16 --sample-tokens 512 --seed 144 --out runs/rl-144
```

每题采4份实际输出，用离线精确内核给0或1奖励；同题组必须完整。总体标准差小于0.02则过滤。其余用组内中心化优势，分母加1e-6；新旧token概率比裁剪到[0.8,1.2]后停梯度，乘优势和当前token对数概率，以全局保留输出token数归一化。本实现每次rollout只更新一次，旧策略恰好是更新前策略，未实现重复复用同批rollout的多epoch训练。

实际短诊断只有一题四输出，每份上限8token，奖励全部0，因此0次参数更新，并记录attempt_budget_exhausted。这证明跳过分支被执行，不证明RL改善了模型。另有明确标记为人工数值输入的梯度检查，覆盖裁剪和停梯度公式；它不是模型训练奖励。

## 6. 保存哪些状态才可以接着跑

检查点保存模型、Adam状态、学习率进度、GradScaler、每rank的Python/Torch/CUDA随机状态、尝试数、实际更新数和完整轨迹；绑定代码、原始数据、监督语料、分词器、依赖检查点及运行版本。新文件先写临时名再改名，另存文件与payload校验值，拒绝覆盖已有输出。

G的连续3更新与1+2恢复已核对：权重、优化器、RNG、轨迹和整个检查点payload一致。14种损坏情形被拒绝，校验失败前不改变模型。这里只验证单进程CPU精确恢复；跨设备迁移要另行核实数值和离散状态，不自动放宽版本条件。

## 7. CPU到多GPU的完整运行路径

CPU沿用Python3.13.7、numpy2.3.5和torch2.9.1+cpu；安装清单在本目录。单GPU需对应CUDA构建与驱动，训练命令加`--device cuda --precision bf16`；不支持bf16时可明确选fp16，GradScaler跳过的步数不会计入实际更新。

```bash
torchrun --standalone --nproc_per_node=2 neural/train.py --data data-v2 --stage G --updates 2000 --global-batch 16 --seed 144 --device cuda --precision bf16 --distributed ddp --out runs/g-144-ddp2
```

4/8卡分别改进程数和输出目录；全局batch16对应每rank8/4/2个窗口。监督阶段使用DDP并按实际全局目标token分母修正梯度平均。G-RL按完整题组分片，使用显式梯度SUM，因为局部目标已除全局token数；该路径要求fp32，不能冒充同一DDP包装路径。两者都保存所有rank的RNG。

仅参数、梯度和Adam两状态的fp32估算为16×279168=4466688字节，另需激活、注意力、词表输出、优化临时量、数据和检查点副本。这个数不是测量峰值。训练日志仅在实际CUDA运行时填峰值显存；本批没有GPU或真实多进程运行，采用不等长分片的代数梯度检查。完整计划按seed144/145/146分别运行，CPU到8GPU费用均不预设。

## 8. 六个自查问题

<details><summary>模型输出不能解析，能否丢掉再填入参考答案？</summary>
不能。原始token和解析错误必须留下，参考教师只出现在标明离线监督的位置。
</details>

<details><summary>680511个目标token都参与检查，是否表示模型看见了全部长证明？</summary>
不是。目标覆盖与条件上下文是两件事；当前窗口仍只有256位置，较早条件会离开上下文。
</details>

<details><summary>F的教师证书通过内核，是否说明F已经会修补？</summary>
不是。它说明监督目标通过；模型实际生成的修补要另行保存和检查。
</details>

<details><summary>四份奖励全为0，训练程序正常退出能记一次更新吗？</summary>
不能。没有可用组内差异时跳过，attempt和optimizer_updates分别记录。
</details>

<details><summary>两个rank的token数量不同，分别取均值再平均行吗？</summary>
通常不等价。须先汇总有效token分母，监督DDP还要抵消默认梯度平均的world_size因子。
</details>

<details><summary>三步恢复相同，是否足以宣称完成整项实验？</summary>
不能。在线神经搜索另有有限范围检查；正式页面和整书验收仍需继续，也不能从三步恢复推断GPU恢复或模型解题能力。
</details>
