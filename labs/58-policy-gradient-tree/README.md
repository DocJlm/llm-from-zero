# Lab58：分数怎样改变下一次选择

用3个可训练的logit控制一棵两步概率树。你能列出它全部4条路径，因此可以直接算出期望回报和梯度，再检查PyTorch真的改了哪些数。

本实验配合第11编1101、1102。它没有tokenizer、语言模型或回答文本；A/B是小环境的两个动作。奖励表与采样输入都是人为设计的教学条件。

## 环境与三种更新

初始三个状态选A的概率依次是`1/3、3/4、1/4`，对应`root、after_A、after_B`。第一步选A得1分，B得0分；第二步AA/AB/BA/BB分别得`3、-1、2、0`分。每回合固定两步，总回报为`4、0、2、0`，不做折扣。

| 配方 | 方向如何得到 | 更新预算 |
|---|---|---|
| `exact_expectation` | 枚举4路径，直接对当前期望回报求导 | 2次SGD |
| `fixed_tape_full_return` | 根据当前概率走8条轨迹，每步log概率乘整段总回报 | 2次SGD |
| `fixed_tape_reward_to_go` | 同样走8条轨迹，每步只乘从此步起的回报 | 2次SGD |

后两种配方使用`fixture.json`里预先构造的两轮输入表，以`u < P(A)`决定动作。这些位置不是声称从均匀分布独立抽出的测试样本；实验用它们保证可逐条核对。程序实际生成的轨迹仍由输入表与当轮模型参数共同决定。

三个配方各自从同一初始参数开始。CPU、float64、单线程，学习率0.1，SGD无动量和weight decay；没有baseline、归一化、KL、clip、熵项或critic。它们会在后续对应章节另行解释，不隐含在本实验中。

## 运行

自己运行可用 Python 3.12 和 PyTorch 2.8 系列。已有兼容版本时请跳过安装命令。

