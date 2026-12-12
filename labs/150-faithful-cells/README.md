# Lab150：卡片上改了一个字，模型会照着抄吗

图片写着`BXTA 27`，更熟悉的词却是`BETA`。这个实验让模型只看原创像素，分别输出逐格文字和带行列的JSON，检查它是否保留改动、前导0与重复单元格。

当前包含数据、协议、目标/草稿训练、完整检查点、普通/草稿生成恢复、独立评分与文件读取审计。已运行的是短CPU诊断；完整三种子学习、GPU方案及正式站点集成仍按设计推进。短训练的24条实际输出均未达到严格格式或整卡正确，不能把流程通过写成模型学会识字。

## 先看图片与答案

[字形图集](data-v1/visuals/glyphs.png)按A–Z、0–9排列；[分层样例](data-v1/visuals/samples.png)包含改字、改数量、重复、空格、遮挡、测试间距及无字控制。36个5×7字形由本书逐个定义，未下载字体或借用论文截图。

512个世界生成3856张160×48灰度图片；每图READ/CELLS两模式，共7712条任务。训练/验证/测试分别3856/776/3080任务；同世界所有变体和A/B间距固定在同一划分。测试B只是字距变化，不能称未见字体。

READ按六格行主序用`|`分隔，例如`BETA 07|ALFA 01|GAMA 12|NOVA 34|RIVA 55|SORA 99`。空格写`_`，整格文字遮挡写`?`。CELLS的每项为`[row,col,label,quantity]`，数量始终两字符字符串。格式、坐标、可见文字和EOS各有自己的检查条件。

`public/`只有图像、哈希身份与任务模式；`private/`包含世界、变体操作和真值，供训练选择/独立评分使用。训练/生成/评分的实际读取已按角色记录，三个越界打开探针被拒绝；这仅覆盖采用路径和指定数据目录，不是通用操作系统沙箱。生成器与oracle不共享答案序列化或渲染函数，字形常量则是共同的输入规范。

## 运行已实现的核心

完整流程用到 PyTorch、Pillow 和 NumPy。检查点程序会把张量转成数组再计算摘要。在独立环境准备 CPU 依赖，安装时需要联网。先装 CPU 版 PyTorch，第二条命令会沿用已匹配的版本。检查输出应包含 `[0 1 2]`。

~~~sh
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python -c "import torch, numpy; print(torch.arange(3).numpy())"
~~~

从本目录启动下列实验。数据、模型和字体均不需要另外下载。每次运行使用一个新输出目录。

```powershell
python -B build-data.py --out data-new
python -B check-data.py --data data-new --out data-check-new
python -B check-protocol.py --data data-new --out protocol-new
python -B check-model.py --out model-new
python -B check-targets.py --data data-new --out targets-new
python -B estimate.py --out estimates-new
```

先等生成进程退出成功，再启动校验。`manifest.json`是生成流程最后写入的文件；仅看到图片目录不代表生成已经结束。

当前`data-v1`实际图片PNG合计1,735,288字节，未压缩像素29,614,080字节，不含清单和真值。`data-check-v2`逐像素重建3856图、独立核7712答案；`protocol-v1`遍历全部任务和两种视觉长度预算。第一次数据校验在生成结束前被提前启动而失败，维护目录保留日志，成功结果使用新输出目录。

## 小模型里的数据流

4×4像素块成为12×40个H32视觉位置，经过两层双向注意力。2×2局部合并、投影与行分隔后得到128个H64视觉位置，放入四层语言解码器。语言层Q4/KV2、每头16维，SwiGLU中间128，词表136，输入嵌入和输出头绑定；所有dropout为0。

目标200,768参数，额外两层草稿82,432。草稿只读目标第0/3层且严格在锚点之前的状态，目标冻结；mask是独立可训练向量。默认每块锚点加三个候选，权重依次0、1、exp(−1/2)、exp(−1)，零有效槽明确返回跳过信号。草稿训练须使用包含最终EOS的完整教师序列；目标CE输入则按下一词元移位，两种对齐不能混用。

默认提示151位置，最长规范目标110（含EOS），上下文上限512。合并1会有494个图像位置、517个提示位置；比较合并1/2时双方都用1024上限。它也改变参数量（未合并目标194,624），不能称计算与参数完全等量的消融。

