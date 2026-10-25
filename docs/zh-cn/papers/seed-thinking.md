---
{
  "id": "paper-seed-thinking",
  "title": "Seed1.5-Thinking带读：把奖励、优势和采样成本逐项对上",
  "description": "逐项解释验证器难例、长序列GAE、非对称裁剪、token分母和带版本生成，核清报告的适用范围。",
  "kind": "paper",
  "part": "Seed与推理训练",
  "order": 170,
  "sourceChecked": "2026-10-26",
  "originalTitle": "Seed1.5-Thinking: Advancing Superb Reasoning Models with Reinforcement Learning",
  "originalUrl": "https://arxiv.org/abs/2504.13914v3",
  "prerequisites": [
    {
      "id": "model-seed-thinking",
      "title": "Seed1.5-Thinking模型专题",
      "link": "/zh-cn/models/seed-thinking"
    }
  ],
  "related": [
    "model-seed-thinking",
    "lab-warehouse-route",
    "course-baselines-values-advantages",
    "course-controlling-policy-changes",
    "course-small-reward-training",
    "course-rl-resource-costs",
    "course-mixture-of-experts"
  ],
  "sources": [
    {
      "title": "Seed1.5-Thinking technical report",
      "url": "https://arxiv.org/abs/2504.13914v3",
      "version": "固定v3；主模型、150B消融、评测口径分开"
    },
    {
      "title": "Seed-Thinking-v1.5官方仓库",
      "url": "https://github.com/ByteDance-Seed/Seed-Thinking-v1.5/tree/7faa16ca6a169b8a1e221e7fb5b0f5e1705415f0",
      "version": "固定提交；旧命名与报告版本映射"
    },
    {
      "title": "VAPO",
      "url": "https://arxiv.org/abs/2504.05118v3",
      "version": "固定v3；价值预训练、解耦GAE、长度参数与消融边界"
    },
    {
      "title": "DAPO官方项目",
      "url": "https://github.com/BytedTsinghua-SIA/DAPO/tree/33fe3176f0bb212588e84fc8ccf50dd554975144",
      "version": "固定项目与既有NeurIPS2025论文/历史verl采用记录"
    }
  ]
}
---

# Seed1.5-Thinking带读：把奖励、优势和采样成本逐项对上

## 1. 先看是谁在给训练方向

假设模型写出正确的分数约分，批改器却只接受小数；另一份回答把题目条件改掉，批改器反而只看到熟悉的答案就给满分。继续优化这个分数，可能让模型更擅长迎合批改器，而不是更会解题。

