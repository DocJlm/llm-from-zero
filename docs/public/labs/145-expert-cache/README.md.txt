# Lab145：专家排满之后，历史只存一份

## 1. 用一个档案问题看两种开销

档案先写“A=3”，后来更正为“A=7”，问题是“A现在是多少”。模型需要保留前面的记录，还要通过可训练的网络选择答案。前者涉及注意力历史，后者可以交给共享专家和路由专家。

本实验分别检查两件事：专家满员时怎样处理后到的词元；相邻层共用历史时，程序是否真的少存了一份。两种节省发生在不同位置，不能相互代替。实验模型、整数档案和代码均为原创缩小实现，方法背景见 [SOURCES.md](SOURCES.md)。

只有 Python 标准库也能生成数据、核对路由、重算资源与冻结输出的评分。训练和重新生成需要 PyTorch、NumPy。验收环境为 Python 3.13.7、PyTorch 2.9.1 CPU、NumPy 2.3.5；其他组合先运行检查入口。以下命令都在本目录执行，输出目录必须尚不存在。包内已有带版本号的证据目录；先重算到新的目录：

```powershell
python -B build-data.py --out my-data
python -B check-data.py --data my-data --out my-data-check
python -B check-routing.py --out my-routing-check
python -B check-reference.py --out my-reference-check
python -B estimate.py --out my-estimate
```

这些命令不训练模型。`check-reference.py`只核字节编码、目标掩码和参数/缓存算式；世界答案与路由分别由前两种检查负责。

## 2. 先分世界，再分题目

每个世界含16个键、0到31的整数值、W/X/Y/Z地区、三条更正、两跳别名与无关记录。每世界有6题：最新值、两键求和、按地区计数、指定更正、两跳查询和无答案。无答案输出`NA`。程序保存生成证书，另一段文字解释器重新读取题面算答案，两者必须一致。

| 划分 | 世界数 | 题数 | 用途 |
| --- | ---: | ---: | --- |
| train | 320 | 1920 | 参数更新 |
| validation | 64 | 384 | 配置选择与损失观察 |
| test | 64 | 384 | 选择配置后评分 |
| unseen | 64 | 384 | 新措辞模板下评分 |

同一世界的6题始终在同一组。未见模板改变档案/提问表述，不改变整数规则。`train.jsonl`和`validation.jsonl`各自带该组标签；生成器只读`public-problems.jsonl`，评分器才读`answers.jsonl`。SHA清单用于发现误改，不能代替这种读取隔离。

固定词表含256个UTF-8字节和5个角色/结束标记，共261个ID。正文中的`<extra0>`或`eos`只是普通字节，不会改变角色边界。目标由结构化片段构建，只监督答案字节和EOS；答案“12”有3个目标。空答案、超长序列和零目标被拒绝，不静默截断。

默认3072题的答案均已独立核对，最长监督输入164词元。默认上下文为256，不能据此推断模型学会长上下文。

## 3. 回收必须先说清谁先到

假设3位专家各收2个词元，偏好序列为`0,0,0,1`。按顺序处理时，前两位进入0；第三位遇到满员。在`drop`模式它不走路由专家，在`recycle`模式它从当时尚空的槽位中选一个。第四位再看那时的容量。共享专家仍处理所有有效词元，丢掉一条路由不等于删掉这个词元。

`batch_route`保留“先收各自偏好，再把溢出词元随机分到剩余槽位”的整批练习。它适合静态分配，却会让前方词元的回收选择依赖后方偏好。因此自回归模型调用另一条明确规则`causal_route`：每条样本独立，按有效词元顺序处理，每32个有效位置重置各专家容量，默认每专家8个槽。padding不推进窗口也不占槽。`dropless`直接接受偏好，不施加容量上限。

回收随机数由种子、层号、请求键和有效位置确定；保存已见位置与当前负载即可延续调度。训练请求键含全局样本游标，生成请求键是固定题ID。它不是全批随机洗牌的等价加速实现，也不是对上游内部训练规则的猜测。

