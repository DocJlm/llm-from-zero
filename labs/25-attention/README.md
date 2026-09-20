# Lab25：序列状态与单头因果 Attention

使用 Python 3.10 或更新版本的标准库。输入全部是原创的三个符号、短向量与手设矩阵，无外部数据、权重、GPU、付费 API 或第三方依赖。它计算真实的向量结果，但不训练语言能力。

配套章节：第六编601“从bigram、循环状态走向Attention”、602“单头因果Attention”。

## 运行

从仓库根目录执行：

```bash
python -X utf8 labs/25-attention/attention.py --out labs/25-attention/runs/first
python -X utf8 labs/25-attention/check_examples.py
```

`--out` 必填，是报告目录；程序写入 `report.json`。报告记录 Python 版本、程序SHA256、实际算术结果，不含伪训练日志。不要把用户可修改的运行目录作为测量依据，随书保留的维护检查结果在 `validation/default/report.json`。

## 读报告

| 字段 | 计算内容 | 预期观察 |
|---|---|---|
| sequence | bigram查表、同参数RNN递推、固定两类输出头 | AC和BC的bigram相同；标量RNN最后状态约为±0.363399 |
| causal | Q/K/V、缩放分数、allowed、权重、输出 | 权重每行和为1，未来位置权重严格为0 |
| future_input_change | 把最后输入改成[10,-5] | 正确因果前两行不变；无mask版本会变化 |
| bad_preprocessing_* | 先加入下一行再计算因果Attention | 第1行也受原始第2行变化影响，证明上游泄漏 |
| finite_difference_* | 估计前面输出对未来输入的导数 | 因果0，无mask非零 |
| wrong_mask | 分数置0、softmax后直接清零 | 前者仍读未来；后者权重和不足1 |
| label_alignment | 同一复制策略用两种标签评分 | 同位标签NLL约0.0000908，正确错位标签约10.0000908 |
| permuted_prefix | 交换前两个输入，最后查询不变 | 本单层无位置实验的最后输出不变 |

`scaled_scores` 保存遮挡前的有限分数，`allowed` 单独说明可见位置；没有把负无穷写成非标准 JSON 数字。真实 softmax 内部确实把非法项置为 `-math.inf`。

## 手算依据

X=[[1,0],[0,1],[1,1]]；WQ=WK为2维单位矩阵；WV=diag(2,4)。第0行仅能读取V0，所以输出[2,0]。第1行两个候选的权重比例为1:exp(1/√2)，给出[0.6604769013,2.6790461973]。第2行权重比例为1:1:exp(1/√2)，输出[1.5034898435,3.0069796870]。

测试使用这些闭式比例、常值V不变、凸组合边界、因果前缀等性质独立核对，不以“重新调用同一函数得到同一结果”充当正确性证明。22项检查全部可在CPU上快速执行。报告的数值是程序实际计算，未调用PyTorch作为隐藏实现。

## 可以改变什么

1. 将标量RNN递归权重0.5改为0，确认历史消失；改为其他值时先手算两步，再解释结果。
2. 改动未来行不同分量，检查前面的因果输出保持不变。改动当前位置则允许改变当前输出。
3. 把WV改为2×3矩阵，确认输出宽度变成3；Q、K的宽度仍需一致。
4. 用同一个值向量填满V：不论合法权重如何分布，每一行输出都应等于这个值。
5. 扩大序列长度，观察Python列表分数表的格子数按长度平方增长。这里不做GPU速度或显存外推。

## 常见错误与边界

`Matrix inner dimensions differ` 表示矩阵形状不匹配；`Every position is masked` 表示该行没有合法归一化对象。mask前输入、标签错位以及mask本身都要检查。允许对角线的原因是当前输入已知，它用于预测下一token。

没有多头、位置编码、残差、归一化、输出投影、自动求导和完整模型训练。`rnn_states` 为单层单方向，`attend` 限定方形自注意力。丢弃率为0，没有采样随机性。完整attention函数不是nanoGPT类的逐行复制，只落实其所用的标准点积机制。

来源固定版本与逐页研究范围在 `research/reading/attention-primary.md` 及 `research/manifests/attention-*.json`。后续扩展需要重新考虑批维、padding、缓存查询位置与训练检查；本实验的功能范围不暗含这些能力已完成。
