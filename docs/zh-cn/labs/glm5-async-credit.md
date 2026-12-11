---
id: lab-glm5-async-credit
title: 同样的权重数值，为什么会反向更新？
description: 用标量自动求导、解析式与有限差分比较五种目标，再检查token编号、轨迹版本和补组。
kind: lab
part: 开放模型与研究实验
hardware: "CPU，标量自动求导与有限差分；多 GPU 为异步训练设计"
order: 145
code: labs/131-glm5-async-credit/README.md
goals:
  - 区分目标的前向数值和梯度
  - 比较硬mask、PPO裁剪与CISPO权重截断
  - 保留token、采样概率、版本和有效分母
  - 设计CPU至多GPU的有界异步训练实验
prerequisites:
  - id: course-ppo-clipping
    title: PPO究竟截断了什么：旧回答、概率比与裁剪
    link: /zh-cn/course/11-reinforcement/ppo-clipping
related:
  - model-glm5
  - paper-glm5
  - model-glm45
  - course-agent-control-loop
sources:
  - title: GLM-5原报告v2
    url: https://arxiv.org/abs/2602.15763v2
    version: 2026-02-24，40页全文及13图13表
  - title: 固定GLM-5发布配置
    url: https://huggingface.co/zai-org/GLM-5/blob/c183ef8c61faee82855eca1ed9bb3a9a7ce3b0b2/config.json
    version: 配置与选定配套实际读取，未运行模型
  - title: 固定slime损失函数
    url: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/utils/ppo_utils.py
    version: 选定区段，十月代码不等于二月训练快照
---

# 同样的权重数值，为什么会反向更新？

本实验先用一个伯努利动作，把“权重参与求导”与“权重只作为固定系数”分开。CPU程序只操作标量，没有加载语言模型或产生文本轨迹。完整的小模型训练与异步系统实验在[后续设计](/labs/131-glm5-async-credit/training-design-v1.txt)中单独规定。

配套阅读：[GLM-5模型专题](/zh-cn/models/glm5)、[原文带读](/zh-cn/papers/glm5)、[PPO裁剪](/zh-cn/course/11-reinforcement/ppo-clipping)。

## 1. 先预测更新会朝哪个方向

某个动作的当前概率p=0.1，采样时概率q=0.1，优势A=+1。比值r=p/q=1。通常我们希望正优势使动作更可能出现，但目标函数必须表达这个意图。

比较两种写法：`sg(r) × A × log(p)`与`r × A × log(p)`。第一种把r作为当前点的固定权重；第二种也对r中的p求导。二者当前值都为log(0.1)，约−2.302585。

本程序**最大化目标**，对logit做一步上升。停止权重求导得到+0.9的梯度；直接按乘积求导得到约−1.172327。一步之后，一个提高p，另一个降低p。如果把目标改为需要最小化的loss，必须整体取负再用下降，不能只改文字。

## 2. 运行与文件

下载[Lab131 第二版练习包](/labs/131-glm5-async-credit/glm5-async-credit-v2.zip)，解压后保留目录结构。在已安装PyTorch的CPU环境中，从包根目录运行；程序不需要网络、模型文件或GPU：

```powershell
python -B -X utf8 labs/131-glm5-async-credit/run.py --out labs/runs/my-cpu-run
```

可单独查看[第二版程序文本](/labs/131-glm5-async-credit/run-v2.py.txt)、[CPU结果](/labs/131-glm5-async-credit/cpu-reference-v2.json)、[历史环境记录](/labs/131-glm5-async-credit/cpu-provenance-v2.json)、[来源与许可说明](/labs/131-glm5-async-credit/source-notes-v1.txt)和[下载校验值](/labs/131-glm5-async-credit/SHA256SUMS.txt)。

包内的参考结果和运行环境记录保留了当时的程序身份，第二版重算得到相同的结果文件。新环境记录里的程序摘要会改变。如果使用 `-O`、`-OO` 或通过环境变量关闭了断言，第二版会在计算前停止。旧的[第一版存档](/labs/131-glm5-async-credit/glm5-async-credit-v1.zip)仅供核对历史，关闭断言后仍可能写出结果。

输出目录必须不存在，避免覆盖旧证据。`--lr`默认0.01，允许范围`(0,0.1]`，NaN与无穷也会拒绝。

| 文件 | 内容 |
| --- | --- |
| `run.py` | 原创标量计算、解析核对、有限差分及轨迹元数据例子 |
| `cpu-run-v2/results.json` | 160行实算结果，反例和三个元数据检查 |
| `cpu-run-v2/provenance.json` | Python、PyTorch、设备、脚本与结果SHA |
| `training-design.md` | 数据、训练、评测、恢复、CPU至多GPU的完整后续设计 |

参考结果JSON的SHA为`98883f1bb898d686d24e2d49d555be5ea59bca9ae2ecc04f72eca6905c906092`。它是标量实验结果，不能当成模型训练曲线。

## 3. 五种目标怎样比较

