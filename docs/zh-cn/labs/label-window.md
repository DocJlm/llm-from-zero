---
id: lab-label-window
title: 抽屉标签实验：答案离开窗口以后，还能找回来吗
description: 用2112个反事实世界检查窗口可达性、规则分母与Top2门权，再设计固定容量训练和CPU至多GPU对照。
kind: lab
part: Mistral与稀疏专家
order: 273
sourceChecked: 2026-10-27
code: labs/160-label-window
hardware: 标准库CPU数据与规则运行已检查；神经训练及单卡、多卡为完整设计
prerequisites:
  - id: model-mistral-early
    title: Mistral早期路线：少留一些便签，还是多备几组专家
    link: /zh-cn/models/mistral-early
related: [paper-mistral-7b, paper-mixtral, course-causal-attention, course-mixture-of-experts, course-inference-kv-cache]
sources:
  - title: Mistral 7B
    url: https://arxiv.org/abs/2310.06825v1
    version: v1；窗口与层间依赖作为原创实验机制依据
  - title: Mixtral of Experts
    url: https://arxiv.org/abs/2401.04088v1
    version: v1；输出门与参数/路由分母依据，不复制模型训练配方
---

# 抽屉标签实验：答案离开窗口以后，还能找回来吗

## 1. 先找最后一条记录

有八只抽屉A到H，颜色可以是红、橙、黄、绿、青、蓝、紫、灰。给A贴黄标签，之后又给A贴紫标签，问A现在是什么颜色，应答紫。给B换标签不会改变A。

这个任务没有加减法，也不需要猜世界知识。难点可以精确控制：最后一次更新离问题多远，序列有多长，模型能依赖哪些位置。因此它适合研究窗口，而不是靠自然语言题目的复杂性掩盖结构差异。

本实验已实现数据、独立解释器、规则检索和有限算术。下面先运行这些部分，再给出神经训练与多GPU的完整方案；尚未实现的训练入口不会出现在运行命令中。

## 2. 下载后只用Python标准库

下载[抽屉标签CPU包](/labs/label-window/label-window-v1.zip)，解压并在包目录打开终端：

```powershell
python -B verify_saved.py reference-run
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
python -B -m unittest -v test_contracts
```

第一条核对随包参考结果；第二条创建新结果；第三条重新解释问题并核对保存结果；第四条检查若干关键反例。`outputs/my-run`必须还不存在，重复运行时换一个目录名，避免覆盖旧证据。不要加`-O`。

不需要模型下载、网络服务或GPU。包内README解释文件，DESIGN.md保存完整训练与资源合同，SOURCES.md和LICENSE.md保留来源与许可。能运行的命令与后续设计要分开看。

## 3. 一条题目怎样变成token

词表共22个符号：PAD、BOS、EOS、SEP、ASK、ANS，加八个KEY和八个VAL。KEY0对应A，VAL0对应红，依次类推。输入格式为：

```text
BOS (KEY VAL SEP)* ASK KEY ANS
```

正式数据先给八只抽屉各设一次颜色，再继续更新。模型只需在末尾ANS之后预测一个VAL；其他输入位置不作为本任务的监督目标，答案后也不额外预测EOS。包内另有EOS预算小练习，它是生成接口检查，不改变这道题的目标。

`problems.jsonl`里的tokens才是模型输入。ID、split、stratum和variant用于追踪，不能拼进模型；`answers.jsonl`与`worlds.jsonl`属于真值和评价材料。

## 4. 每个世界都准备一个反事实

生成器选定查询抽屉及它最后更新的记录r。该记录之后禁止再次更新这个抽屉，保证“最后一次”确实在r。第二个版本只把r处颜色换成另一色，其他token保持不动。

答案由另一套顺序解释器从头执行更新得到，不直接使用生成器内部存下来的颜色。先按世界划分split，再展开两个版本，避免一个版本进训练、另一个进测试。