[Seed1.5-Thinking v3报告](https://arxiv.org/abs/2504.13914v3)把这件事放在训练链路中考察。阅读顺序可以是：先看第2–3节数据和奖励，再看第4节怎样形成更新，最后看第5–6节系统和评价。论文结构与公开仓库内容不是同一个开放范围；仓库介绍和PDF不能证明已经公开完整训练代码或权重。

## 2. 易题、难题与错误参考要分别处理

对每道题生成若干回答，若最差的那次仍正确，可以把它标作当前模型过易的题。这里的worst-of-N是筛选信号，报告没有给全所有N和阈值，不能补成一份确定的数据清洗配方。多次输出彼此一致但与参考不一致，也只应触发人工复核。

动态采样还会跳过组内全对或全错的提示，留下奖励有差异的组。若三组奖励分别是`[0,0,0,0]`、`[1,1,1,1]`、`[0,0,1,1]`，只保留最后一组，仍实际采样了12份回答，而不是4份。全错组被丢弃还可能让某类困难题得不到更新，不能把筛选率高当作训练必然有效。

报告的约10万STEM题、约1万逻辑题与40万SFT实例分属不同统计口径。BeyondAIME是另建的100题评测集，难度至少接近较难AIME题，答案为整数；不能把训练题数量与它相加，或把“改造现有竞赛结构、没有直接重复”的说明当作完备的数据污染证明。

## 3. 验证器的高分为何需要看样本来源

第3节区分数学意义核验和偏好比较。验证器输入题目、参考、模型答案；非唯一答案任务用成对生成式奖励模型。偏好概率不是定理证明，更长的核验文字也不是自动正确。

表1的456条人工样本来自原验证器不稳定处理的情况。82.7%与99.3%应连同这个选择条件一起引用；训练统计中的“超过98%/99%”也不能当成未见测试集成绩。

附录的一个数学案例可独立核验。其递推为$f(1)=3$、$f(2)=9$、$f(n)=2f(n-1)+f(n-2)$，给出的闭式是：

$$
f(n)=\frac32\left[(1+\sqrt2)^n+(1-\sqrt2)^n\right],\qquad n\ge1.
$$

两个底数都满足$r^2=2r+1$，因此闭式满足同一递推；再核前两项，就可证明相同范围内一致。把$(1+\sqrt2)^n$写成整数对$a_n+b_n\sqrt2$，下一步为$(a_n+2b_n,a_n+b_n)$，可以避免浮点抵消。我们还枚举长度1–10的原有限序列做交叉检查，结果一致；这验证了这个例子，不证明验证器对任意公式都可靠。定义从$n\ge1$开始，不能擅自用闭式给空序列计数。

## 4. 终点的奖励怎样传到开头

广义优势估计（GAE）把未来的时序差分误差加权相加：

$$
A_t=\sum_{k=0}^{T-t-1}(\gamma\lambda)^k\delta_{t+k}.
$$

$\delta$是一步回报加下一状态价值、再减当前价值；$\gamma$为折扣，$\lambda$调节传播距离。报告把价值更新与策略更新的参数分开，并列出按长度设置$\lambda_{policy}=1-1/(\alpha l)$的办法。这里的$\alpha$是长度超参数，与后面SRS的同名完成比例不是同一个量。

构造一个只在最后得到1分、价值基线全零、$\gamma=1$的例子。长为64时，固定$\lambda=0.95$给首token的系数约0.0395；取$\alpha=1$的长度公式则约0.3708。它说明终点信号可以衰减得不同，并不说明真实模型的优势就是这个数。若$\alpha l<1$会得到负的$\lambda$，教学实现必须拒绝或明确约束，而不能假称论文给了未披露的边界处理。

价值预训练先固定策略，用其采样回报训练critic。解耦GAE把critic和policy的系数分开：在有限、已终止的回合中，critic取λ＝1、γ＝1，回报目标不再随长度指数衰减；策略可用另一个λ控制估计。换成任意价值预测器，并不能保证它估计的是当前策略的未来回报。

[VAPO v3](https://arxiv.org/abs/2504.05118v3)给出50步value warmup、长度α＝0.05、裁剪low＝0.2/high＝0.28、正例NLL权重0.1，以及512题各16次采样。它们来自VAPO实验，不自动构成Seed主模型的完整配置。α＝0.05在长度10时会给λ＝−1；原采用段未解释这个短序列边界，本书用α＝1做独立教学消融。

<SeedAdvantageLab />

## 5. 上界放宽后，哪些地方还会截断

报告式1使用概率比$r_t=\pi_\theta/\pi_{old}$与优势$A_t$：

$$
J_t=\min\left(r_t A_t,\ \operatorname{clip}(r_t,1-\epsilon_{low},1+\epsilon_{high})A_t\right).
$$

这里按最大化目标$J$解释；若程序最小化loss，应使用负号，不能把两种记法混着相加。正例语言模型损失也要放在同一最小化约定下讨论。

在$r=1.4,A=2$时，上界1.2让目标封顶2.4；放到1.5后目标为2.8，局部斜率从0变为2。若$A=-2$，两种上界下目标都是−2.8；若$r=0.5,A=-2$、下界0.8，则贡献封在−1.6。只画正优势曲线会漏掉一半机制。

按token归约也有明确含义：一份2-token回答每项loss为1，另一份8-token回答每项为3，按句平均是2，按全体token平均是2.6。后者让每个有效token同权，但不等于每个提示同权；问题分布、长度分布和采样筛选都要同时记录。

## 6. 半段回答来自旧版本时要记什么

SRS把尚未结束的部分交由带版本的模型快照继续，调节当前策略与旧策略的生成比例。论文还讨论FP8 rollout、TP/EP/SP，以及训练侧TP/EP/CP/FSDP、长度平衡、重计算、卸载和检查点。

这些组件各解决不同瓶颈。减少等待不等于减少所有计算，改变生成精度也可能改变策略分布。若想实现一个缩小实验，至少要保存每段的策略版本、行为概率、已生成前缀、完成标记与预算；当前报告没有给出足以让读者逐行重建全部异步校正的源码，不能自行补一套后称复现。

完整调度对照应在同一组注册提示上统计已完成、迟到和丢弃数量，既报墙钟时间，也报全部生成token及独立正确率。CPU事件模拟只能给虚拟事件时间；单/多GPU扩展再测真实资源。

<SeedQueueLab />

原创队列用真实PPO版本0/2/4顺序回放，56个token里48个留下、8个旧前缀重采，严格成功0/8；实际工作进程终止后恢复与连续运行相等。这是状态和成本证据，不是SRS全系统复现或推理能力收益。

## 7. 表格读法和附录的边界

Codeforces的avg@8与pass@8必须分开。若四道题各做8次，成功次数为1、8、0、1，则avg@8为10/32，pass@8为3/4。论文55.0%属于后者。数学平均32响应、GPQA平均8响应、其余多数单响应也不能混为同一生成预算。

表4的150B-MoE仅做有限步消融，不是主模型200B的参数更正；两模型上的算法次序一致，不证明跨所有模型都可排序。表3的58%/54%不支持“RFT普遍损害探索”的因果外推，完整训练控制和重复方差仍不足。

图2的人评整数标签两组各合计97%，且整体8%胜率的文字定义有歧义。缺原始人数、会话胜负定义和取整规则时，不归一化这些标签、不重算一个貌似精确的总成绩。附录三个创作案例是精选文本；其中虚构对话和拟造古物叙述不能作为其他公司的内部方法、真实文物或史料证据。

## 8. 阅读检查

<details class="check-question"><summary>1. 动态采样最后保留4份，为什么还要记12份成本？</summary>前两组也实际生成过。丢弃只改变进入更新的样本，不会退回生成计算，也可能改变任务分布。</details>

<details class="check-question"><summary>2. 附录闭式与递推怎样避免浮点误差验证？</summary>用整数对表示a+b√2，递推乘法，再核初值与特征方程；有限枚举是交叉检查，不能替代无限范围证明。</details>

<details class="check-question"><summary>3. 长度公式里的α与SRS的α有什么关系？</summary>它们属于不同小节，前者是长度超参数，后者是最新策略完成比例。符号相同不代表同一个配置。</details>

<details class="check-question"><summary>4. 正优势时放宽上界的图，能说明负优势行为吗？</summary>不能。目标包含最小值与优势符号，负优势会选择不同分支，必须单独手算和检查。</details>

<details class="check-question"><summary>5. 30道题各采32次，是否有960个独立题目？</summary>没有。重复响应能观察采样随机性，但不扩大题目覆盖；统计不确定性还须保留同题分组。</details>

<details class="check-question"><summary>6. 作者展示的创作案例能证明通用事实可靠性吗？</summary>不能。精选创作不是代表性事实测试，虚构设定尤其不能反用作现实依据。</details>

继续阅读：[早期模型专题](/zh-cn/models/seed-thinking)、[原创实验](/zh-cn/labs/warehouse-route)、[优势估计主线](/zh-cn/course/11-reinforcement/baselines-values-advantages)。本文按固定v3保留实验分母、公开配置与未知项；相关系统名称不代表完整实现细节已经公开。
