# 原文逐页台账

日期：2026-09-20；记录者：`rl_foundations_primary`。`全文` 指实际读取该页全部正文/脚注/引用文字，不表示其引文也已读取。图像查看另列，不把渲染成功当作已看。原始 PDF、逐页文本与 PNG 都留在 `.references/rl-foundations-primary/`，不提交；SHA/字节清单单独冻结。

## Williams 1992，28 页

第 1–4 页已读 layout 文本，第 5–28 页已读 plain 文本。对关键公式另看 PNG 第 6–14、18、21–27 页，共 17 页。无实验曲线或统计表；不能补造不存在的实验数字。

| PDF 页／期刊页 | 范围 | 实际知识点或教学观察 |
|---|---|---|
| 1／229 | 全文 | 问题主要是 associative immediate reinforcement；只扩展一种受限 delayed 情形，避免把论文范围写成通用完整 RL 理论 |
| 2／230 | 全文 | 随机探索与参数分布；“simple/non-model-based”的历史语义；随机单元网络的设定 |
| 3／231 | 全文 | r、y_i、x_i、w_i、W、g_i 各自是什么；一个单元分布的参数可先经确定性映射计算 |
| 4／232 | 全文 | Bernoulli、logistic 与加噪 threshold 的等价表达；可以用两动作例子引入 |
| 5／233 | 全文 | 输入分布和奖励分布平稳、独立设定关系到 E[r|W] 是否是只关于 W 的固定函数 |
| 6／234 | 全文＋PNG | REINFORCE 更新、baseline 条件独立、非负步长、定理 1；Bernoulli 直接以 p 为参数的 score 含 p(1-p) 分母 |
| 7／235 | 全文＋PNG | logistic 链式法则取消分母，得到 (y-p)x；AR-I 特例，AR-P 不能直接当同一个定理对象 |
| 8／236 | 全文＋PNG | 运行均值用过去奖励，当前奖励不能偷偷混入独立 baseline 的证明；episode 内参数固定、时间展开 |
| 9／237 | 全文＋PNG | eq.11 score 沿时间求和，定理2；因果性与逐步奖励改进只给思路，细节明确省略 |
| 10／238 | 全文＋PNG | Gaussian mean/std 的 score；控制探索位置与尺度可分开；校对 OCR 中 sigma 幂次 |
| 11／239 | 全文＋PNG | eq.13/14 的分母分别σ²/σ³；指数族均值参数的 score 结论；未声称所有参数都满足 |
| 12／240 | 全文＋PNG | 确定性隐藏层＋随机输出层，整体 g 与输出独立条件；RL 可与反向传播合作 |
| 13／241 | 全文＋PNG | log 乘积变成求和，通过 deterministic 子图反传 score；离散随机节点本身需不同处理 |
| 14／242 | 全文＋PNG | Gaussian y=μ+σz 的可微重写；不能套用到任意 Bernoulli 非线性目标 |
| 15／243 | 全文 | 有利平均更新不直接给渐近收敛保证；部分 simulation 仍属初步，奖励设计可能造假极值 |
| 16／244 | 全文 | 两动作 LR-I 即使平均朝好方向仍可能吸收在坏动作；Gaussian 对尺度的更新直觉 |
| 17／245 | 全文 | baseline 影响探索过早坍缩；最小方差 baseline 不等于均值奖励，支持拓展题 |
| 18／246 | 全文＋PNG | 用历史输出均值替代当前概率的启发变体；作者承认完整分析不足，不继承 REINFORCE 定理 |
| 19／247 | 全文 | local/global model-based 的当时定义与显式梯度估计；不能直接作为今天分类术语标准 |
| 20／248 | 全文 | 结论、致谢、Notes；直接学σ可能负，学logσ可保正；Appendix A 明确离散集合记法 |
| 21／249 | 全文＋PNG | Fact1 条件化奖励，Fact2 概率归一化导数为0；Lemma1 起点 |
| 22／250 | 全文＋PNG | baseline 在条件独立下提到求和外归零；g=0 的不出现事件处理，不等于支持集问题可随便忽略 |
| 23／251 | 全文＋PNG | 当前单元权重在输入生成的下游，去掉输入条件的关键；步长与输入无关的条件用在这里 |
| 24／252 | 全文＋PNG | 梯度内积为非负加权平方和；共享权重的时间展开和链式法则 |
| 25／253 | 全文＋PNG | Lemma3、Theorem2；相同均值形式使两份内积证明相同；Appendix B 指数族命题开始 |
| 26／254 | 全文＋PNG | score 期望0、(y-μ)score期望1；写成 αy+β后求αβ |
| 27／255 | 全文＋PNG | αμ+β=0、ασ²=1给出(y-μ)/σ²；参考文献开始；核对 OCR 含糊项 |
| 28／256 | 全文 | 参考文献全部读过书目信息；Dayan baseline、Gullapalli Gaussian、Williams早期工作只记录入口，不计全文已读 |

