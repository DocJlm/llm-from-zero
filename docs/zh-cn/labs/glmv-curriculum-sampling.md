---
id: lab-glmv-curriculum-sampling
title: 多采一些答案，就能凑齐训练组吗
description: 用精确分数穷举检查组内差异、二项概率、EMA顺序与领域覆盖，再设计单卡至多卡的视觉RL实验。
kind: lab
part: 开放模型与研究实验
hardware: "CPU，采样分布与配额核查"
order: 144
code: labs/130-glmv-curriculum-sampling/README.md
goals:
  - 区分平均保留数和凑齐目标的概率
  - 检查倍率EMA与有效率EMA的区别
  - 保留领域、评测与分布式更新的正确分母
  - 设计有预算上限与可恢复状态的视觉训练实验
prerequisites:
  - id: course-group-relative-policy-optimization
    title: 同一道题多答几次：组内相对奖励
    link: /zh-cn/course/11-reinforcement/group-relative-objectives
related:
  - model-glmv
  - paper-glmv
  - model-glm45
  - course-visual-evidence-evaluation
sources:
  - title: GLM-V报告v6
    url: https://arxiv.org/abs/2507.01006v6
    version: 42页全文、20图3表；2026-01-01
  - title: 固定GLM-V代码仓库
    url: https://github.com/zai-org/GLM-V/tree/933a49c79979de86cb09bf558d9beb1f10e35b76
    version: README等九文件实际阅读；非全仓
---

# 多采一些答案，就能凑齐训练组吗

一道题生成四份答案。奖励为 `[1,1,1,1]` 时，每份奖励减去组内平均值都为零；`[0,0,0,0]` 也一样。`[1,0,0,0]` 才能告诉这个相对目标，哪份答案值得提高概率。这里的“有用”只指**组内奖励有差异**，不保证答案正确、梯度质量高或长期学习有效。

本实验把 GLM-V 报告的动态扩采样拆成概率、调度和分母三个问题。程序仅使用 Python 标准库与精确分数，不加载语言模型，不执行上游代码，不联网。它是原创教学算术，不是 GLM-V 训练复现。

## 1. 从四枚硬币开始

假设每份答案独立以概率 `p` 得到二元奖励1，同一道题采 `K` 份。全对的概率为 `p**K`，全错为 `(1-p)**K`。因此有差异的概率为：

```text
q = 1 - p**K - (1-p)**K
```

`p=1/2,K=4` 时，`q=7/8`；`p=1/10,K=4` 时，`q=1719/5000=0.3438`。真实模型的采样相关性、连续奖励、裁判错误和难度漂移都可能使这个模型不适用。K=1 的组一定没有组内差异。一个永远判错的验证器也会制造 q=0，不能据此认定题目太难。

有对有错和正好平分还差一步。四份里一对三错的组会被本实验计入有效组。原报告在候选充足时还会优先挑选对错数量接近的组。下面程序计算到“有多少组可以挑”为止，不能用它读出会优先选中哪些题。

## 2. 运行并找到输出

需要 Python 3.10 或更新版本；无需安装依赖。下载[Lab130 第三版练习包](/labs/130-glmv-curriculum-sampling/glmv-curriculum-sampling-v3.zip)，解压并保留目录结构。在解压后的包根目录执行：

```powershell
python -B -X utf8 labs/130-glmv-curriculum-sampling/run.py --out labs/runs/my-run.json
```

也可单独查看[第二版程序文本](/labs/130-glmv-curriculum-sampling/run-v2.py.txt)、[构造输入](/labs/130-glmv-curriculum-sampling/case-v1.json)、[原始CPU结果](/labs/130-glmv-curriculum-sampling/cpu-reference-v1.json)与[下载校验值](/labs/130-glmv-curriculum-sampling/SHA256SUMS.txt)。

