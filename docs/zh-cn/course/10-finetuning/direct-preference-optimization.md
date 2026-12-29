---
id: course-direct-preference-optimization
title: 不单独训练奖励模型：DPO 怎样直接学习偏好
description: 从三个候选回答推导KL约束、最优策略和DPO损失，再把回答logp、标签掩码与四对偏好接到840参数小解码器，完成一次可逐参数复核的真实更新。
kind: course
part: 第十编 · 微调与后训练
order: 1007
prerequisites:
  - id: course-preferences-reward-models
    title: 两个回答哪个好：偏好数据与奖励模型
    link: /zh-cn/course/10-finetuning/preferences-and-reward-models
  - id: course-next-token-objective
    title: 下一个 token 到底是哪一个：输入、标签与损失掩码
    link: /zh-cn/course/05-text-language/next-token-objective
  - id: course-decoder-block
    title: 把模块接起来：一个完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
related:
  - course-loss-input-contracts
  - course-torch-autograd
goals:
  - 从有限候选分布推导KL约束后的最优策略和配分函数
  - 说明同提示的奖励常数怎样抵消，以及DPO重参数化依赖的条件
  - 把完整回答的token对数概率和标签移位接到逐对偏好损失
  - 核对一次真实更新、冻结reference、不等微批和保存身份
  - 区分相对概率比、绝对回答概率、长度平均及偏好标签的局限
code: labs/55-dpo/dpo.py
sources:
  - title: Direct Preference Optimization 原始论文
    url: https://arxiv.org/abs/2305.18290v3
    version: v3，2024-07-29；全文27页与全部图表已读，重点§3–5、附录A/B和评审实验
  - title: 官方DPO损失与训练器
    url: https://github.com/eric-mitchell/direct-preference-optimization/blob/f8b8c0f49dc92a430bae41585f9d467d3618fe2f/trainers.py
    version: 固定f8b8c0f；45–115、210–270行的loss、序列求和和pair平均；全文545行已读
  - title: 官方偏好样本与标签构造
    url: https://github.com/eric-mitchell/direct-preference-optimization/blob/f8b8c0f49dc92a430bae41585f9d467d3618fe2f/preference_datasets.py
    version: 固定f8b8c0f；214–277行tokenize/EOS/截断与标签；全文386行已读
---

<script setup>
import PreferenceWeights from '../../../.vitepress/theme/components/PreferenceWeights.vue'
</script>

# 不单独训练奖励模型：DPO 怎样直接学习偏好

学习助手收到“解释一下”的请求，给出两个回答：

> 回答一：先给例子，再练习。
>
> 回答二：好。

假设我们这次更喜欢回答一。上一章的办法是给回答打一个标量分数，让回答一的分数高于回答二；接下来还要想办法用这个奖励改变语言模型。

这章走另一条计算路线。语言模型本来就能算出这两个回答的生成概率。如果把奖励差改写成这些概率的函数，能不能直接利用偏好标签更新语言模型？**直接偏好优化**，即 Direct Preference Optimization（DPO），就是从这个问题出发。

先在三个候选上把推导算明白，再让一个840参数的小因果模型真正更新一次。它使用作者写定的短语和偏好，不会因为做完一步就变成会教学的助手；小模型的作用，是让每个概率和梯度都能检查。

解压[第十编 CPU 实验包](/labs/finetuning-experiments/finetuning-experiments.zip)后从包含 `labs` 的目录运行 Lab55，可以直接核对一次更新前后每个回答的分数。

## 先限制一下：不能为了奖励随便改变回答分布

用 $x$ 表示提示，$y$ 表示一个**完整回答**。$\pi(y\mid x)$ 是当前模型生成它的概率，$q(y\mid x)$ 是固定参考模型的概率。这里的“策略”就是这个生成回答的概率分布，没有额外神秘的部件。

假如已有奖励 $r(x,y)$，只最大化平均奖励，模型可能把概率集中到少数钻空子的回答上。一个常见办法是在奖励之外，加入偏离参考模型的代价：

$$
\begin{aligned}
J(\pi\mid x)
&=\sum_y\pi(y\mid x)r(x,y)\\
&\quad-\beta D_{\mathrm{KL}}\!\left(
\pi(\cdot\mid x)\,\|\,q(\cdot\mid x)
\right).
\end{aligned}
$$

其中 $\beta>0$ 控制这项代价的强度。KL散度在这里定义为：