## PPO v2，12 页

12 页均直接查看 PNG。第12页 plain文本再次对照全部49行表格。其余 plain 文本已生成备查，但本次全文依据是实际逐页原图，不把未再次读取的提取文件算新阅读。

| PDF 页 | 范围 | 实际知识点或教学观察 |
|---|---|---|
| 1 | 全文＋PNG | 对比深度Q、普通PG、TRPO的动机；“简单/稳健”要落到后面的条件化证据；脚注限定连续控制 |
| 2 | 全文＋PNG | eq.1/2普通PG估计与自动微分目标；eq.3/4 TRPO约束；eq.5 KL penalty；理论max-state KL与实践mean KL不同 |
| 3 | 全文＋PNG | ratio定义、eq.6/7；图1按优势符号分析单项斜率；lower bound对象是未clip surrogate |
| 4 | 全文＋PNG | 图2 Hopper一次方向插值，约.02 KL非通用目标；eq.8自适应β规则；算法部分开始 |
| 5 | 全文＋PNG | eq.9 policy/value/entropy；eq.10–12截断return和GAE；算法1 N actors×T rollout后Kepochs；消融对象 |
| 6 | 全文＋PNG | 7任务×3种子、1M步；末100局且任务缩放的表1，不是成功率；no clip -0.39；ε=.2为.82；共享参数/熵设置 |
| 7 | 全文＋PNG | 图3七个连续控制曲线，不能声称每项领先；图4 humanoid三任务；训练展示与对照强度不同 |
| 8 | 全文＋PNG | 图5转向帧；Atari49游戏、3次；表2两种指标胜者不同；结论和致谢 |
| 9 | 全文＋PNG | 参考文献全部书目信息；GAE、TRPO、ACER等仅有引用入口，不计原文已读 |
| 10 | 全文＋PNG | AppendixA表3/4/5各场景独立设置；Atari ε=.1α、lr衰减，不能混用MuJoCo；AppendixB说明 |
| 11 | 全文＋PNG | 图6所有49小图、3种方法与多种子趋势；PPO在一些游戏明显落后；不从小图伪造精确数值 |
| 12 | 全文＋PNG＋plain对照 | 表6全部49行；40Mframes=10Mtimesteps；Pong显示相同20.7与表2tie口径的待确认；不猜未舍入数据 |

## 固定提交源码与官方文档

来源：OpenAI Spinning Up，commit `038665d62d569055401d91856abb287263096178`，用 `git ls-remote` 解析。通过 API 取提交元数据遇到匿名限流，未将提交日期猜成2018或2017；版本以完整commit为准。

| 文件 | 实际范围 | 观察 |
|---|---|---|
| `spinup/algos/pytorch/ppo/ppo.py` | 1–378 全文 | buffer、GAE、固定旧logp、clip/min、近似KL提前停止、独立actor/critic更新、终止/截断优先级和CLI |
| `spinup/algos/pytorch/ppo/core.py` | 1–135 全文 | categorical/Gaussian动作分布、向量动作logp求和、critic squeeze、no_grad采样，logstd参数化 |
| `docs/algorithms/ppo.rst` | 1–235 全文 | clip逐符号解释与无法硬约束的明确提醒；伪代码；没有执行示例模型加载 |
| `docs/spinningup/rl_intro3.rst` | 1–477 全文 | log-derivative完整推导、loss不等于性能、reward-to-go、baseline、advantage；文中代码段已读，链接的两份完整PG实现没下载/没通读 |
| `LICENSE` | 1–21 全文 | MIT；若未来复用实质源码要保留许可，本次检查为原创标准库枚举 |

总计5个固定提交文件，1,246行。未运行上游、不导入gym/MPI、不审计保存恢复/依赖全链路，不把源码阅读算成复现2017基准。
