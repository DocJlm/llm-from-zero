---
id: lab-glm45-reward-gradients
title: 奖励的平均是零，参数为什么还会动
description: 用CPU自动求导和网页解析式检查奖励中心化、长度归约与环境位置，再设计单卡至四卡的小模型训练。
kind: lab
part: 开放模型与研究实验
hardware: "CPU，自动求导与解析式；单卡至四卡为训练设计"
order: 143
prerequisites:
  - id: course-policy-gradients-from-expectations
    title: 分数怎样产生梯度：从两种选择到整段回答
    link: /zh-cn/course/11-reinforcement/policy-gradients-from-expectations
related:
  - model-glm45
  - paper-glm45
  - course-group-relative-policy-optimization
  - course-limited-tools
goals:
  - 区分一个目标的数值与导数
  - 比较按回答和按有效token归约的不同权重
  - 排除外部环境位置，保留可复查的错误对照
  - 设计有固定批次与全局分母的小模型研究
code: labs/129-glm45-reward-gradients/README.md
sources:
  - title: GLM-4.5报告v1
    url: https://arxiv.org/abs/2508.06471v1
    version: 第9—10页启发问题；本实验为原创标量构造，不是GLM训练复现
---

# 奖励的平均是零，参数为什么还会动

两份答案分别得到1分和0分。减去0.5的平均分后，它们变成+0.5和−0.5。把这两个数再平均，得到0。可是我们显然希望提高第一份答案的概率，降低第二份答案的概率。这里缺少的是什么？

缺少的是“分数怎样连到产生答案的概率”。本实验把模型压缩为一个可以手算的标量参数，用真实自动求导验证这一联系。样本、动作和奖励都是原创教学构造；程序不生成文本，也不训练GLM。

## 1 从一个旋钮开始

设可调参数为theta。每一步有一个已给定的特征f，动作只有0和1，动作1的概率为sigmoid(theta×f)。theta等于0时，两个动作各有一半概率。正特征越大，增大theta时动作1的概率上升得越快。

case-v1.json给出六种情况。主例的第一条轨迹有2步，每步动作1、特征2，奖励1；第二条有6步，每步动作1、特征1，奖励0。这些“步”只是二元决定，不能解释为实际汉字或分词结果。

在theta=0时，动作1的log概率对theta的导数是特征的一半。于是短轨迹每步的导数为1，长轨迹每步的导数为0.5。奖励中心化后分别是+0.5和−0.5。

如果先求每条轨迹内部的平均，再让两条轨迹各占一半，梯度为：

```text
(0.5 × 1 + (-0.5) × 0.5) / 2 = 0.125
```

如果让八个有效步各占八分之一，梯度为：

```text
(0.5 × 2 × 1 + (-0.5) × 6 × 0.5) / 8 = -0.0625
```

第二种平均把更多权重放在较长的负奖励轨迹上，足以改变更新方向。这里没有谁普遍更好：两者优化的加权目标不同。GLM-4.5报告的token级归约实验提示我们检查这个区别，但本例不补猜作者的完整GRPO实现。

## 2 运行和观察结果

下载[Lab129完整练习包](/labs/129-glm45-reward-gradients/glm45-reward-gradients-v1.zip)，解压并保留目录结构。包内包括源码、构造样本、原始CPU结果、三篇说明、后续设计及来源和许可记录。已有CPU版PyTorch的环境中，从解压后的包根目录运行：

```powershell
python -B -X utf8 labs/129-glm45-reward-gradients/run.py --out labs/runs/my-first-run
```

已有CPU结果来自Python3.13.7、PyTorch2.9.1+cpu；完整依赖并未打入ZIP，程序遇到缺少PyTorch会明确停止，不自动安装。

单独查看[程序文本](/labs/129-glm45-reward-gradients/run.py.txt)、[构造样本](/labs/129-glm45-reward-gradients/case-v1.json)、[原始CPU报告](/labs/129-glm45-reward-gradients/cpu-report-v1.json)、[完整训练设计](/labs/129-glm45-reward-gradients/research-design-v1.txt)与[下载校验值](/labs/129-glm45-reward-gradients/SHA256SUMS.txt)。

输出目录必须不存在。程序不安装依赖、不下载权重，使用float64和一个CPU线程。report.json保存输入与程序的SHA256、Python/PyTorch版本、每个目标的值和梯度；同时复制本次run.py及输入，避免以后修改代码却仍把旧结果当作新结果。

默认学习率是0.1，每个目标只做一次标量梯度上升。主例theta分别从0变成0.0125和−0.00625。这里写的是最大化目标，所以沿正梯度走；如果改成最小化loss，必须给整个目标加负号。

结果中的objective_before可以是0而autograd_gradient非零。按回答平均时，两条轨迹在theta=0处的平均log概率相同，正负项的值抵消；它们随theta变化的速度不同，导数不抵消。按token平均则因长度权重不同，目标值约为0.173287，并没有抵消成0。“这个点的值是0”与“整个函数恒为0”是两件事。

