# Lab 28：残差、归一化与完整微型解码器

这个原创实验把七个教学词符、位置向量、两个 Pre-Norm block 和词表投影接成完整的 PyTorch 模型。模型随机初始化，只做前向与反向检查，不更新权重；报告中的 NLL 不代表训练成果或模型能力。

## 运行

在仓库根目录运行。依赖锁定 PyTorch 2.8.0+cpu，参考 Python 3.12.10。已有兼容环境可以直接运行：

```bash
python -m pip install -r labs/28-transformer-block/requirements.txt
python labs/28-transformer-block/decoder.py --out labs/28-transformer-block/runs/first
python labs/28-transformer-block/check_examples.py
```

无需 GPU、下载模型、分词器、付费 API 或外部数据。报告写入 `--out` 指定目录下的 `report.json`。固定随机种子20260920、CPU单线程、float64计算以及确定性算法；不声称跨软件版本或后端逐位一致。

## 数据与模型约定

词表由本实验直接定义：`0:<bos> 1:我 2:你 3:学 4:AI 5:。 6:<eos>`。两条原创完整序列分别是 `[0,1,3,4,6]` 和 `[0,2,3,4,6]`，不经过字符串分词/UTF-8字节解码。输入去掉最后一项，标签去掉第一项。模型与损失内部不再错位。

默认宽度8，2个注意力头，FFN宽度32，2个block，最大位置数8。各block采用两次 `x + sublayer(norm(x))`，最后另加LayerNorm和无偏移词表投影。所有归一化只沿最后一个特征维计算，eps为1e-5。FFN采用精确GELU。无dropout、无KV缓存、无padding注意力协议、无训练循环。标签`-100`仅用于忽略损失项；全为忽略标签时明确报错。

线性层和嵌入表用标准差0.1的随机正态初始化，线性偏移置零，LayerNorm缩放/偏移为1/0。初始化按PyTorch默认float32产生参数后转换为float64计算。这是固定的教学配置，不是nanoGPT初始化配方。

## 预期观察

默认参考运行的主要数值如下，完整精度与脚本SHA在 `validation/default/report.json`：

| 项目 | 参考结果 |
|---|---:|
| `[1,2,3]`的LayerNorm | `[-1.224735686,0,1.224735686]` |
| 同一输入的RMSNorm | `[0.462909554,0.925819108,1.388728662]` |
| 错误时间轴归一化导致过去位置最大变化 | `0.923480767` |
| 零修改分支的Pre-Norm block与输入差异 | `0` |
| 零修改分支的Post-Norm block与输入差异 | `2.527517593` |
| logits形状 | `[2,4,7]` |
| 未训练模型8个有效标签的平均NLL | `2.190277530` nats |
| 均匀七分类的NLL | `ln(7)=1.945910149` nats |
| 改变位置3以后，之前位置logits最大变化 | `0` |
| 位置3自身的logits最大变化 | `0.420033376` |
| 位置1单个logit对未来隐藏输入的梯度 | `0` |
| 不共享/共享词表权重的唯一参数数目 | `1936 / 1880` |
| 反向后参数未改变 | `true` |

`parameter_budget`是公式清单；注意不能把其中的“每block子项”和“blocks总计”重复相加。总量只加两张嵌入表、全部blocks、最终归一化及额外输出头。

## 检查范围

`check_examples.py`执行24项检查，包括手算方差、较大eps位置反例、常数输入、与PyTorch归一化对照、平移及缩放边界、错误时间轴泄漏、残差梯度抵消、零分支Pre/Post差异、标量erf独立复算GELU FFN、逐位置共享、标签布局、逐模块参数清单、参数对象共享、前缀干预、未来/跨样本梯度、完整模型一个权重的有限差分、已知概率的CE和忽略分母、反向不更新权重及输入契约错误。

结构检查不是模型能力评测。报告没有吞吐量、显存、训练曲线或大模型资源推算，也不使用随机输出冒充中文助手回答。

## 可继续做的对照

1. `Config(layers=3)`应增加872个参数；比较形状与因果检查是否仍成立。
2. 显式开启`tie_weights=True`，检查对象身份、唯一参数计数和前向形状。
3. 在独立副本中误把LayerNorm轴设为`(T,C)`，观察哪一个前缀干预测试首先失败。
4. 保持全部形状不变，将普通FFN改为预算接近的SwiGLU，再重新列参数表；实验尚未训练，不能凭随机NLL高低判断结构优劣。

## 来源与实现边界

公式依据LayerNorm、RMSNorm、残差和Pre-LN原论文。模型结构与固定nanoGPT提交`3adf61e154c3fe3fca428ad6bc3818b27a3b8291`的`model.py`进行对照，实验代码独立编写，使用不同初始化、默认不共享权重、全部位置输出及显式注意力。上游代码没有在本实验运行；原文实际阅读范围与SHA记录在 `research/reading/transformer-block-primary.md` 和对应manifest。