从解压后包含 `labs` 的目录开始。在自己的 Python 3.12 环境中，如果还没有安装 PyTorch，可以按[官方 CPU 安装说明](https://pytorch.org/get-started/previous-versions/)安装。下面这条命令适用于 Linux 或 Windows 的 CPU 环境，需要联网。

```bash
python -m pip install -r labs/58-policy-gradient-tree/requirements.txt --index-url https://download.pytorch.org/whl/cpu
```

### 先复核自己刚跑出的结果

下面三条命令要用同一个 Python。第一条打印版本，第二条写入新目录，第三条检查刚刚写出的报告和三个配方的恢复结果。

```bash
python -c "import platform, torch; print(platform.python_version(), torch.__version__)"
python labs/58-policy-gradient-tree/run_lab.py --output-dir labs/58-policy-gradient-tree/outputs/my-run
python labs/58-policy-gradient-tree/verify_saved.py labs/58-policy-gradient-tree/outputs/my-run
```

输出目录必须是新目录，程序不会覆盖已有结果。核心运行不访问网络，不调用评分服务，也不需要GPU。

`report.json`包含所有实际轨迹、旧log概率、回报、梯度、参数更新和精确期望回报。每个配方还有一步之后的检查点，以及新进程恢复后完成第二步的记录。

如果你想复核书中表格对应的原始记录，先看前面打印的版本。`cpu-formal-v1` 保存的是 **Python 3.12.10 和 PyTorch 2.8.0+cpu**。两项都相同，再运行下面这条命令。

```bash
python labs/58-policy-gradient-tree/verify_saved.py labs/58-policy-gradient-tree/outputs/cpu-formal-v1
```

看到 `Software differs from the recorded exact replay` 时，先核对 Python 补丁版本和 PyTorch 版本后缀，再确认路径指向自己的 my-run 还是包中的 cpu-formal-v1。Python 3.12.14 和 3.12.10 在这道检查中会被区分。用原存档的第一步检查点续跑同样要求版本匹配。请保留原报告和版本字段。

这个命令会重算独立oracle和差分，将三份检查点逐项对回各自第1步结果，并核对配方、输入/代码身份、软件与续训输出，不执行优化器更新。要实际重新走完整6步和3次恢复重放，用前面的`run_lab.py`并指定新目录。

## 从哪里读代码

- `policy.py`：3个参数、动作log概率、rollout、损失与一次SGD。先按回合求两个动作项的和，再对8个回合平均。
- `oracle.py`：只用Python标准库的独立多项式、逐路径score与差分。没有导入训练模块。
- `checks.py`：逐项比较全部报告字段、18个差分坐标、3份恢复结果，以及两个有明确意义的错误做法。
- `run_lab.py`：按固定预算运行并启动3个独立恢复进程。
- `verify_saved.py`：读现有记录并检查身份与数值。

精确目标可独立写成`J=4p*q_A+2(1-p)*q_B`。这与训练端逐条枚举路径的实现不同，可以避免两个实现调用同一内部函数而一起算错。

## 已保存运行中应看到什么

以下为`outputs/cpu-formal-v1/report.json`的实际数值，显示到小数点后6位。三个配方的初始J都是4/3。

| 配方 | 第1次更新后的精确J | 第2次更新后的精确J |
|---|---:|---:|
| 精确期望 | 1.377092 | 1.422432 |
| 固定输入＋总回报 | 1.377062 | 1.420238 |
| 固定输入＋剩余回报 | 1.377859 | 1.421896 |

这里的J由4条完整路径按当前概率精确加权，是这棵树的表现。它与本轮8条轨迹的平均分、训练loss都不是同一项。不能据这些数字宣布哪一种方法在真实任务上总是更好；这只是固定小例、固定学习率、两次更新。

30项检查通过；18个中心差分坐标最大绝对误差`1.780904312909115e-10`，门槛`2e-8`。每个配方从第1步检查点在新进程完成第2步，与连续两步的全部数值记录精确相同。正式优化器步骤6次，另有3次相同步骤的恢复重放。

## 保存与恢复到底验证了什么

检查点保存3个logit、配方、已完成步数、学习率、下一轮输入索引、输入/代码校验值和软件版本。SGD没有动量，输入表也不使用随机数生成器，所以没有需要保存的非空动量或RNG状态。这项检查不等于已经验证Adam或真实随机语言模型训练的恢复。

若要单独重放某个检查点，可运行：

```bash
python labs/58-policy-gradient-tree/run_lab.py --resume labs/58-policy-gradient-tree/outputs/cpu-formal-v1/fixed_tape_full_return-step1.json --resume-output labs/58-policy-gradient-tree/outputs/my-resumed-step.json
```

输入或代码身份、软件、配方、学习率不匹配会拒绝继续；输出文件也必须不存在。若你修改了奖励或概率，请用新实验目录，别让新旧配方共用一份看起来相同的报告。

## 排错与可以继续试的对照

若梯度几乎正好差一倍，先检查是不是把16个动作项直接平均了。当前目标是每回合总回报：两个动作项先求和，再除8个回合。同一批B个回合、N个有效动作，整批动作一起平均只会将这一目标乘B/N，批内各回合的相对权重不变；不同批的这个倍数可能不同。若先将每个回合除以它自己的长度，再对回合平均，长短不同才会改变批内各回合的相对权重。

若做数值差分时动作变了，检查你是否在`z+h`和`z-h`处重新采样。对固定样本loss求导时，动作与评分应固定，只改变它们在当前参数下的log概率。小实验中`u=.5`、root logit从0的两边变化，会直接切换AA/BA；对这种重新选动作后的单次得分作差，不是策略梯度的校验方式。

你可以另外设计一个新的学习率或一组真正随机采样的输入，对比多个独立种子。但先固定规则和预算，保留失败结果，另存配置。不要看完分数后只保留赢的一组，再把它写成普遍结论。

来源与推导见[Williams1992](https://link.springer.com/article/10.1007/BF00992696)与[Spinning Up官方策略梯度说明](https://github.com/openai/spinningup/blob/038665d62d569055401d91856abb287263096178/docs/spinningup/rl_intro3.rst)。本实验代码为原创，未复制上游实现。