若总记录数为E、最后更新距末尾的记录间隔为a，则r=E−a。颜色token位置为3r+2，末尾ANS位置q=3E+3，所以两者距离为：

$$
q-(3r+2)=3a+1.
$$

| split | 世界数 / 样本数 | 三种输入长度 | 三种证据距离 |
| --- | ---: | --- | --- |
| 训练 | 1536 / 3072 | 28、52、100 | 7、25、49 |
| 验证 | 192 / 384 | 28、52、100 | 7、25、49 |
| 测试 | 192 / 384 | 28、52、100 | 7、25、49 |
| OOD | 192 / 384 | 148、148、196 | 7、25、97 |

每个split的三档等量。OOD前两档延长了序列但保持近、中距离，第三档同时延长距离；应按档报告，不能把一项“长文本分数”代替这几个问题。

## 5. 先看四个规则，不把查表叫训练

full从末尾向前查目标抽屉。另三个规则只搜索末尾`1+2(W−1)`个位置中的完整KEY/VAL/SEP记录，W为8、16、32。它们直接在允许区域查表，不是两层Transformer。

| 规则 | 正确 / 全部题 | 找不到 | 两个版本都正确 / 全部世界 |
| --- | ---: | ---: | ---: |
| full | 4224/4224 | 0 | 2112/2112 |
| window8 | 1408/4224 | 2816 | 704/2112 |
| window16 | 2816/4224 | 1408 | 1408/2112 |
| window32 | 4096/4224 | 128 | 2048/2112 |

这是随包实际规则运行的计数。找不到时记录null，仍留在准确率分母中。规则没有输出22类概率，因此不为它编造NLL。全体分数之外，scores.json还保存12个split/距离档各自的统计。

规则要求整条记录可见；神经网络的理论依赖边界针对每个token。二者在贴着边缘时可能不同，本数据的距离档避开了这个完整记录边界，不能把规则实现当作任意网络的精确行为。

## 6. 哪些失败可以在训练前证明

两层局部W16只能依赖最后31个输入位置。距离49或97处的颜色改变后，这31个位置完全不变。对确定性模型，它们会产生相同分布；用同一解码规则，两个不同正确答案至多命中一个。

这批无法区分的样本共 704 对，每对最多答对一题，两题全对的可能性为零。其余 $2112-704=1408$ 对，即使每对两题全对，整套题最多也只答对 $704+2\times1408=3520$ 题，约占 83.33%。

再看上一张表，window16 规则只答对了 2816 题。少掉的 704 题去哪了？在看不到那条更新的每一对里，查表规则交两次空答案，一分也没拿。上界则允许每对猜中一题。两种算法用的分母同为 4224。这个上界也没告诉我们，一个训练出来的模型能猜中多少。

