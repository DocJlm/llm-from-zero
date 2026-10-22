---
{
  "id": "paper-sao",
  "title": "带读SAO：少等一组，怎样把学习信号接稳",
  "description": "区分单rollout与batch、行为概率与当前概率，沿动作链计算GAE并核对DIS和critic的边界。",
  "kind": "paper",
  "part": "训练过程与实验方法",
  "order": 139,
  "sourceChecked": "2026-10-23",
  "prerequisites": [
    {
      "id": "course-ppo-clipping",
      "title": "PPO究竟截断了什么",
      "link": "/zh-cn/course/11-reinforcement/ppo-clipping"
    }
  ],
  "related": [
    "model-glm53",
    "paper-mhc",
    "lab-index-pool",
    "lab-sao-credit",
    "lab-mhc-mixing"
  ],
  "sources": [
    {
      "title": "SAO原报告v1",
      "url": "https://arxiv.org/abs/2607.07508v1",
      "version": "14页全文和14页图像，CC BY 4.0"
    }
  ],
  "originalUrl": "https://arxiv.org/abs/2607.07508v1",
  "originalTitle": "Single-Rollout Asynchronous Optimization for Agentic Reinforcement Learning"
}
---

# 带读SAO：少等一组，怎样把学习信号接稳

原文：Zhenyu Hou、Yujiang Li、Jie Tang、Yuxiao Dong，[Single-Rollout Asynchronous Optimization for Agentic Reinforcement Learning，v1](https://arxiv.org/abs/2607.07508v1)，2026-07-08，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。下面是原创讲解与小例子，不是逐句翻译；论文实测与本项目计算分别标明。

## 1. 一个任务做完了，为什么还不能学？

四个人做同一道题，分别在1、2、3、8个时间单位交卷。若学习信号取决于这四个人的相对成绩，前三张卷子就得等第四张。期间模型可能已经从别的任务更新了，早交的卷子还在等，产生它们的策略则越来越旧。

SAO把每个任务的采样数设为1，用价值模型提供比较基准。单条完成后可以入队；它并没有要求每次梯度更新只用一条数据。论文的batch是128条：SAO可覆盖128个prompt，组大小8的GRPO则覆盖16个prompt。这既改变了等待，也改变了同一批中的任务覆盖，不能把收益全归到一个因素。

[Lab134](/zh-cn/labs/sao-credit)固定32个虚拟完成事件来隔离组等待，再让两种队列都按batch8组包。它展示的是等待机制，tick不是设备秒数。

## 2. 旧答案的概率要从哪里来？

一段长轨迹可能跨过多次采样模型更新。对其中每个动作，需要知道“当时那个策略，在当时那个上下文里，给实际动作多大概率”。只用最后一个模型重算整段，并不一定得到原来的行为概率。

原文直接使用采样阶段保存的logprob，当前模型再算相同动作和前缀的logprob：

$$
r_t=\exp(\log\pi_\theta(a_t\mid s_t)-\log\pi_{\mathrm{rollout}}(a_t\mid s_t)).
$$

这要求动作编号、上下文、采样分布和概率记录互相对应。工具返回的文字不是演员采样出来的动作，不能给它硬贴一份演员行为概率。温度或top-p改变了实际采样分布时，也要说明存的是哪一种概率。

这个逐token修正不能自动恢复所有旧状态访问分布。去掉等待、记准概率、限制极端比例，是几个不同步骤。

## 3. 双侧屏蔽与PPO裁剪不一样

把比例想成“当前愿意做这个动作的程度，相对过去变了多少”。PPO的截断是否起作用还取决于优势正负；原文DIS则把比例带之外的token从更新中屏蔽。

明确用端点L、U写，可以避免符号含混：

$$
m_t=\mathbf{1}\{L<r_t<U\},\qquad w_t=m_t r_t.
$$

本文教学若采用加权对数概率形式，将把权重当作固定系数：

$$
J=\operatorname{mean}_t[\operatorname{sg}(w_t)\,\hat A_t\,\log\pi_\theta(a_t\mid s_t)].
$$

sg表示停止对权重求导；这是这里明确选择的计算图。原论文公式1没有写stop-gradient，不能凭公式外观认定作者实现已经使用它。若让r也继续求导，会多出一项，甚至改变方向；这个区别已由[Lab131](/zh-cn/labs/glm5-async-credit)复算，不再制造一套重复训练结果。

原文正文用闭区间，公式3用严格不等号；实验段的epsilon数值也容易被误当直接端点。复现需要作者配置或实现进一步确认，不能从社区实现反推论文实际设置。本书小实验直接声明L、U和边界行为。

## 4. 只有一次回答，优势从哪里来？

只有一个奖励时，若仍减去“本组平均奖励”，结果恒为0。SAO使用critic估计当前状态的回报，给一次实际结果提供参照。

这个参照也可能不可靠。论文让critic每次演员更新对应两次更新，并冻结critic的注意力参数，只更新指定部分；还强调价值模型预训练。它们是为当前实验改善估值，不是“critic越快越好”的普遍定律。

不能只盯解释方差EV：

$$
EV=1-\frac{\operatorname{Var}(R-V)}{\operatorname{Var}(R)}.
$$

原创反例：预测值总比回报高10，残差为常数，EV能达到1，但MSE为100。更小的梯度范数也不自动证明优化更好，尤其当冻结前后可训练参数集合不同。至少把误差、校准、有效参数和任务结果放在一起看。

## 5. 跳过观察，是跳过哪一条边？

考虑“动作词—工具观察—动作词”。工具观察仍是下一次决策的上下文；跳过它，指优势递推不把观察词当演员动作节点。

若下一动作节点为next(t)，教学递推为：

$$
\delta_t=R_t+\gamma V_{\mathrm{next}(t)}-V_t,\qquad
A_t=\delta_t+\gamma\lambda A_{\mathrm{next}(t)}.
$$

末尾真正终止时后继价值为0。仅因预算用尽而截断时，是否保留后继估值由任务定义决定，不能省略这条边界。

两动作价值0.2、0.4，最后奖励1，gamma=1、lambda=0.9，得到优势[0.74,0.6]。在中间插一个伪价值8的观察词，若先全串递推再把观察loss清零，第一项会变1.446。loss mask与递推结构不是同一件事。

这里固定动作节点的价值，只隔离递推算法。真实环境观察仍会改变后续状态、奖励和估值；不能据此宣称外部随机性从任务里消失。

<ActionCreditLab />

## 6. 论文的实验究竟证明到哪里？

主要对照使用Qwen3-30B-A3B-Thinking-2507；数学工具任务先做TIR SFT，编码任务采用另一初始化流程。论文说方法被用于GLM5.2训练，并不意味着表中30B结果就是GLM5.2成绩。

编码表里23.0、27.0、29.8分别对应底座、GRPO加DIS和SAO：SAO相对中间一项增加2.8个百分点。图1把中间列统称GRPO，读者需要回到表2辨清对照。

评测中的16次或4次运行取平均pass@1，不能写成pass@16或pass@4。组内训练采样数、每次评测尝试数、多个训练种子也是不同概念。原文没有给出足以重建所有不确定性的逐题原始输出。

附录用400步比较token与step粒度，不能把这张表和主实验最终表混成同一个阶段。观察到step方法较差，也不证明所有任务上step估计都差；附录明确限制了小模型、短任务等外推范围。

## 7. 风格变化实验不是现实用户在线训练

论文在受控环境里切换偏好，用模型裁判同时判断质量与风格。候选风格集合在最后一阶段也变了，所以不只是把同一静态任务上的奖励函数换了一个标签。

其中历史均值基线用最近128个奖励，而前面消融说的是每prompt最近8个；不是同一种窗口。两者恢复速度的差别不能只用“均值一定落后”概括。

图5显示切换附近SAO也会跌落，部分阶段历史均值先达到更高奖励；后续恢复与稳定阶段才出现另一趋势。把曲线只截到对自己有利的一段，会改变读者理解。

本文没有展开GLM发布博客提到的上下文压缩算法。SAO、压缩策略、训练框架和部署系统要分别找证据，不能只因同段出现就当成同一项已复现技术。

## 8. 六个核对题

<details><summary>single-rollout是否表示batch size等于1？</summary>

不是。它说每个prompt采一条轨迹；论文训练批仍为128条。入队资格与梯度更新批量是两个设置。
</details>

<details><summary>把观察token的loss设0，为什么仍可能算错优势？</summary>

它们可能已经参与价值差分和折扣递推，影响更早动作的优势。应先明确动作链，再算优势，而不是最后才把观察loss清零。
</details>

<details><summary>跳过观察会让模型不知道工具结果吗？</summary>

不会。观察仍进入下一动作的状态表示；只是不作为演员采样动作参与这条优势递推链。
</details>

<details><summary>EV等于1是否说明价值预测准确？</summary>

不一定。常数偏差不增加残差方差，EV可能很好而MSE很大；回报方差0时还不能直接使用这个比值。
</details>

<details><summary>SAO编码29.8相对GRPO加DIS27.0，是提高多少？</summary>

是2.8个百分点；相对百分比约10.37%。两种口径应标明，不能写成提高6个百分点或把它当GLM5.2的得分。
</details>

<details><summary>公式没有stop-gradient标记时，能直接假定它已经detach吗？</summary>

不能。需要看实现或明确自己的教学选择。相同前向值可以有不同梯度；本书分别保留论文写法、未知项和已验证的小实验计算图。
</details>