选中专家输出乘该专家原softmax概率，Top1不会自动归一成1；重派后用新专家的概率。实际只把分到该专家的行送入其网络，日志区分`shared_rows`、`specialist_rows`、`dropped`、`reassigned`。5367组批分配、1458组前缀/增量/padding合同及6类非法输入已通过有限检查。

## 4. 共享历史需要共享哪些运算

默认4层、每2层共用一个KV来源。每组首层计算键值，组内同时共享键归一化和位置变换；查询归一化逐层独立。这样才能把同一模型的两种存储方式作等价对照：`shared`只保存每组一份，`duplicate`故意给每层复制一份。

```powershell
python -B check-cache.py --out my-cache-check
python -B check-model.py --out my-model-check
```

缓存记录模型/配置/词表身份、请求键、mask、长度、各组K/V和每层路由状态。每个新位置只向一个来源追加一次。同组后续层复用本次结果，不能再次追加。

缩小到宽32的三种路由检查中，全序列与分步最大误差为`1.20e-7`以内；采用`2e-6`的FP32容差。改变未来输入时前方的最大差为`8.95e-8`以内，专家矩阵乘法的行分组会产生舍入差；另一项梯度检查确认前方输出对未来位置的嵌入梯度精确为0。不能要求所有数学等价的浮点计算逐位相同。

同模型共享/复制存储的输出精确一致，缓存落盘重载后下一步也精确一致。batch2、9位置、宽32、2KV头时，共享缓存4608字节/4块storage，复制缓存9216字节/8块。这里统计K/V的唯一storage，不是整个进程内存。身份校验会哈希权重，当前实现也使用Python调度，适合查合同，不据此宣传推理速度。

## 5. 真正接入损失，再检查恢复

默认小模型550880参数：4层、隐藏64、4查询头、2KV头，每层1共享+4路由专家，中间宽128。输入输出嵌入共享参数。回答交叉熵按答案目标数平均；均衡损失按有效输入词元统计偏好频率和softmax概率，再跨层平均：

$$
L=L_{\mathrm{answer}}+\lambda\frac{1}{L_{\mathrm{layers}}}\sum_\ell E\sum_e f_{\ell e}\bar p_{\ell e}.
$$

频率项不求导，概率项求导。`check-model.py`比较λ=0和0.03，确认回答CE相同、路由器梯度改变；控制输入另使四个路由专家都得到非零梯度。两参数组为157664个其他/共享参数、393216个路由专家参数。默认专家学习率乘0.31，属于本实验设置，不能用它解决原报告比值方向的疑点。

短诊断和完整训练分开运行。下面总共只计划6步；`--stop-after 2`是同一6步余弦计划的暂停点，不能改成`--updates 2`后再接另一计划：

```powershell
python -B train.py --data my-data --updates 6 --batch 2 --save-every 3 --out my-full
python -B train.py --data my-data --updates 6 --batch 2 --save-every 3 --stop-after 2 --out my-paused
python -B train.py --data my-data --updates 6 --batch 2 --save-every 3 --resume my-paused/checkpoint.pt --out my-resumed
```

保存模型、优化器、余弦计划参数/步数、各组学习率、数据游标、Python/NumPy/Torch RNG及数据/源码/词表身份。已执行连续6步与2+4恢复，整个状态树和逐步日志精确相同。ZIP序列化文件名不同会改变文件SHA，状态树SHA才用于这个等价检查。恢复校验和只能检测误改，不能认证第三方检查点。

## 6. 保存真正生成的内容，让评分独立重算

```powershell
python -B generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-generated
python -B generate.py --data my-data --checkpoint my-full/checkpoint.pt --stop-after 4 --out my-gen-paused
python -B generate.py --data my-data --checkpoint my-full/checkpoint.pt --resume my-gen-paused/generation.pt --out my-gen-resumed
python -B evaluate.py --data my-data --samples my-generated/samples.json --out my-score
```

