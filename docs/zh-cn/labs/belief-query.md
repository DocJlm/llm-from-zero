---
{
  "id": "lab-belief-query",
  "title": "信息查询实验：猜对了，为什么还不算有依据",
  "description": "原创5632题、解析查询、独立世界枚举评分及CPU至多GPU完整设计。",
  "kind": "lab",
  "part": "Seed与推理训练",
  "order": 173,
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "model-seed-adaptive",
      "title": "Seed1.6与1.8专题",
      "link": "/zh-cn/models/seed-adaptive"
    }
  ],
  "related": [
    "model-seed-adaptive",
    "paper-seed-adaptive",
    "model-seed-oss",
    "course-limited-tools",
    "course-writing-research-reports"
  ],
  "sources": [
    {
      "title": "Seed1.6中文技术介绍",
      "url": "https://seed.bytedance.com/zh/blog/seed1-6-%E7%B3%BB%E5%88%97%E6%A8%A1%E5%9E%8B%E6%8A%80%E6%9C%AF%E4%BB%8B%E7%BB%8D",
      "version": "2025-06-25文章；中英正文与不同图表已对照，视为同一作品"
    },
    {
      "title": "Seed1.8模型卡",
      "url": "https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/research/Seed-1.8-Modelcard.pdf",
      "version": "固定SHA79bcbf9c开头版本；48页文字/23页原图已读，模型卡不是完整训练配方"
    },
    {
      "title": "Seed1.8发布说明",
      "url": "https://seed.bytedance.com/en/blog/official-release-of-seed1-8-a-generalized-agentic-model",
      "version": "2025-12-18发布文章正文已读，嵌入图片未另计阅读"
    }
  ],
  "code": "labs/159-belief-query/README.md",
  "hardware": "标准库CPU解析参照已检查；神经/SFT/RL、持久恢复与CPU至多GPU为完整设计"
}
---

# 信息查询实验：猜对了，为什么还不算有依据

## 1. 先分清不会算与不知道

三只盒子的数量是1、2和“0到2”。要求全部数量不超过4。第三只若装0个，总量3，合格；若装2个，总量5，不合格。你可能完全会加法，却还没有决定答案所需的信息。

本实验让每只盒子只取0、1、2，开始给一个闭区间，查询才揭示真实数量。除了总量不超过$T$，还可要求标记盒子的数量不少于$K$。例如标记盒1、3，真实数量为(0,2,1)，总量3符合上限3，但标记数量1不满足下限2，所以整题不合格。

这个原创小世界承接[Seed1.6／1.8专题](/zh-cn/models/seed-adaptive)中的计算与信息分工，也能用于检查工具代理的完成证据。它不使用Seed权重或原评测题；这里能枚举全部可能世界，因此可以把评分规则讲清并独立复查。

## 2. 答案真值正确，还要问观察是否充分