$$
D_{\mathrm{KL}}(\pi\|q)
=\sum_y\pi(y)\log\frac{\pi(y)}{q(y)}.
$$

它比较整个分布，而不是只比较最终挑出的那个回答。它非负，两个分布相同时为0；一般不对称，所以 $D_{\mathrm{KL}}(\pi\|q)$ 和 $D_{\mathrm{KL}}(q\|\pi)$ 不能互换。上面为了看清一个提示的计算，省略了训练时对不同提示的平均。

先把世界缩成三个候选：A“好。”、B“给例子。”、C“先给例子再练习。”。只允许这三个完整回答时，假设：

$$
\begin{aligned}
q&=(1/2,\;1/4,\;1/4),\\
\beta&=1/2,\\
r&=\beta(\log1,\;\log2,\;\log4).
\end{aligned}
$$

奖励约为 $0,0.34657,0.69315$，因此 C 最高。这是一个封闭的手算概率空间；之后的小语言模型能产生更多序列，不能把那三个回答的概率加起来重新归一化，就冒充语言模型的全部回答分布。

## 最优分布为什么是“参考概率乘一个奖励因子”

对固定 $r,q,\beta$，先定义：

$$
\begin{aligned}
Z(x)&=\sum_yq(y\mid x)e^{r(x,y)/\beta},\\
\pi^*(y\mid x)
&=\frac{q(y\mid x)e^{r(x,y)/\beta}}{Z(x)}.
\end{aligned}
$$

$Z$ 把乘过奖励因子的数除到总和为1，通常叫**配分函数**。它依赖当前提示、奖励和参考分布。

为什么这个 $\pi^*$ 是刚才目标的最优解？下面暂时省略 $x$，直接展开：

$$
\begin{aligned}
J(\pi)
&=\sum_y\pi(y)r(y)
\\
&\quad-\beta\sum_y\pi(y)\log\frac{\pi(y)}{q(y)}\\
&=\beta\sum_y\pi(y)
\log\frac{q(y)e^{r(y)/\beta}}{\pi(y)}\\
&=\beta\sum_y\pi(y)
\log\frac{Z\pi^*(y)}{\pi(y)}\\
&=\beta\log Z-\beta D_{\mathrm{KL}}(\pi\|\pi^*).
\end{aligned}
$$

第一项对待优化的 $\pi$ 是常数，第二项扣掉一个非负数。因此 $\pi=\pi^*$ 时达到最大值。KL 非负也可以从对数的凹性看出来。只在 $\pi(y)>0$ 的位置取 $\log(\pi^*(y)/\pi(y))$，按 $\pi$ 加权平均。结果不超过先平均再取对数得到的 $\log\sum_{y:\,\pi(y)>0}\pi^*(y)$。这个和至多为 1，所以结果至多为 0。取负号便得到 KL 不小于 0。若 $\pi$ 把一些候选的概率设成零，这一步仍然成立。

代入三个候选：

$$
\begin{aligned}
e^{r/\beta}&=(1,2,4),\\
q\odot e^{r/\beta}&=(1/2,1/2,1),\\
Z&=2,\\
\pi^*&=(1/4,1/4,1/2).
\end{aligned}
$$

$\odot$ 表示对应位置相乘。A 的概率从1/2降到1/4，C 从1/4升到1/2，B 仍为1/4。净转移的概率是1/4。

下面的代码不用模型和训练库，可以单独运行：

```python
import math

q = [0.5, 0.25, 0.25]
beta = 0.5
reward = [beta * math.log(n) for n in [1, 2, 4]]
unnormalized = [p * math.exp(r / beta) for p, r in zip(q, reward)]
z = math.fsum(unnormalized)
policy = [value / z for value in unnormalized]

def kl(p, reference):
    # 这里 p 是概率分布，reference 每一项都大于零。
    return math.fsum(a * math.log(a / b)
                     for a, b in zip(p, reference) if a > 0)

def objective(p):
    return math.fsum(a * r for a, r in zip(p, reward)) - beta * kl(p, q)

print("Z:", z)
print("最优分布:", policy)
print("参考分布的目标:", round(objective(q), 8))
print("最优分布的目标:", round(objective(policy), 8))
print("只选 C 的目标:", round(objective([0., 0., 1.]), 8))
```

