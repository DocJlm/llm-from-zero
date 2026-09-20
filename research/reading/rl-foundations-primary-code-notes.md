# PPO 公式到固定提交源码：有界核查

日期：2026-09-20。源码为 [OpenAI Spinning Up](https://github.com/openai/spinningup/tree/038665d62d569055401d91856abb287263096178)，不是经过确认对应2017全部结果的历史快照。本次阅读范围为页账所列5文件、1,246行；不执行上游，仅做逐行分析与原创标准库算术。

## 读者应该沿着哪些变量走

`ppo.py:29–40` 把观察、动作、奖励、当时的 value、当时的 logp 放进 NumPy buffer。`core.py:126–132` 的动作、value、logp来自 `torch.no_grad()`。因此更新actor时，旧logp和优势目标不会因为现在参数变化而自动重算；这与论文一轮K次更新共享同一批旧数据相符。

`ppo.py:58–65` 将 last_val 同时追加到奖励/值序列，通过 TD residual 计算GAE，再另行计算带尾值的reward-to-go当critic target。本次两步算术证实 λ=.8 时，critic target未必等于GAE+V。截断估计的误差不应包装成“已经获得真实未来奖励”。

`ppo.py:80–81` 对整个buffer的advantage作均值/标准差归一化（均值方差经MPI合并）。这是实现选择；原文的baseline无偏论证不能不加条件地移植到同批均值，归一化还可能改变单样本正负号。本次未模拟MPI或对真实训练做影响消融。

`ppo.py:227–243` 的核心是：重新算当前策略对旧动作的logp；ratio=`exp(logp-logp_old)`；两支目标先逐项取min，最后加负号取mean。`pi.entropy()`仅写入日志，**这个函数没有把熵奖励加进actor loss**。论文eq.9可以含entropy项，与这段具体实现不能混为一谈。

`ppo.py:246–252` critic以return target作MSE，actor和critic各用独立优化器。`core.py:108–124`默认也建立两个独立网络。文字模型可以共享骨干再接value head，但那是另一种具体设计，不能用这份代码证明“一定共享”或“一定独立”。

`ppo.py:258–291` 每次对buffer全部数据计算loss，最多做80次actor步骤，可能KL早停，然后做critic更新。这份教学实现并没有在这些步骤中切成论文 Algorithm 1 中的多个minibatch；不能拿默认80写成“PPO论文固定80个epoch”。

## 比率和 KL 日志的三个阅读陷阱

1. `ppo.py:237` 的近似KL是旧采样动作上 `mean(logp_old-logp)`，期望方向对应 `KL(old||new)`。它不是每个状态全动作分布的精确KL，有限样本可能负。原创算术已有一个样本-0.18232、完整KL+0.02041的例子。
2. `ppo.py:239–240` 的clip fraction统计比率是否越过任一边界。它不考虑优势符号，因此**不是actor梯度被截成零的样本比例**：A>0且r<1-ε的样本也被计入，但其单项梯度仍然存在。
3. `ppo.py:269–274` 当采样KL大于1.5×target时，在接下来的梯度步之前停止。它不把已完成的超界步骤撤销；如果最后一个允许步骤把策略送得很远，循环结束后也没有额外的硬约束投影。可以说有提前停止机制，不能说严格保证KL不超过target。

## 终止与截断：代码中的优先级也要看

buffer docstring说明，真正terminal尾值0，普通采样截断使用V(s_T)。主循环`ppo.py:312–326`写的是 `if timeout or epoch_ended: bootstrap; else: v=0`。因此若环境的done与epoch最后一步同时发生，会走bootstrap分支；timeout与真正done重合也同样。这是该固定提交的分支事实，本次未跑环境验证其频度或真实指标影响。

本书原创实现应显式区分“真正终止”和“仅预算截断”，先规定语义再写优先级，不盲目复制这段老Gym接口。大模型回答到EOS和最大token截断也要这样区分，不能默认都接同一个未来value。无需因此扩张为对全部Gym/MPI依赖的审计。

## 张量形状和参数化

- `core.py:63–74` categorical返回每个样本一个动作log概率，shape是batch。
- `core.py:93–94` Gaussian逐维动作log概率要在最后一维求和；得到的是整个向量动作的log概率，不是平均各动作维度。
- `core.py:104` critic把最后一维1挤掉，避免 `(B,1)-(B,)` 广播成 `(B,B)`。
- `core.py:84–90` 学log_std，exp后为正，能接回Williams Notes2解释参数化。
- `core.py:29–42` discounted cumsum用scipy滤波实现；本次原创检查用反向累加，独立核对对应算式，没有复制这段上游函数。

## 尚未做的检查

未执行上游PPO、未跑Atari/MuJoCo、未做依赖兼容性/模型存取审计，未测真实收敛。GAE原论文与TRPO原论文未通读。源码中的归一化零标准差等边界可在未来原创实验的输入检查里处理，本次不声称这份研究覆盖所有工程问题。