第三版更正了讲义引用，补入[两张题单的对照](/zh-cn/papers/glmv#two-pools)，沿用[第二版练习包](/labs/130-glmv-curriculum-sampling/glmv-curriculum-sampling-v2.zip)的程序、输入与结果。两版都要给每次运行起一个新的输出文件名。程序会拒绝覆盖已有文件，也会拒绝超过 1 或小于 0 的有效比例。如果使用 `-O`、`-OO` 或通过环境变量关闭了断言，程序会在计算前停止。旧的[第一版存档](/labs/130-glmv-curriculum-sampling/glmv-curriculum-sampling-v1.zip)仅供核对历史，会覆盖同名输出，且关闭断言后仍可能写出结果。

`case-v1.json` 给出五个 p、四个 K，以及明确标为教学选择的 EMA 参数。`run.py` 会逐一枚举每组二元结果，核对解析概率、概率总和与零均值优势；另外核对二项分布、最小预算和领域比例。`results/reference-v1.json` 是本书实际 CPU 运行产生的参考值，不是模型日志。可将自己的 JSON 与它逐字段比较。

20 个组合共枚举 **1390 个二元结果**。这里没有随机采样，更没有1390次模型调用。程序不记录时间曲线或硬件性能。

## 3. 平均够用和高概率够用

希望保留8个组，若每组独立以 `q=7/8` 通过筛选，扩采样期望公式给出 `ceil(8/q)=10` 个尝试组。平均保留8.75组，但凑够8组的概率仅为 **0.8804978468**。把尝试数增加到11，概率为 **0.9610311864**，是这个例子中达到95%所需的最小整数。

这不是95%置信区间，而是给定 q 与独立假设后的事件概率。真实 q 未知且会漂移时，历史估计带来的误差还没有算进去。达到上限后不足8组，应明确跳过、用实际组数更新或延后；不能在日志里直接填目标批量。

### 按平均数安排八组的预算，为什么还会落空？ {#group-budget}

<details class="check-question"><summary>每组四个回答，十组里平均有 8.75 组有效，能保证至少八组吗？</summary>

不能。若每组各以 7/8 的概率有效，十组的期望是 10×7/8，但十次里仍可能有三次以上无效。把恰好有 8、9、10 组有效的三项概率加起来，得到约 88.05%。要达到 95%，可以试 11 组，概率约为 96.10%。记录里的 `oversampling` 同时给出期望和两次达标概率。

</details>

<details class="check-question"><summary>想少生成一些回答，应该只挑有效率更高的 K 吗？</summary>

先按一次有效组分摊花费。单次成功概率为 1/2 时，K＝4 的每个有效组平均需要 32/7 份回答，K＝8 需要 1024/127 份。后者更容易出现组内差异，也要为每组多出的四份回答付出计算。若每份回答长度不同，还要合计实际生成的 token。

</details>

<details class="check-question"><summary>把缺失的十份回答都判错，会改变哪一项？</summary>

已返回的 190 份中有 171 份正确，条件正确率仍是 90%。若把缺失也算作失败，全体 200 份的得分是 85.5%。若只知道它们没返回，真实答案尚未判定，把这十份都算对得到上界 90.5%。先写明任务把什么算作失败。

</details>

## 4. EMA 平滑的是哪个量？

报告说先用上一轮无效比例形成扩采样倍率，再对倍率作 EMA。设有效率 q、倍率 `r=1/q`，本书取新观测权重1/2：

```text
next_ratio = (old_ratio + 1/q_observed) / 2
next_attempts = ceil(target * next_ratio)
```

从旧倍率2开始，观察 q=1/4，下一倍率是3。若先平滑有效率，`(1/2+1/4)/2=3/8`，再取倒数则是8/3。**顺序不同，预算就不同。** 表中的 next 指下一轮预算，不利用尚未发生的下一轮观测。

论文没有公开 EMA 系数、初始化、上限和 q=0 的处理。本程序显式规定：原始倍率先限到8，q=0 时原始值记 null，并进入这个上限分支，再作平滑。这是本书的可运行边界策略，不能归给作者。限原始倍率与限最终 EMA 也不等价。

<GlmvCurriculumLab mode="curriculum" />

## 5. 保留组数之外，还有两种分母

四个领域尝试比例各25%，p分别为0、0.1、0.5、0.9，K=4。筛选后的期望组成变成约 **0%、22.00%、56.00%、22.00%**。中间难度领域占比超过一半，最难领域完全消失。提高有效率和保留领域覆盖是两项目标，可以给领域设最低尝试预算、安排人工检查或独立课程，但不能把固定配比和动态筛选说成天然兼容。

评测也要保留尝试分母。200次请求返回190份，其中171份正确，返回样本正确率90%，覆盖率95%。把未返回记错时总分85.5%；若其正确性未知，总体正确比例只能落在85.5%—90.5%。丢掉失败请求再比较90%，会遗漏模型间可靠性差别。

分布式更新的分母同样重要：两个rank分别有3个、1个有效样本，梯度和为3、−1。按样本合并为 `(3−1)/(3+1)=0.5`；先求各rank平均再等权平均是0。真实框架若自动平均rank梯度，必须相应补偿缩放，不能只把各rank loss除自己的样本数。

## 6. 下一步怎样做真正的视觉训练实验

[完整实验设计](/labs/130-glmv-curriculum-sampling/research-design-v1.txt)规定视觉数据、三个采样方案、固定尝试预算、评测与恢复状态。它目前是设计。CPU结果没有证明动态采样能提升 GLM-V，没有复现论文训练速度，也没有给出任何GPU实测费用。

先读[模型专题](/zh-cn/models/glmv)了解图像和工具消息，再读[论文带读](/zh-cn/papers/glmv)。已有[Lab129](/zh-cn/labs/glm45-reward-gradients)解释奖励如何产生梯度；本实验解释产生梯度之前，哪些组进入训练。

来源：[GLM-V 报告 v6，第 5.3 节及第 5.3.1 节](https://arxiv.org/pdf/2507.01006v6#page=12)。本实验代码、案例与说明为本书原创，按练习包内的 LICENSE.md；未复制模型权重、上游源码或论文图片。上游报告与仓库、模型卡分别保留各自许可记录，见[研究记录](/labs/130-glmv-curriculum-sampling/source-notes-v1.txt)。
