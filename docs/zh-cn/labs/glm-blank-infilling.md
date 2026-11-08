---
id: lab-glm-blank-infilling
title: 用CPU检查GLM的补空位置与间接偷看
description: 从六个教学符号构造输入、标签和两维位置，用两层均值反例检查信息路径，再写出单卡与四卡研究协议。
kind: lab
part: 开放模型与研究实验
hardware: "CPU，补空位置和信息路径检查；单卡、四卡为扩展设计"
order: 140
prerequisites:
  - id: course-causal-attention
    title: 亲手算一次因果 Attention：Q、K、V 与不能偷看的位置
    link: /zh-cn/course/06-transformer/causal-attention
related:
  - paper-glm
  - course-interpreting-perplexity
  - course-small-language-model-project
  - lab-small-language-model-project
goals:
  - 对齐片段生成顺序、输入标签与两维位置
  - 用多层信息路径解释为何A不能读取B
  - 区分注意力可见关系、损失mask与真实模型行为
  - 按共同材料和目标分母设计单卡与四卡补空比较
code: labs/126-glm-blank-infilling/README.md
sources:
  - title: 原始GLM论文
    url: https://arxiv.org/abs/2103.10360v2
    version: v2，2022-03-17；输入、位置与可见规则依据，不复现原分数
  - title: 固定原仓库补空构造
    url: https://github.com/THUDM/GLM/blob/4f61ed7237a3b0187f4d62062429348276a78c84/blocklm_utils.py
    version: 指定选读1–75、172–281行；未执行上游程序
---

# 用CPU检查GLM的补空位置与间接偷看

把“红球”和“箱子里”从一句话里挖走，模型该先补哪个？“当前位置不能看未来”听起来够严格，但如果上下文先读了答案、下一层再把它传过来呢？本实验把这些规则变成可以逐项查看的数组和数值。

默认只有Python标准库运算。六个词块是原创符号，均值传播是原创反例；它们用于检查结构，不是分词结果、训练日志或模型成绩。

## 1 下载并留下第一次计算

下载[Lab126完整练习包](/labs/126-glm-blank-infilling/glm-blank-infilling-v2.zip)，解压后保留目录，先读`START.txt`。也可单独查看[教学输入](/labs/126-glm-blank-infilling/case-v1.json)、[当前CPU结果](/labs/126-glm-blank-infilling/cpu-report-v2.json)、[Python程序文本](/labs/126-glm-blank-infilling/inspect_layout.py.txt)、[完整研究协议](/labs/126-glm-blank-infilling/research-design-v1.txt)和[下载校验值](/labs/126-glm-blank-infilling/SHA256SUMS.txt)。单独下载的程序文本以`.txt`提供；要运行时，保存为`inspect_layout.py`，并将`case-v1.json`放在同一目录。

已有Python 3.10或更新版本即可。从解压根目录执行：

```sh
python -B -X utf8 labs/126-glm-blank-infilling/inspect_layout.py --out labs/runs/my-glm-layout
```

输出目录必须尚不存在。程序保存本次输入、程序副本与`report.json`，记录各自SHA-256；重复使用同一输出目录会拒绝覆盖。结果中的哈希帮助你确认字节身份，不证明论文的训练执行过程。

包内保留v1与v2两次CPU记录：v2补强数组输入检查，规范示例的数值不变。包还含两篇配套Markdown、来源和实际阅读记录、根许可；不含论文PDF、上游源码、语料、分词器、模型权重或依赖。网站路径和Vue交互需要完整网站，本包不是离线整站。

## 2 把六个词块展开成十个输入

输入`tokens`是“小雨 / 把 / 红球 / 放进 / 箱子 / 里”，`spans`为`[[2,3],[4,6]]`：零起算、包含起点、不包含终点。`generation_order`默认`[1,0]`，表示先补第二空，再补第一空。

A部分是“小雨 / 把 / 空 / 放进 / 空”，长5。B部分的输入是“开始 / 箱子 / 里 / 开始 / 红球”，对应目标是“箱子 / 里 / 结束 / 红球 / 结束”。所以输入总长10，计入损失的目标有5个。结束符出现在标签里；不能因为它没有作为这里的输入列出，就少算一次预测。

