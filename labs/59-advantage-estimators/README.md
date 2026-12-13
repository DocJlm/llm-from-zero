# Lab59：同一棵树，换一种优势估计

本实验对应1103“这次比平常好多少”。沿用Lab58三状态、四路径的概率树，固定策略和奖励，直接枚举基线、MC、TD和GAE的均值与方差。没有语言模型、环境采样、随机种子搜索、SGD或价值网络训练。

先前Lab58已经演示参数更新与恢复；这里要回答的是估计量问题，完整概率分布可以直接给出答案。四路径与固定八轨迹都是已公开的教学输入，不能称为未见测试集上的表现。

## 先做两步的停止练习

进入解压后含 labs 的目录。新例子只用 Python 标准库。运行 `python labs/59-advantage-estimators/episode_stop.py`，先对比 collected 和 replay 的 score，再看 next_prompt。第一题的两个奖励取自 fixture.json 的 boundary 段。动作名称与号码串是另加的教学设置，重复给 EOS 计分用来暴露错误。

- `--cap 1`、`--cap 2` 或 `--cap 3` 指定步数预算，默认 3。
- `--rule either` 表示结束或达到上限就停。`--rule limit` 只看上限。`--rule past` 等到超过上限才停，默认先展示这个错误。
- `--separate` 把题号与步骤分成两串，`--all` 列出 18 组。数字是取数顺序的标记，不要求安装模拟器。
- `python labs/59-advantage-estimators/test_episode_stop.py` 检查全部组合、无效输入以及和原两步奖励的对应关系。

把预算设为 1。正确采集得到一段尚未结束的记录。把它与超限后才停的结果对照，分别看 within_budget 和 exact_end。前者检查步数预算，后者检查动作列表是否恰好止于第一个结束符。相同的 score 不能代替这两项检查。后面的张量实验保留原运行要求。

## 输入与资源

初始A概率为 `root=1/3, after_A=3/4, after_B=1/4`。第一步选A/B得1/0分，末步AA/AB/BA/BB得3/−1/2/0分，然后真正终止。完整路径概率为1/4、1/12、1/6、1/2；未折扣总回报为4、0、2、0。

| 对照 | 固定范围 | 它要回答的问题 |
|---|---|---|
| 固定基线 | 0、4/3、13/6、10 | 不改梯度均值，方差一定减少吗？ |
| 两回合基线 | 16个有序路径对，按独立分布概率乘积枚举 | 含自身均值与leave-one-out差在哪？ |
| GAE | gamma=.9/1，lambda=0/.8/1，3组旧价值，共18设置、72路径 | 价值误差和lambda怎样影响均值与方差？ |
| 边界 | 固定两步终止/截断；拼接第三条新回合记录 | 末价值与残差递归为何要两个mask？ |
| padding | 两条现有记录各右补一个全零无效位置 | 有效优势与有效动作数会不会被补齐改变？ |
| 计算图 | 一个已知八轨迹批次，三个logit；两个共享参数probe | actor导数是否正确，detach拦住了什么？ |

gamma下的真价值为 `[1/3+gamma,2,1/2]`。共同误差组给root加.3、两个后继各加2；非对称组给root加.3、A后加2、B后减1。全部设置都保存，不挑选“最佳lambda”。

Python3.12、PyTorch2.8系列即可。正式执行为Python3.12.10、Torch2.8.0+cpu；CPU float64单线程，不需要GPU和网络。只有八轨迹×两步和四路径的小数组，实验不估算语言模型训练显存或吞吐。

## 运行与保存

在仓库根目录执行：

```bash
python -m pip install -r labs/59-advantage-estimators/requirements.txt
python labs/59-advantage-estimators/run_lab.py --output-dir labs/59-advantage-estimators/outputs/my-run
```

必须使用尚不存在的输出目录。`report.json`保存输入、每条路径的残差/优势/梯度、各组均值方差、固定批次loss与梯度、差分误差、所有检查标签、源码SHA与软件版本。没有优化器步骤，因此不生成训练检查点，也没有假称恢复训练的核查。

只核对保存的正式结果：

```bash
python labs/59-advantage-estimators/verify_saved.py labs/59-advantage-estimators/outputs/cpu-formal-v2
```

