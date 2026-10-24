# Lab148：规则改了，草稿怎样验证

## 1. 先手算一次撤销

把下面四行看成一份按顺序生效的记录：

```text
e1 SET D0 F 1 1
e2 SET D1 F 2 0
e3 SET D0 F 1 -2
e4 REVOKE e3
```

SET最后两个数是a、b，规则计算a*x+b。e3把D0.F从x+1改为x−2；e4只撤销e3，D0.F于是回到e1。输入3，当前D0.F为4，在e3之后却为1；D1.F始终为6。撤销不是把某个位置的数清零，也不影响另一个命名空间。

本目录当前实现数据、独立解释器、三模式协议、四主层/单MTP模型及核心检查。训练、完整推测采样、检查点恢复和独立生成评分仍待接续；没有训练质量、吞吐或加速结果。完整计划见[training-design.md](training-design.md)，来源与实现差异见[SOURCES.md](SOURCES.md)。

## 2. 数据和目标如何组织

512个世界使用D0/D1和F/G，每个世界6至8条事件。初始SET覆盖四个键中的三个，缺失键随世界变化；中间插入更正、指定撤销及其他干扰事件，更正/撤销的位置也变化。REVOKE只能引用更早且尚未撤销的SET，不能撤销另一次REVOKE。查询前缀n包含事件en。编号属于整份事件流，撤销不重新编号。

六类任务CURRENT、HISTORY、PAIR、EVENT、REVOKED、MISSING分别问当前值、历史值、两个命名空间的同名规则值、有效SET编号、撤销刚发生后的值、缺失规则。值域由a∈[−2,2]、x∈[−9,9]、b∈[−5,5]推出[−23,23]；未知为NA，已知0仍是0。PAIR可以有一个NA。MISSING只是分类元数据；模型输入仍用普通CURRENT查询，与存在规则的题目相同，不直接告诉模型答案未知。当前数据版本为data-v2。

按规范完整事件流去重，世界划分为320/64/64/64训练、验证、测试、未见包裹措辞。共3072题、9216模式目标；训练5760、验证1152样本。所有问题/模式保持世界归属，局部系数、数字和短语允许重复。未见措辞组也使用新世界，所以它不是只改变措辞的纯因果对照。

生成器维护前向规则栈，oracle.py重新解析公开DSL并在撤销集合下反向查找；二者不共享求值函数。3072题的答案与证书逐一一致。public-problems没有答案或证书，answers单列；训练样本只来自训练/验证划分。训练、生成的真实子进程读隔离见第7节；评分才读取独立答案文件。

direct目标为空证书；brief的`U=e1,e2`列本次答案依赖的有效SET；audit的`S=...;R=...`列四个键的有效SET编号及该历史前缀已发生的撤销关系。编号回指题面中的系数，是公开可复算证书，不是内部思维。协议区分证书正确、答案正确与语法闭合；后续评分分别统计。

词表ID0为PAD，UTF-8字节映射到1–256，257–265为程序注入的BOS/角色/证书/答案/EOS/模式。目标为CERT、证书字节、ANSWER、答案字节、EOS。用户正文中的`<EOS>`等字符串仍是普通字节。最长提示218、目标50、完整263词元；保留设计上下文1024和输出256，不截断。三个模式目标上限分别10/17/50，本身长短不代表学习效果。

## 3. 主模型与未来一个位置

默认四主层、隐藏64、Q4/KV2、显式头维24，查询投影96维再回到64。首层Dense中间192，后三层8选2加1共享专家、专家中间32，无容量丢弃。QK逐头RMSNorm后RoPE，theta11158840。sigmoid加冻结偏置只选专家；未加偏置的选中分数归一化乘2.826，再另加共享输出。并列分数按专家编号稳定选择。

主末端归一化后的h_t与下一词元嵌入分别归一化，按[嵌入,h_t]拼接，再经128→64、一个辅助注意力/MoE块和末端归一化，复用主输出矩阵预测x_(t+2)。输入嵌入与主输出矩阵不绑定；辅助路径复用它们而不复制参数。实际主参数312832，新增MTP参数82800，总395632；冻结专家偏置共32元素另列。