查看`layout.inputs`、`targets`和`loss_mask`。A位置的目标字段虽保留了对应符号，损失mask却为0，它们没有参与本例的补空监督。注意力mask决定能读谁，损失mask决定哪几处参与目标；两者解决不同问题。

## 3 改顺序，保留空的位置

把`labs/126-glm-blank-infilling/case-v1.json`复制到解压根目录，命名为`case-forward.json`。仅将`generation_order`改成`[0,1]`，再从解压根目录运行：

```sh
python -B -X utf8 labs/126-glm-blank-infilling/inspect_layout.py --case case-forward.json --out labs/runs/my-glm-forward
```

现在B输入变成“开始 / 红球 / 开始 / 箱子 / 里”。A没有变化；P1按当前片段指回A中的空，P2在每个开始符处回到1。随机的是片段间顺序，片段内“箱子 / 里”没有被打乱。

到[带读页的输入与位置练习](/zh-cn/papers/glm)切换顺序，再逐个选择位置。先预测哪些行会变，随后对照Python报告中的`all_orders`。不能把物理拼接下标、空在A中的位置和片段内位置混成同一个数。

## 4 当前行没读答案，为什么仍可能泄漏

默认5个A位置都只能读5个A位置，有25条边。第一个B位置能读6处，后面的依次7、8、9、10处，一共65条允许读取的边。B输入已与目标错开，所以当前输入位置允许读自己。

错误对照把A行改成能读全部10个位置，B行保持不变。将输入位置6设为1、其余设为0，第一层每个A得到1/10，当前B位置5仍为0。第二层位置5读到5个已含答案信号的A和自己，均值成为`(5×1/10+0)/6=1/12`。

正确规则下，A读不到未来信号，两层之后位置5仍为0。带读页的第二个交互可以切换正确/错误mask与层数，直接查看矩阵和路径`6→0→5`。这个反例证明错误结构允许信号传过来；没有测量真实模型的注意力权重，更没有声称任何真实权重一定利用该路径。

## 5 用两项概率检查困惑度公式

原创目标概率为0.5、0.25。先分别取自然对数、平均、取负，再取指数，困惑度为根号8，约2.8284。若漏掉log而直接对概率求负平均后取指数，会得到`exp(-0.375)`，约0.6873；它不是这里定义的困惑度。

[原文带读](/zh-cn/papers/glm)说明了原论文式4与其前面的交叉熵定义不一致之处。本实验按定义复算，不据排版式的缺项认定作者实际模型曲线错误。若目标概率为0，程序按明确的输入合同拒绝，而不是悄悄截成一个很小的正数。

## 6 把片段顺序变成可比较的研究

完整协议比较随机片段顺序与从左到右顺序，各三个初始化种子；模型、数据、损坏样本和有效目标预算保持共同约束。材料沿用[Lab121](/zh-cn/labs/small-lm-project)的固定划分，再按字节构造短段与补空位置。词表262，4层、宽度128、4头，唯一参数867840；这些是本书设计，不是原GLM结构和原分数复现。

每次更新64段，共2000次更新。单卡每微批2段、累积32次；四卡每rank每微批2段、累积8次。不同补空样本的监督数并不固定为256，必须汇总全球有效目标分母。普通DDP取梯度平均时，协议规定各rank的局部损失如何按共同分母缩放；不能只凑齐相同段数就宣布损失等价。

协议还固定了数据修订、损坏规则、位置容量、初始化、优化器、学习率、选择检查点、恢复和失败记录，以及CPU短验、单卡预检、Linux/CUDA/NCCL四卡条件。六次训练和3072条生成都是未来计划数。当前程序只实现结构与算术检查，训练执行器和模型结果仍待后续制作。

完成本实验后，保留两份输入、各自的数组和mask、一个间接路径反例，以及你对目标分母的解释。再回到[原始GLM带读](/zh-cn/papers/glm)，区分“结构上可以做什么”“作者测到了什么”和“自己的实验已经验证了什么”。
