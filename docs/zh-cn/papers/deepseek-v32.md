---
id: paper-deepseek-v32
title: 带读 DeepSeek-V3.2，第一行为什么有两个候选
description: 从四个位置读稀疏索引和因果掩码，再用三个概率分布检查策略梯度，跟踪两次工具返回，核对图表中的赛次与评测条件。
kind: paper
part: 模型报告与系统证据
order: 393
originalTitle: "DeepSeek-V3.2: Pushing the Frontier of Open Large Language Models"
originalUrl: https://arxiv.org/abs/2512.02556v1
sourceChecked: 2026-12-11
code: labs/14-deepseek-mechanisms/dsa_positions.py
prerequisites:
  - id: course-causal-attention
    title: 亲手算一次因果注意力
    link: /zh-cn/course/06-transformer/causal-attention
  - id: course-latent-attention
    title: 把历史存成一份小表示
    link: /zh-cn/course/09-modern-architectures/latent-attention
related:
  - model-deepseek-v3
  - model-deepseek-shared-history
  - lab-deepseek-mechanisms
  - course-group-relative-policy-optimization
  - course-task-state-and-memory
sources:
  - title: DeepSeek-V3.2 技术报告
    url: https://arxiv.org/pdf/2512.02556v1
    version: 2025-12-02，v1，正文与附录 23 页
  - title: DeepSeek-V3.2 推理实现
    url: https://huggingface.co/deepseek-ai/DeepSeek-V3.2/blob/a7e62ac04ecb2c0a54d736dc46601c5606cf10a6/inference/model.py
    version: a7e62ac0，Indexer 与 MLA
  - title: DeepSeek-V3.2 消息编码与解析
    url: https://huggingface.co/deepseek-ai/DeepSeek-V3.2/blob/a7e62ac04ecb2c0a54d736dc46601c5606cf10a6/encoding/encoding_dsv32.py
    version: a7e62ac0，encode_messages 与 render_message
---

<script setup>
import DsaPositionWeights from '../../.vitepress/theme/components/DsaPositionWeights.vue'
</script>

# 带读 DeepSeek-V3.2，第一行为什么有两个候选

模型要接着写“今天下雨”。为了看清计算，假设每个字占一个位置，从 0 开始编号。程序一次拿到四个字，同时计算四行注意力。我们给每一行两个名额，让它挑出最值得读的位置。

先停在“今”这一行。它要预测下一个字，只能用“今”。如果程序返回了两个编号，第二个一定越过了这条界线。**模型会偷看到后面的字吗？**

