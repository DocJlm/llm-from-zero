# 一次推理请求：PyTorch 模块模式与梯度模式

2026-09-21。有限来源补读，服务 13.01 推理请求讲解。固定 PyTorch `v2.8.0`，提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7`；不是当前最新版声明。未导入 torch、加载模型、运行示例、安装依赖或执行实验。

## 先排重

已核对 `research/reading/training-systems-memory-primary-notes.md`、`training-systems-memory-reading-ledger.json` 中 autograd 来源条目，以及 `training-systems-memory-acquisition.json` 的版本与 acquisition 记录。沿用其固定提交，不再次核对发布页。旧 acquisition 的 `acquired_not_read` 是获取时状态，实际已读范围以 reading ledger 为准，不能拿两者的时间差重复计数。

旧 ledger 已读 `autograd.rst` 1–95、166–373、752–899 行，其中包括本次需要的梯度模式与 eval 文档。本次重新显示并阅读 166–336 行，属于重读；不计作全项目新增阅读。直接复用原缓存，当前 SHA-256 与原台账一致。已用文件名检索排查 `.references/`，未找到已有 `module.py`、`grad_mode.py` 源码缓存，因此仅补取这两个固定版本文件。

## 来源、校验与真实阅读范围

行号均为固定源码的一基、闭区间。下载完整文件不表示通读完整文件。

| 本地路径 | 文件规模 | SHA-256 | 本次已读范围与状态 |
|---|---|---|---|
| `.references/training-systems-memory/source/docs/source/notes/autograd.rst` | 47,444 bytes；1,011 行 | `79b6775c349d0ba2815873e3eff510c3693da43c3bb1400331ab96f3b00261bd` | 166–336：requires_grad、三种 grad mode 与 evaluation mode；重读已有范围 |
| `.references/inference-request-lifecycle/pytorch-module.py` | 126,775 bytes；3,034 行 | `0cb24956454199a46e8fc37a7cce4fc1cff52130f25fb6eb052745e9eca89067` | 2867–2909：完整 `train` 2867–2887、完整 `eval` 2889–2905；末尾仅看见下一方法开头，不计 `requires_grad_` 已读 |
| `.references/inference-request-lifecycle/pytorch-grad_mode.py` | 13,318 bytes；404 行 | `1347d413ee8e7753a8c0c0ccaffc66496391cd8608991f5f2d551d0ff2af16d9` | 21–87：完整 `no_grad` 类；212–298：完整 `inference_mode` 类及两个紧邻辅助函数 |

固定来源 URL：

- [autograd.rst 原始来源](https://raw.githubusercontent.com/pytorch/pytorch/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst)
- [module.py 原始来源](https://raw.githubusercontent.com/pytorch/pytorch/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/modules/module.py)
- [grad_mode.py 原始来源](https://raw.githubusercontent.com/pytorch/pytorch/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/grad_mode.py)

## 教学事实与可采用表述

**先问“层怎样工作”，再问“是否为反向留下记录”。** `train(mode)` 检查布尔参数，设置 `self.training`，对每个子模块递归调用 `train(mode)`；`eval()` 返回 `self.train(False)`。这两个完整方法没有切换梯度模式。eval 对具体层有无影响取决于该层实现；官方举例为 Dropout、BatchNorm。可写：“把模型切到评估模式，处理那些训练与评估行为不同的层；这一步本身不关闭自动求导。”不要写成 eval 冻结参数、自动禁图或保证所有输出固定。[train/eval 完整实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/modules/module.py#L2867-L2905)

**`no_grad()` 不会替读者调用 `model.eval()`。** 完整类在进入时保存当前 `torch.is_grad_enabled()`，调用 `torch.set_grad_enabled(False)`，退出时恢复先前状态；其作用域是当前线程。普通计算因此不建立反向图，不会改掉模型的 `training` 标志，也不是把现有参数的 `requires_grad` 永久设为 False。文档还有两个教学边界：带 `requires_grad` 参数的新建张量工厂函数不受这一模式影响；此 API 不关闭 forward-mode AD。主线可以只讲普通反向自动求导，把边界放进拓展，不把“所有张量一定 requires_grad=False”教成无条件规则。[no_grad 完整类](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/grad_mode.py#L21-L85)

**`inference_mode()` 可作为后续优化，但不能当成 `no_grad()` 的无条件同义词。** 本轮读完 Python 类及其辅助入口，看到上下文交给 `torch._C._InferenceMode`；没有进一步审计 C++。官方说明它还避免 view tracking、version counter bumps，并关闭 forward-mode AD。其新建张量后续用于需要自动求导记录的计算存在限制；主线若采用，应交代这是纯推理边界。不能据官方性能描述宣称本项目已经测到更快或少用多少内存。[完整 Python 类](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/grad_mode.py#L212-L286)；[梯度模式与限制文档](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/notes/autograd.rst#L217-L336)

**第三个问题是“怎样从候选 token 中选下一项”。** eval、no_grad 和 inference_mode 都不是生成策略开关；它们本身没有规定贪心、采样、温度、top-k 或 top-p。章节应将“层的评估行为”“自动求导记录”“下一 token 的选择”分别说明。若选择随机采样，即便模型处于 eval 且关闭梯度记录，也不能据此保证每次生成相同。采样分支及随机性事实由本轮 Transformers generation 来源阅读支撑；本 PyTorch 子任务没有新增阅读或验证该分支，更没有实测确定性。

## 未覆盖与交接

未通读 `Module` 整类、其余梯度模式实现、Dropout/BatchNorm 具体 forward、C++ autograd/inference engine、随机数生成器或确定性算法；未扩展新网页全文审计。没有新模型输出、训练日志、性能数据或硬件结论。文档重读范围为 171 行；两个新文件实际显示并阅读 197 行，其中完整目标实现为 train/eval、no_grad、inference_mode 与后者两个辅助函数，绝不计作两个文件全文已读。

只新增本笔记与两个 `.references/inference-request-lifecycle/pytorch-*` 来源缓存；未修改上游内容、旧台账、课程正文或实验。来源缓存按项目约定不提交。