到[窗口交互](/zh-cn/papers/mistral-7b#mistral-window)改变层数，或把某层改为全局注意力，就改变了这个前提。结构允许访问更远信息以后，能否学会仍需要实验。

## 7. B1训练：固定容量，改变连接范围

计划使用两层decoder，隐藏宽64，4个query头与1个KV头，单头16，SwiGLU宽128，22词表，输入输出embedding不共享，无bias/dropout。先比较两层全局、两层W8/W16/W32，以及一层W16接一层全局五种配置。它们的参数量相同，attention位置对数量不同。

每配置用seed17、29、43，各2000次更新。CPU设FP32、global batch16、micro batch4、累积4；AdamW学习率3e-4，前100步warmup，随后cosine到3e-5，weight decay0.1，梯度范数裁剪1。损失只统计每题ANS位置对正确VAL的全22词表NLL，按真实题数归一。

每100步验证，按验证NLL最低选检查点，同分取更早步。测试与OOD不参与选择。20步烟测只能检查数据到优化器的链条，不能代替完整三seed学习结果。

## 8. B2训练：把容量与活跃工作拆开

保持全局attention，比较dense128、dense256、dense1024与8×128选2的MoE。其总参数分别为72768、121920、416832、417856；MoE按共享部分全计的激活参数为122944。

dense256与MoE的活跃FFN矩阵工作相同；dense1024与MoE的专家驻留FFN参数相同。router和执行开销另算，因此不能称整模型算力或速度完全相等。用[输出门交互](/zh-cn/papers/mixtral#mistral-router)先确认归一和加权位置。

可选辅助项取alpha=0或0.01。对每层真实非PAD token，f是专家分配次数除以2T，p是完整八路softmax在token上的均值，辅助损失为8Σfᵢpᵢ，f停止梯度；均匀情况下为1。此处是原创设计，不是从HF系数字段推断原模型训练。

记录每层全token与ANS位置的负载、空专家数、最大/平均负载和路由重复，分别写分母。不要只挑表现最好的seed，或把颜色ID分工解释为真实模型的学科专长。

## 9. 单卡、多卡与恢复怎么对齐

单/多GPU方案固定global batch32、micro batch2；1/2/4/8进程分别累积16/8/4/2次。先用FP32对齐，BF16另设误差容限。

DDP会平均梯度，因此每rank的NLL和按`P×local_sum/G`缩放。非零辅助项需要先得到整个全局batch的路由计数f；设计采用无dropout的两遍前向，第一遍统计，第二遍用同一个全局f累积梯度。各microbatch各算一份辅助项再平均，一般不是同一个目标。

EP则把专家分到owner，token带着原位置和门权往返。复制部分梯度SUM，独有专家已经汇集其贡献，不再额外除P；它与DDP平均的归约合同不同。零token专家、变长消息、门权只乘一次及串行梯度逐参数对照，都在DESIGN.md中列明。

资源估算也保留边界：这套两层小模型在B4、H4、T256、FP32下，一份每层完整attention分数矩阵合计8MiB；每序列完整KV为64KiB，W16为4KiB。均不是进程峰值。检查点需保存模型、优化器、scheduler、RNG、样本顺序与cursor，并用连续训练和中断恢复的完整状态对照验证；尚无实测吞吐、GPU成本或恢复成绩。

## 10. 让错误结果真的无法过关

验证器不导入数据生成器、检索规则或机制计算模块。它重新解释4224条输入，核对16896条规则输出和全部统计，再检查固定机制答案及语料身份。25个错误对照已覆盖漏行、多行、错答案、错误分母、NaN、重复JSON键、bool冒充数字、重算hash后的篡改、已有目录与`-O`拒绝。

只改manifest里的SHA不能使错误答案变正确；把输入、答案、预测和分数一致改成另一套合法语料，也会被固定语料身份门拒绝。新协议应该建立新版本和新审查，而不是悄悄改写旧结果。

## 11. 跑完后应该能回答什么

<details class="check-question"><summary>1. 为什么先按世界分split，再展开两变体？</summary><p>避免同一世界的原版与只改一个颜色的版本分散到训练和测试中，造成配对泄漏。</p></details>
<details class="check-question"><summary>2. null为什么仍占准确率分母？</summary><p>它表示没有交出答案。删除这些题会把失败变成选择性报告，夸大整体表现。</p></details>
<details class="check-question"><summary>3. 两层W16能靠更多训练区分距离49处的两个颜色吗？</summary><p>在本设计的局部因果连接与输入下不能，末31个可依赖token完全相同。必须改变输入或连接范围才可能突破这个界。</p></details>
<details class="check-question"><summary>4. full的100%能否写成模型检索能力？</summary><p>不能。它是确定性的最后更新查表规则，作用是提供可解释参照与评价真值。</p></details>
<details class="check-question"><summary>5. dense256与Top2 MoE在哪个意义上作对照？</summary><p>活跃FFN主矩阵工作相同。router、共享模块与实际执行开销并未因此完全相等。</p></details>
<details class="check-question"><summary>6. 保存输出的哈希为什么还不够？</summary><p>错误内容也能计算合法哈希。还要独立解释输入、核对答案和分母；固定语料身份用于确认仍是声明的那套题。</p></details>