主监督预测下一个目标词元；MTP只有在教师输入和目标属于同一有效文档、未跨EOS或padding时才监督。目标本身可以是EOS，MTP不能消费EOS继续预测。每行训练样本先按各自有效目标数平均，再按原batch样本数平均；辅助有效数为0的样本贡献0并报告，主有效数为0直接拒绝。正常collate每行放一道题的一种模式，不用多文档拼接改变样本权重。

核心支持因果文档隔离、padding与显式MTP消费位置。中间padding会删去部分相邻词元对，剩余MTP位置可能不连续，必须保留原消费位置，不能重编号。当前core-v3已修复这一边界；原始复现与旧源在研究记录中保留。

main/draft缓存各自保存输入ID、有效位、文档/位置和KV，绑定请求、配置、模型与运行源码。扩展返回新存储，crop按槽位保留已核前缀；参数变化或校验失败拒绝复用。摘要用于发现损坏，不是安全认证。缓存限eval、关闭梯度的参考路径；完整生成将候选、已提交长度、每请求RNG与这些缓存一起保存，并在恢复时重放核对实际KV和待核候选。

## 4. 运行核心检查

在本目录执行，或把脚本名换成绝对路径；输出目录必须不存在：

```bash
python build-data.py --out my-data
python check-data.py --data my-data --out my-data-check
python check-protocol.py --data my-data --out my-protocol
python check-model.py --data my-data --out my-model
python check-targets.py --out my-targets
python estimate.py --out my-estimates
```

数据/协议/估算仅需Python标准库，模型/目标梯度检查需要已有PyTorch。固定验证环境Python3.13.7、Torch2.9.1+cpu、2线程，没有下载预训练模型。FP64参考保留双精度归一化；较低精度内部用FP32累积，与部分上游固定FP32策略明确区分。

当前284项模型检查包含FP32/FP64逐头/逐专家独立参考及有效梯度、14坐标28次有限差分、默认完整长样本反向、同批/因果/文档隔离、逐词元/分块/分支/裁剪缓存、11项坏缓存或旧参数拒绝。另18项核五张监督位置表、lambda0、辅助梯度通向共享权重与主层、EOS与中间padding。协议遍历3559份独特教师输出的121422个前缀，并拒绝22个坏协议；这些都是计算合同检查，0优化更新，不等于模型学会任务。

完整便携包不含训练权重、依赖或上游快照；按下面命令重建自己的检查点。完整三seed学习、单至八GPU仍为设计，正式整书页面另行集成。


## 5. 先恢复一次短训练

下面明确只训练6步，每步2道题、每题三模式共6样本。第3和6步验证前2题共6样本。这是计算与恢复诊断；完整学习计划见[training-design.md](training-design.md)，不要把6步损失下降解释成已经学会规则。

```bash
python train.py --data my-data --out my-full --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2
python train.py --data my-data --out my-paused --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2 --stop-after 2
python train.py --data my-data --out my-resumed --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2 --resume my-paused/checkpoint.pt
```

训练检查点保存主模型与MTP、Adam两组参数和逐参数步数、所有RNG、采样游标、恒定学习率计划和验证历史。先检查身份、形状、有限值、非负二阶矩和实际步数，再恢复。连续6步与2+4的完整payload摘要相同，两个分段的日志拼接也完全相同。容器文件可能因存储排列等因素有不同SHA，不能据此否认张量与元数据相同。

当前CLI执行CPU单进程参考路径；`WORLD_SIZE`不是1会拒绝。PyTorch与NumPy版本参与恢复身份，不能把换版本后的近似数值相同叫作本次逐位恢复。张量以`weights_only=True`读取；摘要用于发现损坏，不提供对恶意制作者的认证。

## 6. 主模型怎样核对草稿

每轮先由目标模型抽取一个锚词元，再用同一个MTP块递推提出1或2个后续候选。目标模型一次核验锚与候选：greedy遇到首个不匹配时保留已接受前缀并更正；随机采样以`min(1,p/q)`接受，拒绝时从归一化的`max(p-q,0)`抽取替代。全部接受且仍有预算时再抽一个目标词元。EOS与剩余预算会提前结束这一轮。

