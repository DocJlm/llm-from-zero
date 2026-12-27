# 能把两种求导结果放在一起比吗

本次以作者 `c40aad17c` 为起点，逐篇复读[第 403 课](../../docs/zh-cn/course/04-neural-networks/autograd.md)与[第 1001 课](../../docs/zh-cn/course/10-finetuning/choosing-adaptation.md)完整 Markdown，含各六道题和解答。新增两个对照，明确第 403 课第一题指向开头的复合函数，补上列表示范中的变量名。正文版本及九段程序的输出见[记录](two-gradients-20261227.json)。

## 403 · 改动 x 时，第二个平方项跟不跟着动

这节先用分支算式对照中心差分，后面又介绍断开一条路径。两段合起来会有一个新问题。学员直接拿前面的检查程序去检验后面的 `detach()`，很可能得到 8，误以为反传给的 4 算错了。

[新增试算](../../docs/zh-cn/course/04-neural-networks/autograd.md#hold-one-branch)明确写出两种函数。运行正文七段程序，检查前向和反向的 49、14、42，分支汇合 140，梯度累积 4、8、4、4，断图与复制，更新后 3.093125 及上游梯度。又直接以 PyTorch 做两轮差分。在 2 的左右重新计算并断开第二项，差分约为 8。在中心先固定第二项，两侧沿用它，差分约为 4。步长 0.01 和 0.001 均如此。

原文链接采用 PyTorch 2.8。复核 [detach 的共享存储](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.detach.html)、[clone 的可微性](https://docs.pytorch.org/docs/2.8/generated/torch.clone.html)、[backward 的梯度累积](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.backward.html)和 [no_grad 的创建例外](https://docs.pytorch.org/docs/2.8/generated/torch.no_grad.html)。本次 CPU 运行环境以结果文件为准，不替代原稿对其他版本的检查。

## 1001 · 分母能影响更新方向吗

[两种平均](../../docs/zh-cn/course/10-finetuning/choosing-adaptation.md#two-averages)把容易混淆的事分开。固定分子只换一个正分母只会缩放梯度。把两条长短不一的记录各求均值再平均，会改变目标之间的相对权重。本例用一个共享参数控制六个位置。它和第三题都用 2、4 这两个长度，目标概率和结束约定不同。

| 权重 | 甲所占比例 | 对 w 的导数 | 正学习率普通梯度下降 |
| --- | ---: | ---: | --- |
| 每个位置同权 | 1/3 | 1/15 | 减小 |
| 每条回答同权 | 1/2 | −1/10 | 增大 |

正文两段程序分别得到回答和整段平均损失 0.340550、0.986735，以及 3600、14400、45。另用[逐项二元损失](https://docs.pytorch.org/docs/2.8/generated/torch.nn.BCEWithLogitsLoss.html)独立算上表。在同一参数点，一次反传和分两次累加均与解析解相符，绝对误差低于 1e−14。没有用两个训练步骤代替一次更新，也未测真实助手行为。

按原文定位复核 [TAPT 的训练划分](https://aclanthology.org/2020.acl-main.740.pdf#page=5)及 [LIMA 的训练轮次与检查点选择](https://arxiv.org/pdf/2305.11206v1#page=4)，不扩大论文阅读范围。回链[手册练习](../../docs/zh-cn/course/01-understanding-models/prompt-retrieval-finetuning.md#handbook-budget)供比较检索与输入。四节入门课的另一次复算见[原记录](opening-cases-20261227.md)。

在相同环境用 `python -B -X utf8 research/first-edition-review/two-gradients-20261227.py` 复核。[程序](two-gradients-20261227.py)只运行这两份已审定摘要对应的正文示例。如调整代码、换行或解释文字，应重新读稿再核对摘要。