输出 $Z=2$，最优分布为 `[0.25, 0.25, 0.5]`；两个目标值约为0.25993019和0.34657359。

把全部概率都给最高奖励的 C，目标反而是 0。C 的奖励为 $\tfrac12\log4$，偏离参考分布的代价也正好是 $\tfrac12\log4$。代码只跳过当前策略中概率为零的项，因为 $a\log(a/b)$ 在固定 $b>0$、$a$ 趋近零时的极限是零。若分母为零，不能照这样跳过。

这段推导有条件。这里候选有限、奖励有限、$q$ 全正、$\beta>0$，因此 $0<Z<\infty$。如果 $q(y)=0$，在该回答上放正概率通常会带来无穷KL，$\log(\pi/q)$也不能直接计算。无限回答空间还需要保证可归一化，不能只说“参考概率都大于0”就忽略 $Z$ 是否有限。另外，这里优化的是不受参数形式限制的分布；有限神经网络不保证能表达或训练到这个精确最优解。[原论文§4、附录A.1/A.6](https://arxiv.org/abs/2305.18290v3)

## 把奖励反过来写，配分函数就能从比较里消失

对最优分布取对数并整理：

$$
r(x,y)=\beta\log\frac{\pi^*(y\mid x)}{q(y\mid x)}
+\beta\log Z(x).
$$

上一章的Bradley–Terry假设把“更喜欢 chosen”写成奖励差的sigmoid。用 $y_w$ 表示被选中的回答，$y_l$ 表示另一个回答：

$$
\begin{gathered}
P(y_w\succ y_l\mid x)\\
=\sigma\big(r(x,y_w)-r(x,y_l)\big).
\end{gathered}
$$

两个回答属于**同一个提示**，所以各自的 $\beta\log Z(x)$ 相减后消失，剩下：

$$
\begin{aligned}
m_\theta
&=\beta\left[
\log\frac{\pi_\theta(y_w\mid x)}{q(y_w\mid x)}
\right.\\
&\qquad\left.-\log\frac{\pi_\theta(y_l\mid x)}{q(y_l\mid x)}
\right],\\
\ell_\theta&=-\log\sigma(m_\theta).
\end{aligned}
$$

$m_\theta$ 是这对比较的margin，可以理解成“相对于参考模型，当前模型把概率往 chosen 一侧移动了多少”。训练时对数据中的比较损失求平均，调整 $\theta$。

这里并没有先知道真实奖励、算出 $\pi^*$，再训练语言模型模仿它。DPO用当前策略 $\pi_\theta$ 参数化一个奖励代表：

$$
\widehat r_\theta(x,y)
=\beta\log\frac{\pi_\theta(y\mid x)}{q(y\mid x)},
$$

然后通过偏好标签直接拟合比较概率。这个代表的配分函数为1，因为 $q\exp(\widehat r/\beta)=\pi_\theta$，总和本来就是1。因此不用显式计算所有回答的 $Z$，也不用另建一个reward head。[原论文公式7、§5](https://arxiv.org/abs/2305.18290v3)

但 $\widehat r$ 仍是**隐式奖励**，不是已测得的人类满意度。给同一个提示的所有奖励加同一常数，比较概率不变；偏好数据没有识别那个绝对零点。数据有限、标签有噪、模型有表达限制时，更不能把规范化的数学形式当成“真实人类偏好已经恢复”。

若policy与reference相同，每个log比值都是0，$m=0,\ell=\log2$。这不要求policy本身均匀，也不表示模型没有能力；只是这两个分布尚无相对变化。

## 一个完整回答的概率从哪里来

语言模型一次输出一个token的条件分布。回答含 $L$ 个token时：

$$
\begin{aligned}
\pi(y\mid x)
&=\prod_{t=1}^{L}\pi(y_t\mid x,y_{<t}),\\
s_\theta(x,y)
&=\log\pi(y\mid x)\\
&=\sum_{t=1}^{L}\log\pi(y_t\mid x,y_{<t}).
\end{aligned}
$$

直接连乘很多小数容易下溢，所以实际计算对数之和。这里用偏好数据中给定的回答前缀预测下一个token，和先前训练下一个token的做法相同；不用真的采样出整个回答才能给它评分。

本章使用10个人工片段：

| ID | 片段 | ID | 片段 |
|---:|---|---:|---|
| 0 | PAD | 5 | 先 |
| 1 | BOS | 6 | 练习 |
| 2 | EOS | 7 | 再 |
| 3 | 解释 | 8 | 。 |
| 4 | 给例子 | 9 | 好 |

它是固定的小词表，不是某家模型的真实分词结果。prompt为`[BOS,解释]`，chosen为`[先,给例子,再,练习,。,EOS]`。拼起来正好8个位置：

| 位置 | 输入token | 该位置预测的下一个token | 是否计入回答logp |
|---:|---|---|---|
| 0 | BOS | 解释 | 否 |
| 1 | 解释 | 先 | 是 |
| 2 | 先 | 给例子 | 是 |
| 3 | 给例子 | 再 | 是 |
| 4 | 再 | 练习 | 是 |
| 5 | 练习 | 。 | 是 |
| 6 | 。 | EOS | 是 |
| 7 | EOS | 没有目标 | 否 |

未移位labels可以写成`[-100,-100,5,4,7,6,8,2]`，再将`logits[:, :-1, :]`对齐`labels[:, 1:]`。两个-100表示输入位置上的prompt不作为标签；**prompt最后位置的logits仍负责预测回答第一个token**，不能也把它删掉。

rejected“好。”含EOS共3个token，拼prompt后长5；右边补3个PAD，PAD标签是-100。EOS表示回答结束，PAD只是为了凑齐batch，两者不能混成同一类监督。

下面先用两条全零logits检查这个对齐。它没有跑解码器，只检查回答长度不同、policy/reference相同时，DPO是否仍为 $\log2$：

```python
import torch
from torch.nn import functional as F

labels = torch.tensor([
    [-100, -100, 5, 4, 7, 6, 8, 2],
    [-100, -100, 9, 8, 2, -100, -100, -100],
], dtype=torch.long)
logits = torch.zeros((2, 8, 10), dtype=torch.float64, requires_grad=True)

def response_logps(values, unshifted_labels):
    targets = unshifted_labels[:, 1:]
    valid = targets != -100
    safe_targets = targets.masked_fill(~valid, 0)
    terms = values[:, :-1, :].log_softmax(-1)
    terms = terms.gather(-1, safe_targets.unsqueeze(-1)).squeeze(-1)
    return terms.masked_fill(~valid, 0).sum(-1)

policy_scores = response_logps(logits, labels)
reference_scores = response_logps(torch.zeros_like(logits), labels)
margin = 0.5 * ((policy_scores[0] - policy_scores[1])
                - (reference_scores[0] - reference_scores[1]))
loss = -F.logsigmoid(margin)
loss.backward()
print("回答目标数:", (labels[:, 1:] != -100).sum(-1).tolist())
print("loss:", round(loss.item(), 8))
print("所有样本位置0的梯度总量:", logits.grad[:, 0].abs().sum().item())
```

输出目标数`[6,3]`、loss约0.69314718、所有样本位置0的梯度总量0。完整实验还检查首个回答token和EOS的预测有梯度。

小解码器只有下三角因果mask，没有额外padding attention mask。本例成立，是因为PAD全部在右侧，有效回答位置看不到未来PAD；逐条裁掉PAD再跑，也得到相同的有效输出。左PAD或中间插PAD需要另行处理，不能直接沿用这个结论。

另外，prompt虽然没有直接预测标签，仍作为上下文影响回答，所以prompt的输入Embedding会收到梯度。正式计算中“解释”这一输入行的梯度范数约0.45196。输入PAD行的梯度为0，但输出head的PAD类别梯度范数约0.07725：输出的10类softmax分母仍包含PAD，两块权重也没有绑定。忽略标签不等于从词表分母中删除那个类。

## 回答内求和，比较之间平均

另一种做法是先把每份回答的分数除以它自己的有效长度。[Tülu 3 的式 6 与这四对回答](../../papers/tulu-3#two-response-lengths)可以用同一个实验包复算；先看清本节选用的求和口径。

实验使用四对作者固定的偏好：

| pair | prompt | chosen | rejected |
|---|---|---|---|
| 0 | 解释 | 先给例子再练习。 | 好。 |
| 1 | 解释 | 给例子。 | 练习。 |
| 2 | 解释 | 给例子。 | 好。 |
| 3 | 练习 | 先练习再给例子。 | 好。 |

所有回答加EOS后，8条序列共有30个有效回答token。计算分为两层：

1. 每个回答内部，对有效token的logp求和，得到8个序列分数。
2. 每个pair拿policy的两个分数和reference的两个分数计算损失，四个pair损失最后除4。

这次分母是**4个比较对**。不是30个token，也不是两个prompt。第一个prompt有3对，总权重为3/4；第二个有1对，总权重1/4。上一章也讨论过“每题先平均，再平均题目”的目标，它会赋不同权重；这里明确采用原DPO实现的逐对平均，而不是把两种平均混在一起。[官方实现90–115、210–270行](https://github.com/eric-mitchell/direct-preference-optimization/blob/f8b8c0f49dc92a430bae41585f9d467d3618fe2f/trainers.py)

如果将4对拆成3对和1对的微批，设各自均值为 $L_3,L_1$，整批目标应为：

$$
L=\frac34L_3+\frac14L_1.
$$

分别乘这些权重后反传，中间不更新参数，就得到整批梯度。错误地用 $(L_3+L_1)/2$，会把只有1对的那批权重放大一倍。实际小模型中，正确累计与整批梯度最大差约 $5.6\times10^{-17}$；错误平均导致最大差约0.241。

把第 3 对换到第一微批，让第 1 对单独待在第二微批。直接平分两批，现在第 1 对占总权重的一半，另三对各占六分之一。它既没保留“四对同权”，也没做到“每题同权”。按题平均要跟着问题编号走，不能依赖哪一对恰好落进最后一个小批。

## 梯度为什么带着一个sigmoid权重

对单pair令 $\ell=-\log\sigma(m)$。先求最外层导数：

$$
\frac{d\ell}{dm}=\sigma(m)-1=-\sigma(-m).
$$

再看policy的两个序列分数，reference固定：

$$
\begin{aligned}
\frac{\partial\ell}{\partial s_{\theta,w}}
&=-\beta\sigma(-m),\\
\frac{\partial\ell}{\partial s_{\theta,l}}
&=+\beta\sigma(-m).
\end{aligned}
$$

传回模型参数便是：

$$
\nabla_\theta\ell
=-\beta\sigma(-m)
\left(\nabla_\theta s_{\theta,w}
-\nabla_\theta s_{\theta,l}\right).
$$

margin已经很大时，$\sigma(-m)$较小；比较仍然反着时，权重较大。最后还要按4个pair平均。同一候选在多个pair中出现，传到共享参数的贡献会相加。

进一步看某个有效token位置：若softmax概率向量为 $p$、目标类别为 $a$，序列logp对该行logits的导数是 $\mathrm{onehot}(a)-p$。因此，只要将上面的chosen/rejected系数乘进去，再除pair数，就能独立算出每个logit的梯度。loss mask之外的logit行没有直接损失梯度；网络仍会把有效行的梯度沿因果上下文传回prompt。

正式小模型第0对在更新前给出：

$$
\begin{aligned}
s_{\theta,w}&\approx-14.00019049,\\
s_{\theta,l}&\approx-6.34996449,\\
s_{q,w}&\approx-13.92481317,\\
s_{q,l}&\approx-6.36501401.
\end{aligned}
$$

取 $\beta=.5$，得到 $m\approx-0.04521342$，单pair损失约0.71600940。chosen分数的单pair导数约 $-0.25565071$；放入四对平均后约 $-0.06391268$。

```python
import math

policy_chosen = -14.000190492274374
policy_rejected = -6.349964490883141
reference_chosen = -13.924813174648419
reference_rejected = -6.365014012800607
beta = 0.5
margin = beta * ((policy_chosen - policy_rejected)
                 - (reference_chosen - reference_rejected))
loss = max(-margin, 0) + math.log1p(math.exp(-abs(margin)))
chosen_derivative = -beta / (1 + math.exp(margin))
print(round(margin, 8), round(loss, 8))
print("四对平均后的chosen系数:", round(chosen_derivative / 4, 8))
```

复核梯度要选非零margin。DPO v3的p17附录A.4有与正文不一致的符号和权重；本章采用公式7、正文p5和代码一致的表达，并用中心差分核对。如果只检查 $m=0$，$\sigma(m)=\sigma(-m)=1/2$，恰好发现不了权重反号的问题。

## 让840个参数真正更新一次

模型复用[完整微型解码器](../06-transformer/decoder-block)：词表10、窗口8、宽度8、2个头、FFN宽度16、1层，使用LayerNorm、GELU和可学习绝对位置。输出head与输入Embedding不绑定。参数分别为：

| 部分 | 参数数 |
|---|---:|
| 输入Embedding、位置Embedding | 80 + 64 |
| QKV/O投影及bias | 288 |
| FFN两层及bias | 280 |
| 两个块内LayerNorm | 32 |
| 最终LayerNorm、输出head | 16 + 80 |
| 合计 | 840 |

先用seed5501初始化，再深拷贝成彼此独立的policy/reference。它们相同时loss是 $\log2$；随后仅对policy的输出head加入预先规定的小扰动，模拟策略已经偏离reference的状态，避免全零margin掩盖错误。这是诊断设置，不是已完成的SFT。

正式更新是CPU float64、SGD学习率0.05、无momentum、无weight decay、无裁剪，恰好一步。完整命令从仓库根运行：

```powershell
.venv/Scripts/python.exe -X utf8 labs/55-dpo/dpo.py --output labs/55-dpo/outputs/my-dpo
.venv/Scripts/python.exe -X utf8 labs/55-dpo/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/55-dpo/verify_saved.py labs/55-dpo/outputs/my-dpo/report.json
```

输出目录必须新建。依赖安装和macOS/Linux的解释器路径见实验README；不需要下载语言模型。源码中一次更新的关键顺序仍是：清梯度，算policy/reference的回答分数，反传DPO loss，最后调用SGD更新。reference前向不建梯度图，reference参数不进入optimizer；`eval()`本身不负责冻结参数。

实际结果如下。这张表的margin以每个pair各自的reference为基准：

| pair | 更新前margin | 更新后margin |
|---:|---:|---:|
| 0 | −0.04521342 | 0.78009188 |
| 1 | −0.01006552 | 0.03132335 |
| 2 | −0.04508636 | 0.39147912 |
| 3 | 0.07016491 | 0.82807708 |

四对平均损失从0.69720661降到0.48346173。reference权重指纹保持相同，全部reference梯度仍为空。这是在固定四对数据上的真实计算，没有验证集、测试集或泛化成绩。

第0对更新后，chosen/rejected原始logp仍约为−13.04447/−7.04485。chosen的原始概率依旧小得多；它比reference原本的相对位置改善了，所以margin为正。长短回答的完整概率不同，不能只看margin就声称chosen一定成了最可能回答。

### 哪一对的分差变了方向？ {#dpo-weights}

先选第 1 对。提示是“解释”，两个回答是“给例子。”和“练习。”。记下更新前的分差，再把“每对同权”改成“每题同权”。这里两次都从同一个第 0 步开始，各做一次更新。

<PreferenceWeights dpo />

第 1 对的初始分差约为 −0.010066。四对同权更新后变成 0.031323，按题同权更新后变成 −0.037838。两次各自的总损失都下降了，第二种更新却让这一对的偏好损失从约 0.698193 升到 0.712245。四对回答共用一套网络参数。改变第 3 对的权重，前面几对的分数也可能跟着变。

“每对同权”重现了 Lab55 原报告。“每题同权”是用相同参考模型、学习率和输入另算的一步。两种设置给各对的权重不同，不能按两行总损失的大小挑选模型。分差的正负描述相对于参考模型的概率比变化，和两个回答原始概率的排序仍要分开看。

实验用标准库重新实现了整个小模型的标量前向，并逐一扰动全部840个policy参数，和autograd梯度比较；另对640个输出logit核对解析梯度。这里的640来自 $8\times8\times10$，不是模型参数数。第一次差分步长为 $10^{-5}$，最大误差约 $8.7\times10^{-10}$；另一验证器用 $2\times10^{-5}$ 复算全部参数，最大误差约 $3.6\times10^{-9}$，低于预定容差。详细值、最差坐标与耗时均保存在报告，没有只抽几条方向代替全参数检查。

资源也要分清范围：float64两份840参数权重共13,440字节，policy梯度6,720字节；无momentum的SGD没有动量张量。它们合计20,160字节，只是这些张量的存储，不是Python/PyTorch进程总内存。更大的真实模型还要存激活、梯度、优化器状态等；不能按这个数字宣称大模型DPO同样便宜。

## 三个容易被“直觉”带偏的地方

### chosen的绝对概率可以下降

DPO看的是相对于reference的chosen/rejected概率比。只要rejected下降得更快，chosen也可以下降而loss变好。

取一个独立的三候选标量模型，其logits为 $(-\theta,-3\theta,0)$，reference均匀，$\beta=1$，chosen/rejected为前两项。它们的log odds恰为 $2\theta$。定义 $\operatorname{softplus}(z)=\log(1+e^z)$，则 $\operatorname{softplus}(-2\theta)=-\log\sigma(2\theta)$，所以：

$$
\begin{aligned}
\ell(\theta)&=\operatorname{softplus}(-2\theta),\\
\ell'(\theta)&=-2\sigma(-2\theta).
\end{aligned}
$$

从 $\theta=1$ 以学习率0.5更新一次，$\theta$约为1.11920292。chosen概率由0.25950降为0.23986，rejected由0.03512降为0.02558，loss由0.12693降为0.10132。第三个候选的概率增加了。这个反例确实沿该损失的梯度更新，但它是单独的标量模型，不是前面840参数模型的另一组成绩。

这也说明，未出现在某个pair中的回答并非完全不会变：softmax归一化和共享参数会连接它们。有限离线偏好对没有覆盖所有可能回答。

### 长度平均会改变目标

有人看到长回答的完整概率较小，就把各回答logp除以长度。这样得到的是另一个分数，不再是原来的序列对数概率。

看一棵有效的小前缀树：chosen三个token（最后为确定EOS）在policy中的概率为 $(.4,.9,1)$，在reference中为 $(.2,.5,1)$；rejected两个token为 $(.3,1)$ 和 $(.1,1)$。两个互斥首token的概率可以分别为.4/.3，余下.3分给其他分支，因此这个例子没有违反概率总和。

chosen相对reference的log比为 $\log3.6$，rejected为 $\log3$。求和评分的差为：

$$
\log3.6-\log3\approx+0.18232.
$$

若分别除长度，则变成：

$$
\frac{\log3.6}{3}-\frac{\log3}{2}
\approx-0.12233.
$$

方向反了。长度处理值得研究，但要明确自己修改了目标与证据条件，不能只把它称为无关紧要的数值整理。

### β很小不等于去掉reference

固定当前policy/reference的logp时，$m=\beta h$。当 $\beta\to0$，loss趋于 $\log2$，参数梯度也因前面的 $\beta$ 而趋零。正式诊断状态中，β从0.5降到 $10^{-8}$，梯度范数从约2.34187降到 $4.69\times10^{-8}$。

`reference_free`则是显式把reference的log odds从margin中移除；这是另外一个目标，并非把β改得很小。同样也不能把有限候选上的均匀reference，直接搬成“无限回答全集上的均匀分布”。

在前面的固定奖励KL目标中，β大意味着偏离代价更重；在这里固定参数计算一次DPO梯度时，β还参与margin和链式系数。**比较重新优化后的最优分布，和比较同一参数点的一次梯度，是两个不同问题。**

## 保存、评估与证据边界

实验保存 `step0.pt`、`step1.pt` 和JSON报告。step0是诊断扰动之后、更新之前；step1是一次SGD之后。重建对象时加载policy/reference及optimizer，并检查词表顺序、数据/标签、β、源码、精度和版本身份。只检查“词表仍有10个词”不够：交换两个ID的含义会改变整个任务。

实际从磁盘step0重建后执行到step1，得到相同的全部policy/reference/optimizer状态；从step1恢复到目标step1则不再更新第二次。此流程没有Dropout、采样或异步数据加载，只承诺这次确定性一步。真实训练中如果加入生成、随机批次或多卡，还要恢复相应RNG和数据位置，不能因为这个小例子一致就省略它们。

DPO原论文的实验也有各自范围。例如，摘要任务使用固定GPT-4评审提示和人工比较；改变“是否强调简洁”的提示会改变胜率和一致率。HH对话实验用Best-of-128作为PPO的近似参照，并不是所有方法都在同一个模型、同一预算下重新训练；附录还展示了评审模型把错误算术回答选为更好的案例。[原论文§6、表2、附录C/D](https://arxiv.org/abs/2305.18290v3)

因此，隐式reward的pair正确率、生成回答的事实正确率、人类是否喜欢、以及部署时的任务效果，需要分别评估。离线loss下降只是其中一个可检查的训练现象。

## 练习

### 1. 手算受KL约束的最优分布

取 $q=(1/2,1/4,1/4)$、$\beta=1/2$、$r=\beta\log(1,2,4)$。求 $Z,\pi^*$；再算把policy仍设为q时，离最优目标差多少。

<details>
<summary>展开解答</summary>

未归一化质量为 $(1/2,1/2,1)$，所以 $Z=2$、$\pi^*=(1/4,1/4,1/2)$。

$$
\begin{aligned}
D_{\mathrm{KL}}(q\|\pi^*)
&=\tfrac12\log2+\tfrac14\log1\\
&\quad+\tfrac14\log(1/2)\\
&=\tfrac14\log2.
\end{aligned}
$$

目标差为 $\beta D_{\mathrm{KL}}(q\|\pi^*)=\tfrac18\log2\approx0.08664340$。它是目标函数的差，不是两个回答的偏好概率之差。
</details>

### 2. 加常数和改β分别改变什么

对当前提示的三个奖励都加7，最优policy和BT比较概率会变吗？再考虑保持原奖励不变、只改β，与加常数是否相同？

<details>
<summary>展开解答</summary>

加7让每项未归一化质量都乘 $e^{7/\beta}$，Z也乘同一数，因此policy不变。两个奖励相减时7抵消，BT概率也不变。绝对奖励零点无法由这些pair识别。

改变β会改变不同奖励之间的指数比例，通常改变最优policy；它不是平移。对固定policy参数再计算DPO梯度时，β还影响margin与前置系数，不能把两个操作混同。
</details>

### 3. 首个回答token是谁预测的

输入是`[BOS,解释,先,给例子,再,练习,。,EOS]`。labels前两项为-100。为什么“先”仍有损失？四对数据一共30个回答token，DPO最后应除几？

<details>
<summary>展开解答</summary>

labels向右取`[:,1:]`，logits取`[:,:-1,:]`，所以输入位置1“解释”的logits对齐labels位置2“先”。只有预测prompt自身的那一行被忽略，首个回答token不能漏掉。

每个回答的有效token logp先求和；四对损失最后除4。30是进入8条序列分数的有效目标总数，不能替代pair分母。EOS是有效回答目标，PAD不是。
</details>

### 4. 非零margin下核对梯度

取 $\beta=.5,m=-0.04521342$。单pair对chosen序列logp的导数约是多少？加入四对平均后呢？为什么用m=0检查可能发现不了错写的权重？

<details>
<summary>展开解答</summary>

导数为 $-\beta\sigma(-m)$，约−0.25565071；四对平均后约−0.06391268。rejected系数符号相反。还须乘每个序列logp对模型参数的梯度，不能直接将这个系数当作某个权重的更新量。

m=0时 $\sigma(m)$ 与 $\sigma(-m)$ 都是1/2，把它们误换仍给同一数。非零margin及中心差分才能区分这一错误。
</details>

### 5. 三对加一对怎样累计

第一微批有3对、第二微批有1对，各自返回平均损失。应如何反传？如果换成“每个prompt先平均再平均prompt”，与本章是同一个目标吗？

<details>
<summary>展开解答</summary>

先清梯度，分别对 $\tfrac34L_3$、$\tfrac14L_1$反传，中间不step；两批处理完后更新一次。错误平均两个均值会过度加权小批。

本章恰好是第一个prompt有3对、第二个有1对。若先按prompt平均，则两个prompt总权重各1/2，与本章3/4、1/4不同。两者都是可定义的目标，但不能声称梯度应完全相同。变目标时也要重新说明采样与分母。
</details>

### 6. loss下降能推出什么，恢复又要保留什么

一个更新让chosen概率从.25950降到.23986，rejected从.03512降到.02558。DPO loss为什么仍可能下降？要重放这一章的确定性一步，除了policy权重，还必须核对哪些身份？

<details>
<summary>展开解答</summary>

chosen/rejected比值约从7.389增到9.378；在固定均匀reference下，margin增大，所以loss下降。第三个候选的概率增加了。不能由此推出chosen的绝对概率变大、回答事实更正确或未见任务更好。

恢复需核对reference权重、完整有序词表和ID、四对数据与标签、β和求和/平均规则、模型结构/源码、计算精度/版本、SGD参数以及step计数。step0恢复后执行一次；step1恢复到目标step1不应再执行。这个实验训练过程无随机采样，所以没有训练RNG推进；一旦换成有Dropout或在线生成的流程，必须另存对应状态，不能套用这一省略。
</details>