默认抽取测试集前6题、每题最多8个输出词元，以温度1和固定CPU采样器生成。其缓存保存已消费前缀；最后一个刚输出词元要在下一次前向才进入缓存，长度是“输入长度+输出数量−1”。恢复同时核请求、前缀、已输出token、采样器状态与计数。

已完成的短诊断共生成44词元，连续生成与“4词元后保存再恢复”的最终状态树及`samples.json`字节一致。6题正确0题、可解析0题，其中1道无答案题也未答对；每道失败都进入分母。这是第一次测试世界的6种题型，不是全部384道测试题，更不是混元Large成绩。评分重算不导入Torch，也不会生成新答案：

```powershell
python -B evaluate.py --data data-v2 --samples generate-full-v2/samples.json --out my-frozen-score
```

`check-recovery.py`额外核26种错误检查点及真实读取隔离。它需要重新生成本地`.pt`，下载包不附检查点：先用`data-v2`分别生成命名为`train-full-v2`、`train-paused-v2`、`train-resumed-v2`和三个`generate-*-v2`的新运行目录（将包内同名JSON证据复制到别处保存），再传`--root . --out my-recovery-check`。不要覆盖已有证据；更方便的是另建空工作目录，复制源码与数据后运行这些命令。

## 7. 把完整实验和资源边界写清

完整方案在 [training-design.md](training-design.md)：三种路由、三种学习率倍率、共享/复制/独立KV架构、三个seed和CPU至8GPU。单进程CPU与单CUDA入口已实现；DDP和专家并行是带损失、通信和恢复合同的扩展设计，目前没有`torchrun`入口。GPU训练和三个seed各1000步未执行，没有相应曲线。

默认完整单进程命令为`python -B train.py --data my-data --out my-training`：1000更新、batch32、每100步验证/保存。单GPU在同一命令上显式加`--device cuda --precision bf16`，程序检查支持情况；不支持BF16时选FP32。先完成CPU诊断，再决定是否运行完整训练。

FP32参数、梯度、两份Adam动量共8814080字节；当前BF16自动混合精度仍保留FP32参数与优化器状态，没有另加一份FP32主权重。batch32×256位置时，共享/复制K/V分别4/8MiB，单层注意力分数矩阵32MiB。这些是公式项，未包括所有激活、自动求导保存值、临时空间和分配器，不能相加后承诺“总共只需这些内存”。

## 8. 六个自查问题

<details><summary>1. 回收后接收了更多词元，就一定答得更准吗？</summary>
不一定。新专家并非原第一选择，接收数和最终任务分数需要分别统计。总槽位不足时回收也不能消除全部丢弃。
</details>

<details><summary>2. 为什么模型不用“先看完一批再回收”的函数？</summary>
后方偏好会改变空位，前方词元的分配可能随未来内容改变。模型采用逐样本、逐有效位置的因果规则，整批函数只作为另一种分配练习。
</details>

<details><summary>3. 两层的原始K相同，能直接合并缓存吗？</summary>
还要核对键归一化、位置变换、数据类型和保存形式。本实验把组内这些变换也共享；逐层归一化参数可不同时，直接合并会改变结果。
</details>

<details><summary>4. 连续6步和先训练2步再训练4步为什么可能不一样？</summary>
学习率总计划、优化器动量、样本顺序、随机数和路由位置都可能改变。本实验保持6步计划，在第2步仅保存暂停，再恢复全部状态。
</details>

<details><summary>5. 只给可解析答案计算准确率有什么问题？</summary>
模型会因无法解析而逃离分母，分数被抬高。当前6题均不能解析，所以准确率和解析率都为0，不能删掉这些题。
</details>

<details><summary>6. 四层缩成两组，整个训练内存就减半了吗？</summary>
只在相同形状和精度下把这部分缓存减半。权重、梯度、优化器、激活及临时缓冲并不因此全部减半。
</details>