目标KV裁回已接受前缀，替代或额外词元随后追加。为了明确表示所有权，本参考实现丢弃递推候选分支，再用已提交词元和真实主表示刷新MTP缓存；它有额外开销。词表只屏蔽PAD，所有其他字节与结构ID均可生成，没有语法约束或标准答案修补。非法输出的原始ID仍保存，显示时的UTF-8替代字符不会被评分器当作原始输出。

```bash
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-base --limit 6 --max-new 256 --depth 0
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-single --limit 6 --max-new 256 --depth 1
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-double --limit 6 --max-new 256 --depth 2
python evaluate.py --data my-data --samples my-double/samples.json --out my-score --limit 6
```

六题恰好覆盖同一测试世界的六类问题，每题三模式。三种路径固定同一目标检查点和256词元上限，原始结果在`generate-greedy-*-v1`，独立评分在`score-greedy-*-v1`。这些是单世界的短训练诊断，不估计泛化或统计显著性。`timings.json`包含参考CPU组件时间，含缓存验证开销；三个完整生成对照有并行执行，不能把它们的耗时比解释成独占硬件加速比或首词元延迟。

随机恢复用较短的8词元预算，以便逐字段核对。每请求随机流由seed和请求ID派生，调换请求顺序保持各自完整状态。第一份候选尚未核验、已有一个请求完成而下一份候选待核、以及提交后的ready阶段都分别恢复。待核检查点包含候选分布、候选KV、提案前与提案后RNG；恢复重放后仍使用保存的原始状态，避免把验证重算的舍入误差带入后续轨迹。

```bash
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-random --limit 1 --max-new 8 --depth 2 --temperature 0.9
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-pending --limit 1 --max-new 8 --depth 2 --temperature 0.9 --pause-on-pending-after 8
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-continued --limit 1 --max-new 8 --depth 2 --temperature 0.9 --resume my-pending/generation.pt
```

先等上一条命令实际退出再启动依赖它的下一条。`--pause-on-pending-after 8`按已提交词元总数设门槛，不保证任意模型恰在一个请求完成时暂停；本次固定检查点确实停在该边界。`--stop-after-operations 2`则可重现本次已提交边界。样本文件保留完成状态，尚未完成的请求不会被评分器漏掉。


本次三条完整路径的实际结果如下。各有18请求、同一世界、相同6步模型；证书分母12，直接模式不计证书。

| 路径 | 输出词元 | 提出候选 | 接受候选 | 格式/答案/联合正确 |
|---|---:|---:|---:|---|
| base | 3825 | 0 | 0 | 0 / 0 / 0 |
| single | 3825 | 1907 | 6 | 0 / 0 / 0 |
| double | 3825 | 3763 | 6 | 0 / 0 / 0 |

## 7. 哪些证据支持哪些结论

`boundaries-v1/results.json`记录26个训练和27个生成坏状态拒绝，含重新计算摘要后的KV或隐藏状态篡改；`probability-v1/results.json`以精确分数枚举32个条件树及86项真实接受/残差函数检查。精确枚举证明指定算法小域内的分布等价，不等于神经模型学会题目，也不是有限随机数生成器的性能测量。

`isolation-v2`在实际训练和生成子进程安装Python文件读取审计：先主动探测全部受保护文件，再运行CLI，执行期受保护访问为0。训练禁读答案、世界与公开题面；生成禁读答案、世界与训练/验证样本。该证据限定于被运行的路径，不是操作系统沙箱。v1的两个子进程也实际完成，但检查脚本重复写独占汇总文件而失败；原件与失败日志保留，v2使用各自结果文件。

`scoring-controls-v1`用独立解释器构造正确输出，仅验证评分器；这些人工控制不混入模型结果。评分重新解析原始ID，忽略样本里缓存的解析结论，分别统计格式、答案、证书与联合正确。错证书可保留正确答案，缺失和未完成请求都留在原分母。已有目录拒覆盖，重新运行请选择新名字。

检查入口还有`check-boundaries.py`、`check-generation.py`、`check-isolation.py`、`check-scoring.py`和`check-probability.py`，用`--help`查看输入路径。运行证据随包提供，二进制检查点本地保存并排除提交。完整三seed、辅助损失消融、证书上下文消融与多GPU属于完整设计，尚未运行。