固定区间`(0.8,1.28)`，这是本实验选择，不称为论文异步Agent的已知参数。

| 模式 | 操作 | 区间外是否一定无梯度 |
| --- | --- | --- |
| `ratio` | 最大化rA | 否 |
| `hard_detach` | 区间外置零，保留权重停止求导，再乘A log p | 是 |
| `hard_literal` | 区间外置零，但保留权重继续求导，再乘A log p | 是；区间内也可能方向异常 |
| `ppo` | rA与裁剪后rA取较小值 | 否，取决于优势符号和比值方向 |
| `cispo` | 把权重压到边界后停止求导，再乘A log p | 否，边界权重仍非零 |

程序枚举2个当前概率、8个比值、2个优势符号和5个模式，共160个点，每个点做一次反向与一次标量上升。旧概率由p/r构造，所有测试点都在合法的`(0,1)`内。

为了明确测试等号，程序采用参考点居中的比值`r0 × exp(logp−logp0)`；`logp0`是这次反向开始前固定的数值。参考点处比值精确为给定r0，避免`exp(log(r0))`舍入跨过边界。其导数仍是当前概率的导数，没有把整个r分离。

对非边界的120个点，解析、自动求导、有限差分一致。40个边界点核对自动求导与明确的分支规则，不把不可导位置的中心差分当标准答案。PPO边界使用本实现的PyTorch分支导数；硬mask的严格边界贡献为0。

停止求导目标的有限差分固定参考权重；若每次扰动都重新计算它，就测成了`hard_literal`。这是本实验需要你掌握的计算图区别。

## 4. 三个不需要模型的轨迹检查

**token对齐。** 自造词表中，`[a,b,!]`与`[ab,!]`显示同一段“ab!”，却有不同长度。采样的动作mask和旧log-probability对应原编号，不能靠重分词后的文字重新贴回去。例子不是GLM分词器测试，也没有验证真实模板。

**版本陈旧。** 一条轨迹的版本序列为`[5,7,9]`，当前10、阈值4。以最旧版本计算落后5次，应丢弃；只看最新版本会误保留。差距恰好4时按报告的`>τ`规则保留。

**补组。** 四条中三个有效奖励`[1,0,0]`，重复第一条得到`[1,0,0,1]`。独立样本仍为3，平均奖励从1/3到1/2。这里选择第一条只为演示权重变化，报告没有在该段规定具体重复策略；有效数恰好为半组则丢组。

<Glm5AsyncLab mode="trace" />

## 5. 观察哪些结果，才算回答了实验问题

先找结果中`p=0.1, ratio=1, advantage=1`的两条硬mask记录。核对前向值相等、梯度异号，以及上升后概率的方向。再看r=1.4、A=−1：硬mask为零，PPO仍有降低动作概率的信号，CISPO使用被压到1.28的固定系数。

把`--lr`改为0.001应改变一步后的概率，但不改变当前点的目标和梯度。这个程序不反复优化，所以不要把一次更新当收敛结论。反例也不证明GLM-5实际训练实现错误：报告公式有省略，当前公开框架又支持多条路径，历史配置未完全公开。

这次实算验证了160次标量求导和120个有限差分点，没有验证训练吞吐、长任务成功率、DSA选择、真实token采样或GPU显存。

### 同一个概率值，为什么两次更新走反了？ {#frozen-ratio}

<details class="check-question"><summary>比值等于 1，把它换成常数 1 会影响求导吗？</summary>

看这个 1 从哪里来。采样概率固定在 0.1，当前概率也恰好为 0.1。若比值不参与求导，梯度为 0.9。若跟着当前概率一起变，乘积法则多出 0.9×log(0.1)，合起来约为 −1.17233。两次都做上升，方向正好相反。

</details>

<details class="check-question"><summary>只看最后一次采样的版本，会留下哪一条旧动作？</summary>

版本依次是 5、7、9，正在更新的是 10，允许最多落后 4。只看最后一个就只差 1，会把版本 5 的动作也一起留下。它落后 5，超过上限。把最老版本改成 6，差值恰为 4，按本例严格大于才丢弃的规则可以留下。

</details>

<details class="check-question"><summary>三条回答补成四行，为什么平均奖励从三分之一变成一半？</summary>

原来的奖励分别为 1、0、0。又复制第一行，奖励总数从 1 变成 2，行数从 3 变成 4。独立回答仍有三条。若要保持三条回答等权，可给两个副本各半份权重，再按总权重 3 求平均。

</details>

## 6. 继续到小模型与多设备

先完成[训练设计](/labs/131-glm5-async-credit/training-design-v1.txt)中的原始状态变换数据、准确的token与概率记录，再比较同步和异步。不要直接租大集群来“复现744B”：用小模型先检查分布和数据流，才能判断后续设备实验测到的是算法、调度还是额外采样量。

原文与代码出处：[GLM-5 v2](https://arxiv.org/abs/2602.15763v2)、[固定slime目标函数](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/utils/ppo_utils.py)。本目录代码独立编写，没有复制或执行上游实现。
