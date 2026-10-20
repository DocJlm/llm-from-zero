# CPU阶段：停下来以后，下一步是否真的接上

先看一个具体检查。相同种子和数据，一次连续更新12次；另一次更新5次就写入磁盘，退出程序，再开启新进程读回并更新7次。如果只恢复模型参数，却漏了优化器或取样器，后7次很可能走上另一条路径。

本阶段用原创工程材料完成了这个对照。它只有34,784个参数、12次更新，目的是检查训练状态和计数；作者写过所有角色的短文，不把这批test称为未见科学评测。公开语料上的研究、三seed比较以及GPU/DDP仍另行完成。

## 实现约定

`model_v1.py`是两层pre-LN decoder：32维、4头、长度32，精确GELU，位置嵌入和输入嵌入；输出直接使用同一个输入嵌入矩阵。注意力代码显式遮住未来位置。词表包含256字节和3边界/填充ID，共259类，最终输出没有额外bias。

每次更新取4个长度32的随机窗口，得到128个标签；12次共呈现1536个目标。窗口可以重复，也可能跨文档，因此1536不等于看了1536个独立语料字节。流首尾的位置被随机窗口覆盖的机会还不一样，不能从副本数直接推每个目标的梯度倍数。

学习率前2次线性升到0.0003，之后按余弦降到第12次的0.00003。计算依据是计划12次的进度；中途在第5次停下不会把学习率计划改成5次。保存时记录“已完成的更新”，恢复从第6次开始。

AdamW保留一阶、二阶状态和step；采样用独立CPU发生器。完整检查点另含模型、随机状态、已完成数量、损失历史、验证历史和数据/代码/配置身份。`weights_only=True`是PyTorch加载器的受限反序列化选项，它可以加载由张量和基本类型组成的完整训练状态；这和“文件里只有模型权重”不是一回事。

## 运行自己的连续与恢复对照

在已有PyTorch环境中执行，不需要下载预训练权重。先按主README准备并独立验证`results/my-data`。下面在项目根执行，所有输出目录都必须不存在：

~~~powershell
$lab121DataSha = (Get-FileHash 'labs/121-small-lm-project/results/my-data/manifest.json' -Algorithm SHA256).Hash.ToLowerInvariant()
python -X utf8 labs/121-small-lm-project/train_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --output labs/121-small-lm-project/results/my-continuous
python -X utf8 labs/121-small-lm-project/train_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --output labs/121-small-lm-project/results/my-prefix --stop-after 5
~~~

把第5次检查点的SHA和文件一起保存。它的旁侧JSON也记录了写入时的身份。下次恢复要使用先前保存的预期值；若文件来源不可信，重新给当前文件算一次SHA并不能证明来源可信。

~~~powershell
$lab121CheckpointSha = (Get-Content 'labs/121-small-lm-project/results/my-prefix/checkpoint-000005.json' -Raw | ConvertFrom-Json).sha256
python -X utf8 labs/121-small-lm-project/train_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --output labs/121-small-lm-project/results/my-resumed --resume labs/121-small-lm-project/results/my-prefix/checkpoint-000005.pt --resume-sha256 $lab121CheckpointSha
python -X utf8 labs/121-small-lm-project/train_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --output labs/121-small-lm-project/results/my-dedup --condition dedup
~~~

再运行针对本原创fixture的审计。它还包含已知字节计数与基线分母断言，所以不能不改合同就拿去声称任意新语料也已验收：

~~~powershell
python -X utf8 labs/121-small-lm-project/audit_cpu_v1.py --prepared labs/121-small-lm-project/results/my-data --expected-manifest-sha256 $lab121DataSha --continuous labs/121-small-lm-project/results/my-continuous --prefix labs/121-small-lm-project/results/my-prefix --resumed labs/121-small-lm-project/results/my-resumed --dedup labs/121-small-lm-project/results/my-dedup --output labs/121-small-lm-project/results/my-cpu-audit
~~~

更改代码、环境、材料或模型条件后恢复会被拒绝。保留旧输出，另起新的实验版本；程序目前只执行CPU机制档，不会把研究配置自动转成GPU运行。

## 这次实际核对了什么

参考结果在`results/cpu-stage-v1/`，完整命令与stdout/stderr、执行前源清单、每段源码快照、十个检查点和独立审计均保留。

五个前置检查方法覆盖两档模型的实际参数数、输入输出权重共享结构、未来token扰动与未来位置梯度、学习率端点、Unicode字节/EOS计数及采样器状态。较大研究配置只在CPU实例化核参数数，没有训练该模型或测GPU。

四段实际优化分别为12、5、7、12次，合计36次、4608个目标呈现。恢复段的run.json保留完整12步历史，但`new_updates=7`；统计工作量时不能把它重复算成12次。

连续与恢复的十类状态逐项相同，包括参数、优化器、历史和随机源；下一批起点均为1442、626、3714、1354。两个检查点压缩文件的SHA可以不同，这次比较的是加载后的状态与行为，不声称归档文件逐字节相同。

九类拒绝包括数据/条件/seed/代码身份不符、检查点SHA不符、只有权重、步数倒退、输出已存在、准备文件被改动。审计还从保存参数直接按另一套算式计算一个验证文档前8位置的全部层，logits最大绝对差约9.55e−8，逐字节NLL差约4.43e−8。这个局部检查不是整个模型所有输入的数学证明。

## 损失要和简单办法一起读

评估逐文档切块，每字节与EOS恰好作一次标签；较后块重新开始有限上下文。字节NLL除以字节数及ln2得到bpb，EOS另列，不用平均批均值冒充完整材料指标。

共同unigram基线只统计规范train-dedup的2827个字节和16个EOS，对259类各加1，所以分母是3102。它不看验证/测试频数；BOS/PAD没有观察计数但仍有平滑概率。以下是工程记录中的bpb，值越低表示本材料标签得到的总负对数概率越小：

| 条件 | 验证765字节 | 工程test 747字节 |
| --- | ---: | ---: |
| uniform259 | 8.016808 | 8.016808 |
| 共用unigram | 5.823481 | 5.821051 |
| retain，seed17，12更新 | 7.895443 | 7.912287 |
| dedup，seed17，12更新 | 7.898036 | 7.912728 |

这次短程模型仍落后于简单频率基线。两臂差值很小，且只有一个种子、人工材料与很短训练，不能据此说去重有益或有害。训练每步取的窗口不同，首尾train loss也不是同一批目标的前后测量。CPU工程结果只负责暴露实现、恢复和计量问题，完整研究仍须完成。
