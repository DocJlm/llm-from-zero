---
{
  "id": "model-seed-thinking",
  "title": "Seed1.5-Thinking：长推理先要有可信的反馈",
  "description": "从200B/20B的参数账、难例验证器到优势传递与生成队列，分开理解作者报告和原创实验。",
  "kind": "model",
  "part": "Seed与推理训练",
  "order": 154,
  "family": "Seed",
  "versions": [
    "Seed1.5-Thinking / Seed-Thinking-v1.5"
  ],
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "course-baselines-values-advantages",
      "title": "基线、价值与优势",
      "link": "/zh-cn/course/11-reinforcement/baselines-values-advantages"
    },
    {
      "id": "course-mixture-of-experts",
      "title": "MoE的路由与参数账",
      "link": "/zh-cn/course/09-modern-architectures/mixture-of-experts"
    }
  ],
  "related": [
    "paper-seed-thinking",
    "lab-warehouse-route",
    "course-baselines-values-advantages",
    "course-controlling-policy-changes",
    "course-small-reward-training",
    "course-rl-resource-costs",
    "course-mixture-of-experts",
    "model-seed-oss"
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

# Seed1.5-Thinking：长推理先要有可信的反馈

## 1. 答案相同，为什么批改结果不同

一道题的参考答案写2187，学生写$3^7$。按字符串比较，它们不同；按整数运算，它们相等。若训练程序因此把正确答案判错，学生收到的反馈便与任务目标相反。让学生写更长，并不会自动修复批改器。

Seed1.5-Thinking把数据、奖励、强化学习算法和系统放在同一条链路里讨论。它在2025年4月首次报告，仓库和早期介绍仍用Seed-Thinking-v1.5这个名称；这里采用[arXiv v3](https://arxiv.org/abs/2504.13914v3)。两个名称不应被数成两个独立模型成果。

本页聚焦2025年4月的早期推理路线。Seed-OSS、后续Seed1.6/1.8/2.x与视觉、生成、声音分支属于不同版本线，不能从这一份报告推断整个家族的结构，也不能拿后代公开配置补前代未知。

## 2. 一次只激活20B，为什么不能只存20B

报告给出的规模为总参数约200B、每token激活约20B，采用混合专家（MoE）。直观上，仓库里有许多专家，但一次处理只选择其中一部分。少量专家参与这次计算，并不意味着其他专家的权重从此不需要保存。

若只按每参数2字节估算，200B权重约400GB，而20B约40GB。这只是权重的十进制字节算术，不是某种设备能运行模型的承诺；缓存、激活、路由、通信及训练优化器另有开销。报告没有给出完整层数、专家数、所有路由参数和可下载权重，不能把后续开放模型的配置套进来补空白。

还要分清消融表里的Seed-150B-MoE。报告明确把它作为有限步数的对照模型，不能用150B覆盖主模型的200B。关于总量、激活量和显存的不同账目，可回到[MoE主线](/zh-cn/course/09-modern-architectures/mixture-of-experts)。

## 3. 长推理数据不是把普通答案加长

训练先做监督微调，再强化学习。SFT约40万条实例，其中30万可验证、10万偏好类；可验证提示从RL训练材料采样。这些是实例数量，不能直接说成40万道互不重复的原创题。训练每例截到32000 token，做两轮，学习率由$2\times10^{-5}$按余弦降到$2\times10^{-6}$。

RL材料分为STEM、代码、逻辑题及非唯一答案任务。STEM清理后约10万题，逻辑题约1万；代码需要题面、测试和检查程序。先去掉残缺或歧义题目，再找过于容易的题和疑似错误参考答案。模型多次给同一个不同答案，只是触发人工复核的线索，不能凭多数票改写真值。

对于创作、摘要等任务，报告比较两份回答的相对质量。这里的“偏好高”不同于数学答案正确，也不同于事实完全可靠。两种反馈可以一起训练，但要检查分布和量纲，不能把它们随手相加就当成同一种质量。

## 4. 验证器也需要自己的考卷

Seed-Verifier看题目、参考和回答，判断数学意义是否一致；Seed-Thinking-Verifier进一步训练分步核验。报告表1在456条人工标注样本上给出82.7%与99.3%。这些样本专门来自前一种验证器难以稳定处理的情况，因此是有意构造的难例集，而不是从所有题目随机抽样。

99.3%说明作者在这份难例集上报告了更好的判断，不能解释成“任何题都99.3%可靠”。验证器也可能误把错答案判对，或接受格式看似严密的错误推导。最危险的不是单次批改失误，而是模型通过训练学会反复利用同一种漏洞。

设计实验时应同时保留训练奖励与独立验收。下面的原创仓库任务要求先拿两件货再到终点；故意漏检的奖励只看最后地点。错误奖励和完整成功率必须分开。

<WarehouseRouteLab />

配套小Transformer诊断三组都只有0/16完整成功，不能据此说已经学会规划。后来64条真实分组采样中，完整评分全错，漏检奖励却给9条正奖励：这证明反馈有漏洞，不证明短训练已学会主动利用漏洞。

## 5. 更新多大、哪些词得到反馈

强化学习要比较某个动作比通常好多少，这个差值叫优势。即使优势为正，也不宜一次把该动作的概率推得过高。报告使用上下边界可分开的概率比裁剪。设新旧概率比为1.4、优势为2，上界1.2时，裁剪目标贡献封顶2.4；把上界放到1.5，贡献可到2.8。

这不是让所有概率都增大。优势为负时，最小值选择的分支不同；同样的1.4乘−2得到−2.8，放宽上界并不会把坏动作变成好动作。[策略变化主线](/zh-cn/course/11-reinforcement/controlling-policy-changes)给出概率比和裁剪的背景。

长序列还有反馈传得多远的问题。终点才知道对错，前面许多token如何得到训练信号？报告讨论价值预训练、不同的价值/策略GAE参数，以及随回答长度改变的GAE系数。另用按token归约，避免先各句平均再平均造成不同的token权重。它们改变的是学习信号，不能仅凭某一式就证明训练稳定或能力提升。

## 6. 别让最快生成的题决定训练内容

一批回答长度差别很大，短回答结束后，系统可能一直等最长的一条。报告的Streaming Rollout System把未完成生成与当前更新分开，允许部分回答从带版本的模型快照继续，调节最新策略和旧快照样本的比例。

这种设计希望减少等待，也引入新的问题：某个token究竟由哪一版策略产生？迟到的长回答是否被遗漏？如果只拿先完成的回答训练，训练分布会不会偏向短题？实际实验必须保留样本身份、生成版本、完成状态和消耗，不能把丢掉长回答后的快速度当作等价训练加速。

报告给出系统加速描述，但没有足够的硬件、负载和完整调度轨迹让读者直接重建该倍率。CPU事件模拟可解释等待和版本变化，GPU实现还需测量通信、内存、吞吐和质量，不能把模拟时间写成实测秒数。

<SeedQueueLab />

## 7. 同一张榜单里也有不同分母

作者在数学题上平均32次响应，GPQA平均8次；Codeforces同时报avg@8和pass@8。后者问的是八次里是否至少成功一次，包含重复尝试成本，不是单次成功率。年度AIME只有30题，同题生成32次也不会变成960道不同题。

人评部分必须谨慎：摘要说相对R1有8%的胜率优势，正文却写整体胜率8%，同时据此称更优，定义不够清楚。图2五档整数标签两组都合计97%，又没有原始计数和取整方式。因此这里不把8%换算成54%或58%的胜率，也不据图重建精确均分。

报告中RFT前置的对照从58%到54%，只能说明那份设置下的结果；不能写成拒绝采样普遍有害。DAPO/VAPO在两种模型上的次序一致，也不保证所有规模和任务都保持次序。配套[仓库路线实验](/zh-cn/labs/warehouse-route)已把奖励、优势、采样成本和独立成绩分开：包含可运行数据/评分、SFT/PPO、断点恢复、真实版本队列及CPU至多GPU实验设计。完整训练与短诊断的范围分别记录。

## 8. 阅读检查

<details class="check-question"><summary>1. 写法不同的答案一定该判错吗？</summary>不一定。2187与3的7次方数学等价；要检查表达含义、允许语法与有效范围，而不是只比字符串。</details>

<details class="check-question"><summary>2. 激活20B能直接按40GB安排整个模型吗？</summary>不能。200B总权重、缓存、激活、通信与运行器仍要计入，激活量主要描述每token参与计算的部分。</details>

<details class="check-question"><summary>3. 456难例上的99.3%能代表所有输入吗？</summary>不能。样本经过专门选择，必须保留分布范围，并另测普通题、未知输入和对抗错误。</details>

<details class="check-question"><summary>4. 裁剪上界放宽，所有动作都会更受鼓励吗？</summary>不会。优势的正负决定目标分支，上例负优势仍贡献−2.8，不变成奖励。</details>

<details class="check-question"><summary>5. 丢掉迟到回答会使系统比较更公平吗？</summary>不会。任务分母和训练分布变了。应保存未完成状态、版本与成本，单列调度策略造成的选择变化。</details>

<details class="check-question"><summary>6. 为什么不能把报告中的8%直接写成54%胜率？</summary>缺少明确的净胜差、平局及分母定义，正文表述又有歧义。换算需要原始口径，不能靠猜测修补。</details>

继续阅读：[报告带读](/zh-cn/papers/seed-thinking)、[价值与优势](/zh-cn/course/11-reinforcement/baselines-values-advantages)、[强化学习资源](/zh-cn/course/11-reinforcement/rl-resource-costs)。来源以[固定v3报告](https://arxiv.org/abs/2504.13914v3)及[固定仓库](https://github.com/ByteDance-Seed/Seed-Thinking-v1.5/tree/7faa16ca6a169b8a1e221e7fb5b0f5e1705415f0)为准，未重印上游图表。
