# Lab60：概率变了多少，梯度从哪条路来

同一个 KL 数值，可能被放进不同的计算图。这个实验用三事件分布和两步树，逐项核对它们的值、梯度和保存记录。没有神经语言模型、SGD、critic或随机抽样。

## 运行

使用独立Python环境，在仓库根目录执行：

```bash
python -m pip install -r labs/60-policy-divergence/requirements.txt
python labs/60-policy-divergence/run_lab.py --output-dir labs/60-policy-divergence/outputs/my-run
python labs/60-policy-divergence/verify_saved.py labs/60-policy-divergence/outputs/my-run
```

Torch要求2.8.0；运算明确使用CPU、float64、单线程。输出目录必须不存在，重复命令应换新的目录名，不覆盖已有报告。程序无下载权重或外部API步骤。

从别的工作目录执行时，解释器、`run_lab.py`/`verify_saved.py`及输出目录均可给绝对路径；程序读取fixture和源码的路径以脚本位置为准。若只是检验作者保存的结果，完整入口为：

```bash
python labs/60-policy-divergence/verify_saved.py labs/60-policy-divergence/outputs/cpu-formal-v1
```

验证器只使用标准库作数值重算，不调用Torch自动求导。它还要求本地已安装Torch的发行版本元数据、Python版本、来源文件与保存身份一致；不是跨任意环境的近似比较器。换环境时可以生成自己的新报告，再核自己的记录，不要修改原报告的版本字段。

## 输入先固定

`fixture.json`逐字节来自获批设计。其状态字段仍保留事前的`awaiting-root-approval`历史文本；实际批准另见[批准记录](../../research/reading/kl-course-approval.md)，没有为了改变状态重写原输入。

一个前缀的教学事件ID依次为A、B、C：

| 分布角色 | A | B | C |
|---|---:|---:|---:|
| old：本轮采样快照 | .5 | .25 | .25 |
| current：可变参数分布 | .2 | .3 | .5 |
| reference：固定参考 | .1 | .6 | .3 |

current由3个logit经softmax产生。另用3个Bernoulli logit表示两步树的根、A后与B后，当前A概率为`.4,.8,.3`，参考为`.5,.6,.1`，old为`.7,.9,.2`。两步之后按任务规定终止，不附加一个虚构EOS动作。

估计器以q为抽样分布、p为比较分布，ratio=p/q：`k1=-log(ratio)`、`k2=log(ratio)^2/2`、`k3=ratio-1-log(ratio)`。这里都通过有限事件枚举计算期望，没有执行抽样。

## 报告中哪些数可以比较

`cpu-formal-v1`已通过28项数学/协议检查，另有11项CLI和保存行为检查。两次等义运行的完整report/identity相同；第二次从不同工作目录启动，仅用于检查路径处理。

| 固定三事件上的计算 | 前向值 | 对current logits的梯度 |
|---|---:|---|
| 完整KL(current\|reference) | .186098094 | [.101409817,−.263773582,.162363765] |
| 固定样本直接k1导数的精确期望 | .186098094 | [0,0,0] |
| 固定样本直接k3导数的精确期望 | .186098094 | [.1,−.3,.2] |

后两行冻结当前概率作为加权数值，因此没有通过“抽到哪个token的概率”那条路径求导。加上明确的score项后可以恢复完整梯度；用来产生该梯度的代理标量前向值不等于KL，所以报告给它保留了`autograd_objective_value`名称，不能拿它当KL诊断。

两步完整序列KL约为`.1489401544`，改用old的后继前缀权重为`.1302959449`。冻结current前缀权重时，根logit梯度为`−.0973116259`；完整梯度为`−.1122269935`，差额为`−.0149153676`。所有局部词表KL算得精确，也不会自动补回到达后继前缀概率的导数。

future log-ratio检查使用固定reference。完整期望中，直接对所有`log current`求导的score和均值为0；再用因果性移去过去项，得到每步score乘后续log-ratio总和。reference若与current共享可训练参数，这个推导需要补其导数，不能套本实验结果。

## 变长批次的负数不是“负KL”

变长示例只有三条合法完整事件AA、A-EOS、EOS，长度2、2、1；报告批次人为把每条列一次，不按真实生成概率加权。三个聚合结果是：

| 聚合方式 | 固定批次平均log比值 |
|---|---:|
| 每回答求和，再除3 | −.2231435513 |
| 全部5个有效token一起平均 | −.1338861308 |
| 每回答先除各自长度，再除3 | −.0811848495 |

第二行是第一行的3/5倍；第三行改变了各回答的相对权重。它们都不是完整分布精确KL。按合法序列概率`[.32,.08,.6]`与参考`[.3,.2,.5]`计算，真正的完整序列KL约为`.0567420023`。

EOS若作为被选动作出现，就进入概率和；PAD只是补齐格子。实验把唯一PAD处的有限哨兵从13改成−17，有效值和参数梯度不变；这个格子的log-ratio梯度为0，有效token数仍为5。实验不靠`0*NaN`掩盖无效概率，全无效mask明确拒绝归约。

## 梯度与执行范围

Torch实现与标准库oracle不共用目标函数：前者构建计算图，后者用softmax闭式score、链式法则和四路径标量枚举核对。6个不同坐标做中心差分，h=1e−6、门槛2e−8，最大绝对误差`4.660971608672071e−11`。

每次正式运行15次`torch.autograd.grad`调用；两次等义运行合计30次。每次6个差分坐标各求两侧值，总计两次运行24个标量差分求值。验证器和坏副本检查没有autograd调用。没有训练更新、抽样、critic或任何质量/速度提升主张。

## 保存内容与拒绝条件

- `report.json`包含完整有序输入、所有事件/轨迹数值、各种梯度、差分、28项检查、角色、归约约定、精度和执行计数。
- `identity.json`绑定8份生成/验证所需文件：5个Python、fixture、requirements和sources；sources不自哈希，运行时才把它纳入身份。
- `verify_saved.py`逐项重算关键数值，并检查当前源码/fixture、报告与identity、角色/归约/精度/software、schema和检查ID。它不只看`passed`标签。
- 8份坏副本分别改变数值、事件顺序、角色、归约、dtype、源码SHA、software或schema，全部被拒绝；重复目录拒绝后，原文件字节未变。

核验绑定的是当前这套固定输入与实现，不是一个能验证任意KL程序的通用格式，也不是对历史环境的数字签名。未来若修改源码，应该另存原源码和新版本报告，不能修改旧结果后盖新的SHA。

程序遇到失败会新建`failure.json`，保存异常和实际autograd调用数；失败目录不当作通过报告。当前两次数值正式运行首轮通过，没有因表现调输入、换seed或重新优化。行为测试中预期的拒绝错误是检查的一部分，完整记录在[行为交接](../../research/reading/kl-course-lab60-behavior-v1/summary.json)。

异常保存仍有一个限定：数学断言若在`checks.run`返回前失败，调用层不保证拿到全部中间数组。因此设计中更强的“保留所有已形成中间输出”尚未完整实现，也未注入数学断言失败来验证该路径。目前能保证错误/traceback/调用次数与已写出的identity被保留；这两次成功运行没有发生中间数组丢失。

数学与代码参考：[Schulman的KL估计博客](http://joschu.net/blog/kl-approx.html)、[TRPO v5](https://arxiv.org/abs/1502.05477v5)，以及本项目[固定设计](../../research/reading/kl-course-lab60-design.md)。未复制或运行上游训练实现。