也可改变起点，观察概率已经不再各占一半时的梯度：

```powershell
python -B -X utf8 labs/129-glm45-reward-gradients/run.py --theta 0.4 --step 0.1 --out labs/runs/shifted-start
```

theta限制在−8到8，step大于0且不超过0.25。超范围、非有限数、已有输出目录以及不合法的样本会被拒绝。结果目录不是训练日志的替代品：这里只记录确定性标量运算。

## 3 六种情况各自排除什么误解

<Glm45RewardLab mode="reduction" />

| 输入情况 | 应观察到什么 | 它检验什么 |
| --- | --- | --- |
| length_conflict | 两种平均的梯度一正一负 | 长短轨迹的相对权重会变 |
| equal_length | 两种平均都是+0.125 | 长度相等时，两种写法一致 |
| all_zero | 两种梯度都是0 | 全错组中心化后没有相对学习信号 |
| all_one | 两种梯度都是0 | 全对组也没有组内相对信号 |
| rewards_swapped | 相应梯度反号 | 更新方向跟奖励相对关系相连 |
| environment_padding | 正确掩码结果与主例完全相同 | 外部返回的文字不应被算成策略主动生成的动作 |

最后一例额外插入三个“环境占位步”。正确计算会把它们排除在求和与分母之外。程序还故意把它们纳入一次负对照：回答平均的梯度变为−31/56，token平均变为−0.5。这些数只说明错误归因会改变目标，不说明某个真实工具返回会产生同样幅度的影响。

环境文字仍可能作为后续模型预测的上下文。排除它的loss，并不意味着删掉它，或者禁止后续动作的梯度经过对上下文的表示计算。这个标量实验没有注意力网络，只演示哪些位置计入目标。

## 4 为什么不能直接照抄论文的那个平均式

GLM-4.5报告第10页展示的式子，把固定旧策略样本的奖励减去同组均值后再平均。对每一组，这个字面表达式恒为0；其中也没有显式连到待更新策略的概率、概率比或其他参数依赖。它不足以独立规定可训练目标。

程序把这个字面数值记录为literal_centered_reward_mean，并明确其没有theta依赖。我们没有假装对一个无依赖的常数调用backward得到了训练信号。

另外计算的是教学用log概率加权目标。它能展示梯度路径和归约的差别，但没有复现GRPO的完整实现：没有新旧概率比、裁剪、采样、标准差归一化、温度调度或语言模型。报告另述基于GRPO且不使用KL，不代表所有缺少的细节都可以任意补上。

回到主线，可先读[从期望分数推导策略梯度](/zh-cn/course/11-reinforcement/policy-gradients-from-expectations)，再读[组内相对目标](/zh-cn/course/11-reinforcement/group-relative-objectives)。模型结构与训练阶段见[模型专题](/zh-cn/models/glm45)，具体原文证据见[论文带读](/zh-cn/papers/glm45)。

## 5 已有检查如何复核

results/cpu-v1/report.json保存标准运行。research/check-glm45-gradients-v1.py使用独立的标准库解析式和中心有限差分核对自动求导，还把程序复制到仓库外的中文空格路径运行。

制作阶段保存了3次成功CLI运行：标准起点一次、仓库外相同起点一次、仓库外theta=0.4一次。每次14个目标、14次反向及14次标量更新，总共42次；语言模型更新与生成回答数都是0。12个非法输入/已有目录检查按预期退出，原结果没有被覆盖。

解析梯度误差阈值1e−12，有限差分阈值2e−9。阈值只适用于这个float64小实验，不是混合精度大模型训练的误差承诺。自动检查验证计算与文件身份，不能替代人对论文缺项的判断。

## 6 下一步怎样变成真实训练研究

先固定样本、旧策略概率与奖励，比较两个归约的梯度；再进行有采样的训练，观察答案正确率、长度、全零组比例和总token成本是否一起变化。只画奖励上升曲线会漏掉很多情况：回答可能变长，检查器可能被钻空子，或训练题重复率变高。

[完整后续设计](/labs/129-glm45-reward-gradients/research-design-v1.txt)给出了从CPU机制检查到单卡、至多四卡的步骤。执行器、模型训练和GPU测量均留作该设计的后续工作；默认只运行本页的小实验。

来源：[GLM-4.5报告v1，第10—13页](https://arxiv.org/pdf/2508.06471v1)。本实验代码和样本为本书原创，没有复制上游训练实现。


后续主方案先做3个SFT种子，再克隆为两种归约，共最多6次RL训练、240次RL更新。四类主采样合49152条；SFT期间验证、固定批次与分布外诊断另记。环境反馈保留作上下文、排除loss，所有assistant回合合计最多128个生成token。

扩到四张卡时，还要核全局分母：各卡先各算token均值再平均，在长度不等时不等于全局token平均。设计要求先核固定批次单卡/四卡梯度，再比较真实任务质量、长度、截断、总生成token和资源。以上次数和流程均是设计，不是已完成训练。
