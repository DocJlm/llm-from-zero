---
id: paper-glm5
title: 带读GLM-5：公式里的权重，还要不要再求一次导？
description: 拆开旧权重与计算后端，比较硬mask、PPO和CISPO，检验同值异梯度与评测分母。
kind: paper
part: 训练过程与实验方法
order: 137
originalTitle: "GLM-5: from Vibe Coding to Agentic Engineering"
originalUrl: https://arxiv.org/abs/2602.15763v2
sourceChecked: 2026-10-22
code: labs/131-glm5-async-credit/README.md
prerequisites:
  - id: course-ppo-clipping
    title: PPO究竟截断了什么：旧回答、概率比与裁剪
    link: /zh-cn/course/11-reinforcement/ppo-clipping
related:
  - model-glm5
  - lab-glm5-async-credit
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

# 带读GLM-5：公式里的权重，还要不要再求一次导？

采用2026-02-24的v2，共40页。以下标量实验解释计算图，不是GLM-5训练复现。

## 1. 从“同一份答案由谁写出”开始读

一个代码Agent先查文件，再等待测试。等待期间，训练器已经把模型更新了几次。它回来继续生成时，前后两段可能来自不同版本。若把整份回答都当成最新模型刚刚写的，就忽略了采样分布变化。

论文第3节讨论推理训练与推理服务之间的概率差异，第4节进一步讨论异步长任务。先把“旧权重”“当前权重”“训练后端”“推理后端”四件事写在纸上，后面的多个比值才不会混在一起。[原文第11—17页](https://arxiv.org/abs/2602.15763v2)

背景可先读[组内相对目标](/zh-cn/course/11-reinforcement/group-relative-objectives)；[模型专题](/zh-cn/models/glm5)负责架构、模板与任务评测，本篇聚焦目标函数和证据。

## 2. 先看架构证据能支持到哪里

表1比较GQA、MLA和Muon Split组合。不要只挑一个变好的格子：其中MLA加Split的GSM8K分数45.0，低于普通MLA的46.2。作者研究的是跨任务取舍，不是每项指标都单调提升。

DSA的表3同样有提高与下降。SQuAD由79.7到86.0，Hotpot由66.3到63.0。图6只显示平滑后的SFT损失接近，不能把它换成所有回答完全一致。第7页比较滑动窗口和GDN时用GLM-9B及190B继续训练；DSA补充实验用GLM-4.7-Flash与150B。模型和预算不同，不能直接解释成单一结构的严格等预算胜负。

逐字核查也能阻止错误进入实验：第6页写40层底座，却印了41字符的S/F布局串；表10列78主层，而第4页写80层。没有额外解释时，不删除字符、不补层，也不把它们抄成可运行配置。报告给研究方向，发布配置和实际实现负责进一步确定操作细节。

## 3. 第3节的两个比值，各在修正什么？

固定一个被采样动作a及当时上下文s。令“旧”指生成这批数据的权重版本，train和infer指两个计算后端。论文推理RL部分可拆成两层：

$$
\rho=\frac{\pi_{\mathrm{old,train}}(a\mid s)}{\pi_{\mathrm{old,infer}}(a\mid s)},\qquad
r=\frac{\pi_{\theta,\mathrm{train}}(a\mid s)}{\pi_{\mathrm{old,train}}(a\mid s)}.
$$

ρ比较同一旧权重在两个后端给出的概率；r比较训练后端的新旧权重。旧权重固定，不保证不同量化、内核和采样处理下的概率完全相同。

Eq.1把ρ在允许范围内保留，范围外归零；同时对r使用PPO目标。例子中ρ=1.8且β=2时保留1.8；ρ=2.1时变成0，而不是压到2。这个规则与PPO的`min`也不是同一件事。原文给β=2、下界偏移0.2、上界偏移0.28；这些属于第3节设置，不直接移作第4节异步Agent的已知超参数。

第12页说冻结DSA索引器，并提到其设置下`torch.topk`的确定性。官方API对相同分数的索引明确不保证稳定。因此“索引器参数没变”还不足以推出任意设备、任意并列分数下选中的位置都一样。[PyTorch topk说明](https://docs.pytorch.org/docs/2.14/generated/torch.topk.html)

## 4. 第4节的硬mask与PPO，别共用一个解释

异步部分改用轨迹保存的rollout log-probability，计算当前概率与采样记录的直接比值。令l、h是上下界；原文Eq.5用严格不等号：

$$
r_t=\exp(\log\pi_\theta(a_t\mid s_t)-\log\pi_{\mathrm{rollout}}(a_t\mid s_t)),\qquad
f(r_t)=\begin{cases}r_t,&l<r_t<h,\\0,&\text{其他情况}.\end{cases}
$$

把l=0.8、h=1.28作为教学选择。r=1.4时，硬mask不论优势正负都把该token贡献置零。PPO则不同：正优势时，继续提高r不再增加目标；负优势时，r=1.4仍可能收到降低该动作概率的梯度。反过来在r=0.7，正优势的PPO仍会推动概率上升。它保护目标的方式与丢弃样本不同。

原文前一页正文写闭区间，而公式写开区间；本实验按公式处理精确边界，并把等号行为单列。不要用浮点舍入恰好越界来“验证”本来想测的规则。

这里还要检查概率语义。若推理端保存的只是未经过temperature/top-p的模型logit归一化值，就不能不加说明地称为实际采样行为概率。token、概率、采样设置和版本必须一起记录。

## 5. 同一个前向值，为什么会得到相反的梯度？

原文Eq.3写成重要性权重乘优势，再乘当前log-probability，没有明示这个权重是否停止求导。第14页的蒸馏公式则明确写了stop-gradient。这个差别值得做最小实验，而不是凭排版猜实现。

令p为一个伯努利动作的当前概率，z为它的logit；优势取+1，旧概率q固定为0.1，当前p也为0.1，所以r=p/q=1，在保留区间内。比较：

$$
J_{\mathrm{stop}}=\operatorname{sg}(r)\log p,\qquad
J_{\mathrm{literal}}=r\log p,\qquad
\left.\frac{\partial J_{\mathrm{stop}}}{\partial z}\right|_{r=1}=1-p,\qquad
\left.\frac{\partial J_{\mathrm{literal}}}{\partial z}\right|_{r=1}=(1-p)(1+\log p).
$$

`sg`表示保留数值、停止这条路径求导。两者前向都是log(0.1)，约−2.302585；梯度却分别为+0.9与约−1.172327。若最大化J，前者提高动作概率，后者降低它。若代码最小化loss，应先把目标取负，不能混用方向。

数值有限差分也要对应计算图。检验停止求导目标时，需要在参考点固定权重，再扰动z；每次扰动都重算权重，测到的就是另一种目标。这个细节由[Lab131](/zh-cn/labs/glm5-async-credit)同时用解析、自动求导和有限差分检查。

当前slime代码的CISPO函数显式分离截断后的权重，但它用clamp而非硬mask；REINFORCE结合固定重要性权重又是另一条可配置路径。已读的十月源码有助说明实现选项，不能充当二月作者训练设置的唯一证据。[固定PPO/CISPO代码](https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/utils/ppo_utils.py)

<Glm5AsyncLab mode="gradient" />

## 6. 复制样本、中心化与分母

第15页先打印“组内奖励减平均，再取平均”的式子。对固定一组数，它恒为零：

$$
\bar R=\frac{1}{K}\sum_{i=1}^{K}R_i,\qquad
\frac{1}{K}\sum_{i=1}^{K}(R_i-\bar R)=0.
$$

它没有充分写出可训练的策略概率依赖，不能据此直接实现策略损失，也不能据此断言作者实际训练无效。前一篇[GLM-4.5带读](/zh-cn/papers/glm45)也讨论过这类简写。

更具体的问题是补组。目标组大小4，三个有效奖励为`[1,0,0]`，平均1/3。如果重复第一条变成`[1,0,0,1]`，平均成了1/2，优势也跟着变。论文说超过半组才重复有效样本，却未在这段明确选择哪条；本实验的确定性重复只是一种演示，不代替作者算法。

还应同时报告尝试轨迹数、有效独立轨迹数、补齐后的行数、被mask的token数。用剩下的token作分母，与用原始有效动作数作分母，会改变梯度尺度。当前slime相关代码区分修正后的mask与原始统计分母，但自定义归约分支仍可能改变行为；读一个函数名不足以确认完整训练目标。

## 7. 评测表的脚注，决定数字能不能比较

表7的HLE默认text-only，带星号的若干对手使用full set。Terminal-Bench的原始题集、修订指令题集，以及Terminus和Claude Code两套框架也分别列出。改题、改输出预算、改时间上限，都不能省略后只比较分数。

在 [SWE-rebench 的表 9](https://arxiv.org/pdf/2602.15763v2#page=27) 中，GLM-5 和 GLM-4.7 的解决率分别为 42.1% 和 41.3%，对应的均值标准误（SEM）分别是 1.21 和 2.12 个百分点。看 Pass@5，两个模型分别为 50.0% 和 56.3%。它说明“平均更好”和“多次尝试至少一次成功”可能排序不同。0.8个百分点差异与SEM不是显著性检验，也不能仅凭任务较新就断言完全没有训练污染。

CC-v2里，一个检查项正确与整项任务正确分开；论文前端三栈共220任务、949检查项。三个栈CSR的简单均值74.8能对应图4，而四个构建比例的简单均值为98.75，与正文98.0不一致；缺少构建样本权重时保留差异，不替作者创造分母。

还有发布物间差异：固定模型卡的Tool-Decathlon为38.0，论文表7为39.2；模型卡的Opus BrowseComp带管理分数67.8，论文为57.8。本页采用论文版本作论文解释，并记录不同版本，不能拼成一张看似同条件的表。

### 多修好一次，反而少覆盖两道题 {#coverage-count}

把表 9 放在旁边，自己画一张小表。四个程序各有一个错误，每个程序都让两位助手各试五次。一次修复只有通过全部测试才算成功。下表是为算清分母虚构的计数，没有使用原评测的逐题记录。

| 助手 | 第一题 | 第二题 | 第三题 | 第四题 | 成功次数 | 至少成功一次的题数 |
|---|---:|---:|---:|---:|---:|---:|
| 甲 | 5 | 4 | 0 | 0 | 9 | 2 |
| 乙 | 3 | 2 | 2 | 1 | 8 | 4 |

只能各试一次，就从每格的五次中等可能地选一次。甲平均能修好 $9/20=45\%$，乙是 $8/20=40\%$。能试五次，而且测试能找出成功的版本，就把每个非零格子记为 1。甲覆盖 2/4，乙覆盖 4/4。甲在第一题上重复做对，增加了成功次数，覆盖的题数没有跟着增加。

再遮住甲的四格，只告诉你它一共成功九次。每题最多贡献五次，九次至少分到两道题，也可以分成 3、2、2、2，四道题都做对过。只有总次数，无法还原五次尝试覆盖了哪些题。若没有能辨认正确补丁的测试，还要另评从五份候选中选出一份交付的效果。

## 8. 六个问题，检查你是否真的读懂了公式

<details><summary>为什么旧权重的train/infer比值不一定为1？</summary>

权重版本相同不代表计算后端、量化、归一化与采样处理相同。应比较同一动作和上下文下实际记录的概率定义。
</details>

<details><summary>r=1.4、优势为负，硬mask与PPO是否都无梯度？</summary>

按本例区间，硬mask为零；PPO仍可对不利动作施加降低概率的梯度。裁剪目标与丢弃贡献不是同一操作。
</details>

<details><summary>前向值相同，能证明两个训练目标等价吗？</summary>

不能。权重是否参与求导决定计算图。p=q=0.1时，本例两目标值相同而梯度异号。
</details>

<details><summary>对stop-gradient做有限差分时，哪一项必须固定？</summary>

把参考点的权重固定，只扰动应求导的log-probability；否则数值检验会重新引入原本停止的那条路径。
</details>

<details><summary>把三个有效样本补成四行，能说采样了四条轨迹吗？</summary>

不能。独立有效轨迹仍有三条；重复可能改权重与优势，必须把重复数单独记出。
</details>

<details><summary>现在的slime显式detach，是否证明报告Eq.3当时也如此？</summary>

不能。已核代码晚于报告且支持多个配置分支；能说明实现选择与数学区别，不能补造未公开的历史运行配置。
</details>