打开 [DeepSeek-V3.2 技术报告 v1](https://arxiv.org/abs/2512.02556v1)，从第 4 页图 2 读起。图右边的绿色分支负责挑位置，左边的大块负责把信息读出来。沿这两条线走到源码，就能找出第二个编号去了哪里。后半篇再去第 7 页看训练，去第 9 页看模型调用工具时会把什么带到下一步。

## 图 2 里的绿色分支挑什么？ {#two-scores}

回想 [V3 的多头潜在注意力](../models/deepseek-v3)。每个位置留下一个压缩表示，多个查询头可以共用。读到一篇很长的文章时，即便每份记录很小，逐份翻查仍然费力。V3.1-Terminus 已经用了这种存法。V3.2-Exp 引入一套给位置打分的索引器，V3.2 沿用了这一架构。论文称这套选择机制为 **DeepSeek Sparse Attention**，简称 DSA。[第 2.1 节](https://arxiv.org/pdf/2512.02556v1#page=3)

把手指放在图 2 底部的输入上，沿绿色线读到右边。当前词元产生几份查询和每份查询的权重，每个备选位置提供一把索引键。式（1）把当前查询位置记作 $t$，备选位置记作 $s$，索引头编号记作 $j$。去掉上标后可以写成

$$
I_{t,s}=\sum_j w_{t,j}\max(0,q_{t,j}\cdot k_s).
$$

例如两个头对同一把键的点积是 4 和 −2，权重是 0.5 和 0.25。先把负点积截成零，再加权，得到 $0.5\times4+0.25\times0=2$。如果先加权求和才截负数，算出来会是 1.5。读式（1）时要看清括号包住了什么。

再把手指移到图 2 的 `Top-k Selector`。它把得分靠前的位置交给主注意力。主注意力取回这些位置的键值记录，各个头分别算自己要读多少。这是式（2）的工作。固定发布配置有 64 个索引头，每头 128 维，最多选 2,048 个位置。主注意力有 128 个查询头。两个“128”数的东西不同。[图 2](https://arxiv.org/pdf/2512.02556v1#page=4) · [发布配置](https://huggingface.co/deepseek-ai/DeepSeek-V3.2/blob/a7e62ac04ecb2c0a54d736dc46601c5606cf10a6/config.json)

## 第一行的第二个槽去了哪里？ {#first-slot}

下面用四个位置和两个主注意力头。分数由我们指定。先保持查询位置 0、名额 2，勾选再取消“逐词解码”。留意返回的槽有几个，位置 0 的权重有没有变。

<DsaPositionWeights />

**预填**时四行一起算。索引器先把每一行的未来分数压到负无穷，再统一取两项。位置 0 只有一个有限分数，另一个编号会从并列的未来位置中取出。图里把这个槽标成“空位”，表示它对结果没有贡献。代码里这个槽仍有一个编号。

打开作者实现，依次看三处。

1. 第 481–483 行给索引分加因果掩码，再取 `min(self.index_topk, end_pos)` 项。这里用到的末端是整批输入的末端，所以每行返回的数组等宽。
2. 第 584–588 行按选出的编号放行主注意力分数。第 585 行还会**再叠加一次因果掩码**。即使多出的编号是 1，它也会重新被挡住。做 softmax 后，第一行的四个权重是 `[1, 0, 0, 0]`。
3. 第 596–605 行是逐词解码分支。在只有“今”的时刻，缓存的长度就是 1。按同一条取小规则只需一个槽，得到的有效权重仍然是 1。

可以把第二步想成一道检查题。若在这份实现中跳过第 585 行，让编号 0、1 都通过，而主分分别为 0 和 1，未来的“天”就会拿到 $e/(1+e)\approx0.7311$ 的权重。前面在索引分上做过一次遮挡，后面新建的主注意力掩码仍然需要知道时间边界。[索引器](https://huggingface.co/deepseek-ai/DeepSeek-V3.2/blob/a7e62ac04ecb2c0a54d736dc46601c5606cf10a6/inference/model.py#L481) · [主注意力的两条路径](https://huggingface.co/deepseek-ai/DeepSeek-V3.2/blob/a7e62ac04ecb2c0a54d736dc46601c5606cf10a6/inference/model.py#L574) · [Lab14 的分块检验](../labs/deepseek-mechanisms)

把查询位置改成 3，仍给两个名额。对应“今、天、下、雨”的索引分依次为 4、2、3、1，入选位置 0 和 2。看看两个头各自打的分。

| 这一行用来做什么 | 今 | 天 | 下 | 雨 |
| --- | ---: | ---: | ---: | ---: |
| 索引选位置 | 4 | 2 | 3 | 1 |
| 头 1 的主分 | 0 | 1 | 2 | 3 |
| 头 2 的主分 | 2 | −1 | 0 | 1 |

头 1 最喜欢的“雨”已经落选。只在“今”和“下”之间分配权重，“今”得到 $1/(1+e^2)\approx0.1192$，“下”得到约 0.8808。头 2 用同一份名单，却把 0.8808 给了“今”。把名额改为 3，猜猜先回到名单的是“雨”还是“天”。答案取决于表的第一行。

### 一次旋转修正怎样换掉第一名

[旋转位置编码](../course/09-modern-architectures/rotary-and-long-context)要先指定哪两个通道配一对。Exp 的官方修正让索引查询和索引键按前后半区配对，主注意力仍按相邻通道配对。用四个坐标就能看出差异。第一对每步转 90°，第二对不转。位置 2 的查询为 $(0,1,0,0)$，位置 0 的键为 $(1,-1,0,0)$，位置 1 的键为 $(0,1,0,0)$。

相邻配对时，位置 2 的查询转成 $(0,-1,0,0)$，位置 1 的键转成 $(-1,0,0,0)$。两个点积截去负数后为 1、0。若第一对改成坐标 0 和 2，查询中的 1 在不转的那对里，位置 1 的键也保持原样。此时得到 0、1。若只检查向量长度，两个版本都会过关。[作者修改记录](https://github.com/deepseek-ai/DeepSeek-V3.2-Exp/commit/8631a813356d39b09a5c1ee1cde8ed6015559eb3)

## 索引器怎样学会选位置？ {#train-index}

报告第 4 页先让主注意力读完整个可见前缀，只训练索引器。假设两个主注意力头的分布分别是 $(0.8,0.1,0.1)$ 和 $(0.4,0.4,0.2)$。按位置相加，再除以总和 2，得到老师给出的目标 $(0.60,0.25,0.15)$。式（3）用 KL 散度衡量索引器的预测和这个目标相差多远。

到了式（4），索引器挑出一组位置，主注意力也在这些位置上算。以同一组数举例，假设索引预测为 $(0.5,0.1,0.4)$，只留前两名 0 和 2。把原目标限制在这两项上再归一化，比例为 $0.60:0.15=4:1$。索引预测在这两项上的比例为 $5:4$。这时计算的是两个二项分布的距离。落选的位置 1 失去了这一次对齐损失的直接梯度。报告还说明索引输入切断梯度，主干继续从语言建模目标学习。[式（3）与（4）](https://arxiv.org/pdf/2512.02556v1#page=4)

按每条 131,072 个词元复算，预热用 $1{,}000\times16$ 条序列，约 21 亿个词元。稀疏训练用 $15{,}000\times480$ 条，约 9,437 亿个词元。把这两笔和第 6 页后训练的描述分开记，才能看清哪笔计算在教索引器。

### 图 3 的两根纵轴

如果主注意力对每个查询只计算 $k$ 个位置，长度 $L$ 下的这部分计算量从 $O(L^2)$ 降到 $O(Lk)$。轻量索引还要给位置打分，仍有 $O(L^2)$ 的部分。上面读的参考程序先算整行主分再遮挡，数一数剩下几个非零权重，无法推出服务能加速多少。

第 6 页图 3 的左图是预填，纵轴上限为每百万词元 0.7 美元，右图是解码，上限为 2.4 美元。作者按 H800 部署测量和每 GPU 小时 2 美元估算。左图靠近起点时两条曲线还有交叉。要读出差距，得先确定阶段、位置和刻度。[成本假设与图 3](https://arxiv.org/pdf/2512.02556v1#page=5)

读到 [V4 与 V4.1](../models/deepseek-shared-history#which-positions)时再做一次上面的实验。那里的索引还会碰到压缩后的条目和块，选中一个块时要继续问里面哪些位置已经可见。

## 式（7）的比值要不要参与求导？ {#ratio-gradient}

翻到第 7 页。这里又出现了 KL，这次比较的是生成下一个词元的策略。把问题缩成一道三选一的题。题干固定，旧模型生成了一批答案。更新几步后，手上还是旧答案，正在训练的模型却已经变了。

| 动作概率 | A | B | C |
| --- | ---: | ---: | ---: |
| 负责采样的旧策略 $o$ | 0.50 | 0.25 | 0.25 |
| 正在更新的当前策略 $q$ | 0.20 | 0.30 | 0.50 |
| 用作参照的固定策略 $p$ | 0.10 | 0.60 | 0.30 |

A 在旧样本里出现得太多。要用旧样本估当前分布下的平均值，就给每次出现的 A 乘 $0.20/0.50=0.4$。C 出现得太少，给它乘 $0.50/0.25=2$。这种调整叫重要性加权。

沿用[策略变化一课](../course/11-reinforcement/controlling-policy-changes)的记号，令 $u_i=p_i/q_i$，单项 $k_3(i)=u_i-\log u_i-1$。式（7）把刚才的比值乘在外面。在三个动作概率都为正的例子里，按旧策略求平均就得到

$$
\begin{aligned}
\sum_i o_i \frac{q_i}{o_i} k_3(i)
&=\sum_i q_i k_3(i)\\
&=\sum_i(p_i-q_i)+\sum_i q_i\log\frac{q_i}{p_i}\\
&=D_{\mathrm{KL}}(q\Vert p).
\end{aligned}
$$

第一项求和为零，因为两排概率的和都是 1。现在假设要稍微改动 A 的原始分数，也就是 softmax 前的 logit。除了 $k_3$ 里的概率会变，外面的 $q_i/o_i$ 也会跟着变。如果程序先把比值抄成三个常数，再对里面的表达式求导，会少算一部分变化。

| 同一个参数点 | 前向值 | 对 A、B、C 三个 logit 的梯度 |
| --- | ---: | --- |
| 直接算完整 KL | 0.186098 | 0.101410，−0.263774，0.162364 |
| 把外层比值固定 | 0.186098 | 0.100000，−0.300000，0.200000 |
| 让比值跟着变 | 0.186098 | 0.101410，−0.263774，0.162364 |

可以用文末程序给一个分数各加、减十万分之一，用两次结果之差除以步长的两倍，自己检查这张表。这种近似求导叫中心差分。[原文式（5）至（7）](https://arxiv.org/pdf/2512.02556v1#page=7)

还有个条件藏在第一句里。我们一直固定题干。若答案要写两步，第一步走到哪个前缀也受旧策略影响。比如旧策略第一步有 70% 的机会走 A，当前策略只有 40%。只改第二步各动作的权重，仍会在 70% 的旧路径上遇到前缀 A。想求完整回答的 KL，需要连第一步走到这里的机会一起算。可以回到[第十一编的两步树](../course/11-reinforcement/controlling-policy-changes)逐条列出路径。

### 式（9）为什么留下长一点的错误回答？ {#sequence-mask}

用四条回答 A、AC、AA、CC，奖励分别为 0、0、1、1。这里假设每一步都用上面相同的三排概率。按第 7 页写明的算法，每项奖励减去组均值 0.5，得到两项 −0.5、两项 +0.5。这是本例的优势值。想比较再除以组内标准差的做法，可以回到 [GRPO 的分母](../course/11-reinforcement/group-relative-objectives)。

把式（9）的阈值暂设为 0.2。沿一条回答，把每个动作的 $\log(o_i/q_i)$ 加起来，再除以这条回答的长度。只有优势为负，并且结果严格大于阈值，才把式（8）里那条回答的策略项遮掉。

| 回答 | 优势 | 平均对数比 | 策略项 |
| --- | ---: | ---: | --- |
| A | −0.5 | 0.9163 | 遮掉 |
| AC | −0.5 | 0.1116 | 保留 |
| AA | +0.5 | 0.9163 | 保留 |
| CC | +0.5 | −0.6931 | 保留 |

AC 的第二项是 $\log(0.25/0.50)$，约 −0.6931，它把第一项的 0.9163 拉低了。如果换成 AA，平均值依然很高，但优势为正。回看式（8）里掩码 $M$ 与减号的相对位置，即使 A 的策略项被遮掉，后面仍有 KL 惩罚。论文还讲到重用采样时的专家路径、重用截断词表时的候选范围，分别影响哪些专家参与计算和哪些动作可以被采到。[式（8）、（9）与两项保留策略](https://arxiv.org/pdf/2512.02556v1#page=8)

## 工具返回算新一轮吗？ {#tool-turn}

你问书店助手“这套书上下册还有货吗？”它先查上册，再查下册，最后给出回答。图 4 画出了同一问题里的连续操作。把助手消息的 `reasoning_content` 字段暂时写成编号，就可以跟踪哪些内容会传到下一步。这里用的是纸面标记，查库存的结果也是预先写好的。

| 刚加入对话的内容 | 编码后还在的标记 | 还在的工具结果 |
| --- | --- | --- |
| 上册查询结果 | 1 | 上册 |
| 下册查询结果 | 1、2 | 上册、下册 |
| 助手最终回答 | 1、2、3 | 上册、下册 |
| 用户追问“可以预订吗？” | 无 | 上册、下册 |

固定版本的编码器在 `thinking` 模式下启用 `drop_thinking`。追加 `tool` 消息时，它仍然能找到上一条用户问题。这一轮刚生成的标记会留下。等新的 `user` 消息进来，前一轮的标记才从送给模型的文本里消失，两次调用、结果与最终回答都还在。原始消息列表也仍然完好。[图 4](https://arxiv.org/pdf/2512.02556v1#page=9) · [编码器的轮次判断](https://huggingface.co/deepseek-ai/DeepSeek-V3.2/blob/a7e62ac04ecb2c0a54d736dc46601c5606cf10a6/encoding/encoding_dsv32.py#L132)

把上册的库存结果改用 `user` 角色送回，文字明明相同，标记 1 却提前消失了。要排查工具接入前后行为为什么变了，可以先检查框架究竟把结果放在哪种消息里。[第十五编的任务状态](../course/15-applications/task-state-and-memory)还会追问，进程退出后，哪些事实应该由应用单独保存。

### 表 1 里的 4,417 个任务从哪里来

上面的书店只需两次查询。换成报告第 12 页的旅行任务，住宿价格会改变餐馆与门票的约束，还得检查地点是否属于当天所在城市。列出一个满足所有条件的行程很费力，给定一张行程单后逐项验算却容易得多。

作者为通用智能体合成环境、工具、任务和验证函数。先用工具求出一个解，再用验证函数检查，逐步增加难度。筛选后有 1,827 个环境、4,417 个任务。第 10 页表 1 另有 50,275 个搜索任务，搜索工具是真实的，问题可以合成。看见“真实环境”时，还要单独读提示来源那一列。[表 1 与第 11–12 页例子](https://arxiv.org/pdf/2512.02556v1#page=10)

## 图 1 的二月赛该抄哪个数？ {#which-contest}

先在首页图例里找到斜纹的 DeepSeek-V3.2-Thinking，再看 HMMT 2025。图注写二月赛，柱子上印着 90.2。翻到后面，表格给出了两个月份。

| 原文位置 | 标注的场次 | Thinking | Speciale |
| --- | --- | ---: | ---: |
| 图 1 | 图注写二月 | 90.2 | 99.2 |
| 表 3 | 二月 | 92.5 | 99.2 |
| 表 3 | 十一月 | 90.2 | 94.4 |

第 13 页表 2 的 Thinking 列同样是二月 92.5、十一月 90.2。若整组柱子都读成十一月，Speciale 又对不上。写读书笔记时，可以明确写“按表 2 与表 3 的二月行，Thinking 为 92.5”，再附上图注冲突。仅凭已发布的图表，无法判定作者原本想修改哪一处。[图 1](https://arxiv.org/pdf/2512.02556v1#page=1) · [表 2](https://arxiv.org/pdf/2512.02556v1#page=13) · [表 3](https://arxiv.org/pdf/2512.02556v1#page=15) · [发布卡原图](https://huggingface.co/deepseek-ai/DeepSeek-V3.2/blob/a7e62ac04ecb2c0a54d736dc46601c5606cf10a6/assets/benchmark.png)

表 3 还给了输出长度。二月那一行，常规推理版和 Speciale 分别列 19k 和 27k。再读第 6 页，Speciale 的强化学习集中在推理数据上，还减轻了长度惩罚。用这两列做差，不能单独量出“多写八千个词元”的效果。

再试一次。报告提到 Terminal Bench 2.0 的 46.4、37.1、39.3，想比较同一框架下开关思考模式的结果，哪两个数可以配对？

<details><summary>翻到第 22 页表 9 核对</summary>

Claude Code 框架下，思考模式为 46.4，非思考模式为 37.1，相差 9.3 个百分点。39.3 来自 Terminus 框架下的非思考模式。用 46.4 减去 39.3，同时换了框架和模式。第 14 页还解释了消息角色如何影响这组实验。[第 14 页](https://arxiv.org/pdf/2512.02556v1#page=14) · [附录 C 表 9](https://arxiv.org/pdf/2512.02556v1#page=22)

</details>

## 把三次检查带回自己的电脑 {#reader-run}

[下载位置、梯度与消息实验包](/labs/dsa-reader/dsa-reader.zip)。解压后打开能同时看到 `labs` 和 `research` 的文件夹，在这里[打开终端](../course/02-computer-python/files-paths-terminal)。下面使用 Python 3.10 或更新版本的标准库。前两组可以离线运行，普通 CPU 即可。

先复算第一行和最后一行。

```bash
python labs/14-deepseek-mechanisms/dsa_positions.py --position 0 --budget 2
python labs/14-deepseek-mechanisms/dsa_positions.py --position 0 --budget 2 --decode
python labs/14-deepseek-mechanisms/dsa_positions.py --position 3 --budget 2
```

在 `slots` 里找 `[0, null]`、`[0]` 和 `[0, 2]`。`null` 是实验程序对被遮掉的槽的标记。两行 `weights` 都按原来的四个位置排列，方便逐格对照。

再看三个梯度，第二次把阈值改为 0.1。

```bash
python labs/14-deepseek-mechanisms/policy_ratio.py
python labs/14-deepseek-mechanisms/policy_ratio.py --threshold 0.1
```

`exact`、`equation_7`、`detached` 分别对应完整 KL、保留外层导数和固定外层比值。`masks` 里只有 AC 从 1 变成 0。阈值只控制序列筛选，改它不会改变上面三项梯度。

最后运行消息模板。首次要联网，程序从固定发布版本取回编码器、测试文件及一对输入输出，校验后执行其中的 Python 编码器。下次直接校验本地缓存。这个步骤只做文本编码与解析，不需要服务密钥。

```bash
python -I -S -B -X utf8 research/reading/dsa-messages-20261211.py
```

先看 `matches_stripped_fixture` 是否为 `True`，它表示 13 条样例消息编码后与去掉首尾空白的预期文件相符。再看 `turns` 的四行，最后一行的 `markers` 应为空，`results` 仍有 1 和 2。把这个结果和图 4 最右边的一列对起来，就能指出新问题到来时究竟删去了什么。