验证器只用标准库重算oracle和固定样本差分、核对输入/源码身份；不导入PyTorch，不运行backward。输入或源码已改，会拒绝把旧报告当成当前代码结果。重新执行请使用新目录。

## 已保存结果怎么看

正式报告是 `outputs/cpu-formal-v2/report.json`。44项检查通过，三个差分坐标最大绝对误差 `2.920391706240366e-11`，门槛事先固定为 `2e-8`。实际完成3个backward调用：固定八轨迹1次、共享参数的detach/不detach各1次。SGD和critic拟合均为0。

固定基线0、4/3、13/6、10的根梯度均值均为5/9，方差分别为125/81、53/81、1/2、1145/81。13/6是预先通过`E[R*score²]/E[score²]`推导的该标量坐标最优基线，不是搜数值挑出来的。`per_sample_fit_expectation=0`表示每个样本直接取baseline=其回报时，系数在代数上恒为0，没有执行一次真的critic训练。

在gamma=.9、lambda=.8下，exact/共同后继误差/非对称后继误差的根梯度均值分别约为.522222、.522222、.642222；完整报告还保留两个lambda端点。错误价值可能碰巧在score期望中抵消，但不是一般保证。方差最小的设置也不自动代表它的均值对准了目标。

两步例 `reward=[1,2], V=[1.5,.5], gamma=.9, lambda=.8`：真实终止优势 `[1.03,1.5]`；采样截断且末状态价值4时为 `[3.622,5.1]`。再接新回合不会污染这两步；把bootstrap错误当作trace的结果也单独保留。两行各右补一格无效0后，有效位置不变、PAD优势0、有效动作计数仍为4。这个分母检查针对按有效动作平均；actor probe实际按8个回合平均，每回合先求和。

固定八轨迹actor使用gamma=.9、lambda=.8和exact旧价值。其loss为.418970560604444，loss梯度为 `[-.449861111111111,-.309375,-.2953125]`。loss带负号，和回报上升梯度符号相反。它对八样本等权平均，完整树则按真实路径概率加权，两者各自与自己的oracle比较，不要求相等。

第一次执行保留在 `outputs/cpu-formal-v1/failure.json`：`torch.where(condition, Python标量, Python标量)`令后继价值中间结果使用默认float32，导致1e−12精度断言失败。改成显式float64张量后用同一输入重跑v2。v1还保留当时5个生成文件的源码快照和SHA，原失败记录未覆盖；它没有保存全部中间结果，不能冒称其全部数组已归档。两次执行合计6个backward，依然0次优化步骤。

## 代码与公式如何互相检查

- `mechanisms.py` 用 `[B,T]` 张量倒序递归计算GAE，另外做Fraction基线枚举与三个backward。
- `oracle.py` 只用标准库；以闭式两步公式、显式有限残差和、有限k步混合、多项式导数分别核对，不导入实现端。
- `checks.py` 检查完整数组及理论关系，保留44个有具体含义的检查标签。
- `run_lab.py` 只运行固定设计一次，保存时间和身份，不覆盖旧目录。
- `verify_saved.py` 核对保存结果，不产生新的实验结果。

GAE函数的输入reward/current value/next value/bootstrap/trace/valid均为 `[B,T]`。bootstrap决定该transition是否使用实际下一状态价值，trace决定递归能否跨到下一条记录，valid决定当前位置是否是有效动作。无效位置令残差和carry归零。当前补齐测试只覆盖两条记录的右侧一格padding，不是任意变长token训练器的完整验收。

actor probe明确优化起点折扣目标，两个动作项另乘 `[1,gamma]`；树报告还保存无外层时间权重的估计。`gamma^t`不能从普通轨迹的起点目标中凭空消失。优势在actor里停止梯度；这与baseline在统计上是否使用了本样本，是两个需要分别检查的问题。

如果想改变树、批次或lambda，先写清要检验的关系，固定输入和预算，再运行到新目录。不要把这组小树的低方差或无偏结论当成大模型训练质量的保证。

方法来源：[Williams 1992](https://link.springer.com/article/10.1007/BF00992696)、[GAE v6](https://arxiv.org/abs/1506.02438v6)。实验实现为原创，未复制历史实现。