独立评分器先逐一列出与当前区间相容的世界。若每个世界都合格，PASS有依据；若每个都不合格，FAIL有依据；若两种都有，肯定答案仍是猜测。可以在[可能世界交互](/zh-cn/papers/seed-adaptive#belief-workbench)中先不查询，再查询一盒，看相反的世界怎样被排除。

策略端另有一个更快的判定。令所有盒子的下界和为$L$、上界和为$U$，标记部分为$L_M,U_M$。全部世界合格的充分必要条件是：

$$
U\le T\quad\text{且}\quad L_M\ge K.
$$

判断是否至少存在一个合格世界，可以先把所有盒子放在下界。标记数量若不足，至少再增加$\max(0,K-L_M)$；增加量既不能超过标记容量，也不能让总量超限。因此存在合格世界恰好要求：

$$
U_M\ge K\quad\text{且}\quad L+\max(0,K-L_M)\le T.
$$

这一步用到了“每个盒子允许连续整数区间”。若改成只能取0或2，不能照搬这个公式。评分器没有调用策略的界限函数，而是显式枚举世界；两套实现避免把同一错误同时当生成规则与验收规则。

查询参照minimax也不读取隐藏世界。它对每个可查盒子的所有返回值分别求后续深度，先取最坏，再挑最好的查询：

$$
V(S)=1+\min_i\max_{v\in I_i}V(S_{i\leftarrow v}),
\qquad V(S)=0\ \text{若已有证明}.
$$

它优化的是最坏查询次数；没有世界先验时，这不等于平均次数最优。平局取最小行索引，不利用真实值打破平局。

## 3. 数据怎样分，策略能看到什么

完整数据为训练4096、验证512、测试512、长度外推256、组合外推256，共5632题。常规有3–5盒；长度外推为6盒；组合外推至少三盒初始区间是[0,2]，其他常规题排除此模式。每个划分的真值正负各半，四分之一题目起初已有证明；这是一组有配额的合成数据，不代表真实请求频率。

生成器先枚举2,748,473个规范结构与门槛组合，再按固定hash和seed17取样。内容家族按排序后的“区间＋是否标记”及$T,K$确定，不含名字和行顺序；同一家族不跨划分，但不声称已经去重所有逻辑等价题。每题选一个相容world。长度、初始模糊数和解析证明深度另做分层，不能把两个OOD集合的难度差异全归结为一种能力。

80题诊断是完整数据的32/16/16/8/8原行子集，另有24对干预：同观察反真值8对、只改门槛4对、只改标记4对、置换改名4对、只改预算4对。干预家族不与完整数据重叠。

公开输入保存在`inputs.jsonl`，真实值在`worlds.jsonl`，分层信息在`groups.jsonl`。策略函数只接已见区间、标记、门槛和剩余预算，不接题号、world或家族hash。环境在动作发出后才读取world返回观察；评分器可以读world核真值，这不意味着策略也可以读。

## 4. 查一盒、写一句和被截断，分别怎样收费

一次合法动作是`OPEN I2 EOS`或`ANSWER PASS EOS`，行索引从0开始。FAIL表示不合格，UNKNOWN表示当前不作肯定结论。EOS必须真的到达，缺EOS的半条查询不向环境派发。

带界限模式会先交付`THINK BOUNDS N3 N5 N0 N0 ENDTHINK`，表示当前总量范围3–5、标记范围0–0；这七枚都计思考token，包括开始结束标记。接下来的动作三枚计总输出，不计思考。环境返回的值、策略输入与外部停止事件各有独立来源，不能冒充新生成。

完整但非法、越界或重复的环境尝试也收一次查询费，不返回新的真实值。若查询额度已经为0，控制器在派发前拒绝，单列预算拒绝数；不能把它当免费成功查询。总输出上限先于思考上限检查，被挡下的下一枚编号只留作控制证据，不补EOS或正确答案。

本参照用64个编号记录脚本动作，没有神经模型或logprob。它计的是已经交付的脚本流，不是模型生成成本。未知/重复响应ID让整份提交无效；缺失、UNKNOWN与截断留在原分母。无法确认的成本是空值，已知小计另列，不能用0补齐。

## 5. 固定同一批题，比较不同查询策略

四种参照分别是minimax、逐行查到可证明的ordered、坚持查完全部模糊盒子的all，以及固定回答PASS的guess。all可能在证据已经足够时仍继续查；预算耗尽便输出UNKNOWN。这是它的定义，不是评分器遗漏了已有证据。

完整5632题的minimax在查询上限6、无思考段条件下全部通过独立评分。四类负对照——错误答案、伪造观察或输入、缺终止、篡改条件——各5632条，全部未通过。19个测试方法另核3600个两盒子状态的支持/查询树、81档预算组合以及来源、计费与缺失边界。

<SeedBeliefBudgetLab />

在同一80题上，minimax查询上限0/1/2/3/6分别完成20/38/56/72/80题。上限6时，minimax、ordered、all均完成80题，查询总数分别138、151、226。这个平均成本顺序是该诊断集的结果，不是对任意世界分布的保证。

guess有40题真值碰巧正确，却只有10题初始信息足以支持PASS。八对同观察反真值的无查询猜测也是8/16答对、有依据0/16。预算干预的一侧是UNKNOWN，没有成对完整二元答案，因此语义变化记为空，不写成“没有变化”。

## 6. 下载后怎样独立复查

下载[实验源码和数据包](/labs/159-belief-query/belief-query-reference-v2.zip)，解压后在其根目录执行。全部参照只需Python标准库，输出目录要用尚不存在的新名字：

```powershell
python -B verify_package.py
python -B test_belief.py
python -B belief_cli.py reference --inputs data-v1/diagnostic/test/inputs.jsonl --worlds data-v1/diagnostic/test/worlds.jsonl --out run-new
python -B belief_cli.py score --inputs data-v1/diagnostic/test/inputs.jsonl --worlds data-v1/diagnostic/test/worlds.jsonl --responses run-new/responses.jsonl.gz --out score-new.json
```

默认查询上限6、无思考段。比较别的条件时，运行与评分都要明确传入相同的`--strategy`、`--query-budget`、`--thought-mode`和`--thinking-token-budget`；评分不能根据响应自报反推请求。

包内127个成员，其中126个有摘要记录；项目外重新生成35个数据文件逐字相同，80原ID和80改ID的重新运行及评分一致。包包含world供环境和评分使用，策略仍只能拿到公开视图；这不是防恶意代码的安全沙箱。内存Session也不等于持久断点恢复。

可直接核[24条件诊断汇总](/labs/159-belief-query/diagnostic-summary.json)、[成对核查摘要](/labs/159-belief-query/intervention-summary.json)和[数据文件清单](/labs/159-belief-query/data-manifest.json)。完整事件、评分、合同与训练设计都在源码包；来源阅读的边界见[原始资料带读](/zh-cn/papers/seed-adaptive)。

## 7. 把参照接到神经训练与多GPU设计

下一步神经模型可以学习根据公开状态输出动作。完整设计采用64词表、2层、残差64、Q头8/KV头2、每头16、SwiGLU宽128、上下文1024和不绑定的输入输出权重；参数形状算术是99,008，尚不是已经实例化的模型。神经输入字段计划使用保留编号，需要新版本合同，不能把目前的JSON视图说成现成神经编码器。

SFT一半目标直接给动作，一半先给可见界限；环境观察、提示与padding不计预测损失。诊断设计为seed17、12更新、global4/micro1；完整设计为seed17/29/43、各1000更新、global32/micro2、每50步验证。先按验证有依据完成数选点，再以目标token平均loss破平局，不用测试集选模型。数据与每一步目标都不得包含尚未查询的真实值。

可选RL定义“有依据完成奖励，减去生成与查询成本”，比较生成成本系数0和0.002、查询成本0.01。它是原创研究目标，不是AdaCoT配方复现；候选并行时所有候选成本都要保留。完整超参数、采样、PPO与critic设计在包内`TRAINING_DESIGN.md`，没有用虚构训练曲线填补未运行结果。

CPU诊断先核连续12与5+7的参数、优化器、RNG、游标和后续输出；单GPU保持同一合同再核精度、缓存与微批差异。多GPU若默认平均梯度，设各rank有效目标损失和为$L_r$、目标数为$N_r$、卡数为$W$，应使每个rank的反向对应$W L_r/\sum_rN_r$，而不是各自按自己的$N_r$平均。保存各rank状态，不能把异常或较慢任务丢出分母。

恢复还要保存已提交观察链、world身份、剩余预算和模型前缀；未提交工作、KV重建和新生成分别计数。当前静态改ID重算不替代这些检查。完整CPU、单GPU和多GPU训练仍是可执行前需实现并核验的设计；本实验已经给出问题、数据、参照和验收规则，无需付费调用上游模型才能学习这些区别。

## 8. 阅读检查

<details class="check-question"><summary>1. 第三只盒子还可能装0或2，直接答对一次算取得证明吗？</summary>不算。只要相容世界中仍有相反结论，答案真值正确与证据充分就要分开。</details>

<details class="check-question"><summary>2. 标记数量不足时，为什么总量至少增加max(0,K−L_M)？</summary>从所有下界出发，标记部分至少补足这个缺口；连续整数区间还需有足够容量，并且补完不能超过总量上限。</details>

<details class="check-question"><summary>3. 重复查询同一盒子能免费重试吗？</summary>不能。进入环境的完整重复尝试仍收费，但不返回新值；没有额度而被派发前拒绝的请求另记拒绝次数。</details>

<details class="check-question"><summary>4. 猜测真值40/80为什么有依据只10/80？</summary>大部分猜中的题仍有相反的相容世界。只有初始已证明合格的10题支持固定PASS。</details>

<details class="check-question"><summary>5. 127成员包能在外部运行，说明神经断点恢复也已完成吗？</summary>不能。它验证标准库参照、数据重建与静态身份迁移，神经状态和持久队列恢复另有设计与验收。</details>

<details class="check-question"><summary>6. minimax在这80题查询更少，能说所有分布下平均最优吗？</summary>不能。它保证本规则下最小的最坏查询深度；平均成本还依赖世界分布和实际选择。</details>