四轴RoPE的每一对旋转维度共享同一角度。视觉行列包含行分隔，图首坐标宽高0/0、尾为20/6，图序号0；文本各轴取相同序列位置。`spatial=False`只去掉语言分支空间轴，视觉编码器仍有学习二维位置。

## 已证明与尚待证明

`model-v1`的41项检查涵盖独立RoPE/GQA参考、CE梯度、视觉参数有限差分、因果性、分块预填充、KV、padding、请求隔离及草稿目标状态边界。执行16次目标模型完成调用、5次草稿完成调用，另有嵌套视觉调用；3次求导、2个差分目标，0优化更新。这说明受检机制一致，不证明模型已学会识字。

`targets-v1`另有8项检查：独立加权草稿损失与梯度、零槽跳过，以及实际训练图片READ/CELLS两模式的FP32损失、梯度和分块一致性。该检查增加3次目标调用、2次求导，仍为0更新；没有读取测试答案或测量识别准确率。

`estimate.py`按实际参数与形状列权重、Adam和注意力/KV条件字节，不能视作训练显存峰值。完整三种子训练、目标/草稿生成一致性、0/1/7词元恢复及CPU至八卡计划见[training-design.md](training-design.md)。当前生成和评分保留原始输出与失败分母，不用清理规则把错误答案修成正确。

## 运行训练、恢复与评分

完整短流程使用新输出目录，依次等待29个命令完成，其中最后一个验证覆盖拒绝：

```powershell
python -B verify-workflow.py --data data-v1 --out workflow-new
```

这会分别验证目标和草稿的6步连续与2+4恢复、贪心/随机生成、0/1/7/跨请求13词元暂停、块内状态、评分和真实读路径。目标347个保存张量、草稿201个保存张量及其余payload在6与2+4之间精确一致；这两个计数包含优化器、最佳选点和随机状态，不是网络参数数。

主流程的24个请求各生成128词元，普通与草稿输出逐字相同。随机的两个请求在0/1/7/13暂停后也得到相同输出与采样状态；活跃前缀的KV/隐藏状态按5e-6容差核对，该次最大差为0。执行计数和计时单列，暂停后的重放与丢弃工作会增加成本。

草稿候选只经目标确认后提交。pending已选中但尚未计入输出和KV；第一个EOS必须得到目标确认。恢复时验证图像、模式、模型/数据/源码指纹，再重放已提交前缀检查KV和隐藏状态。校验值用于发现损坏，不是文件来源认证；只加载自己的检查点。

完成学习的接口默认目标1000步、每步16文档双模式，草稿500步。以下是一个种子、一个分布的命令，其余普通/反事实组与150/151/152三种子应按设计分别运行：

```powershell
python -B train.py --data data-v1 --out target-learning-150 --arm counterfactual --seed 150
python -B train.py --data data-v1 --out draft-learning-150 --stage draft --teacher target-learning-150/checkpoint.pt --arm counterfactual --seed 150
python -B generate.py --data data-v1 --out predictions-new --checkpoint draft-learning-150/checkpoint.pt --algorithm draft --limit 0 --max-tokens 256
python -B evaluate.py --data data-v1 --predictions predictions-new/predictions.jsonl --out scores-new
```

`train.py --stop-after 2`会保存完整状态；继续时用同一计划的`--resume .../checkpoint.pt`和新输出目录。`generate.py --stop-after-tokens 7`按所有已提交输出词元暂停，恢复也用`--resume`。`--limit 0`表示全部测试请求；缺失或未完成的预期请求仍进入评分失败分母。

生成默认从验证集选出的最佳目标/草稿权重开始。目标训练按有效词元总数聚合微批，CELLS答案更长，双模式数相同不等于损失权重相同。短诊断使用1文档/步、1验证文档及12词元验证预算，与完整方案明确分开，不能用其0分或损失变化推断完整学习上限。

检查点张量保留在本地，不包含在分发包；包内命令可重新产生它们。完整CPU流程通过仍不表示GPU执行或性能收益已验证。草稿尚未学好时可能几乎每块都拒绝，额外前向只会增加工作；原始输出、调用数和失败记录均保留。

来源和采用差异见[SOURCES.md](SOURCES.md)，许可见[LICENSE.md](LICENSE.md)。
