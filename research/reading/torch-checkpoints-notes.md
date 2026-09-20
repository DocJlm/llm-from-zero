# 410–411 / Lab 16：实际资料范围与制作记录

本批范围仅两篇新正文、Lab 16 与本记录组。内容按大模型课程依赖独立组织；没有从 easy-vibe 移植选题或案例，没有把 API 文档中的原论文链接登记为已读。

## 一手资料实际阅读

以下版本均为 PyTorch 2.8。网页阅读不虚记 Git commit；固定版本 URL 与本地 2.8.0+cpu 源码共同核对实现。

1. [Dropout](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Dropout.html)：完整 API 主体、参数、shape、例子。训练逐元素 Bernoulli 掩码和 1/(1-p) 缩放，eval 恒等。文档关联 Dropout 论文未读；没有声明完整论文调研。
2. [BatchNorm1d](https://docs.pytorch.org/docs/2.8/generated/torch.nn.BatchNorm1d.html)：完整 API 主体、归一化公式、参数、shape、例子。特别核对训练前向 biased variance 与 running_var 的 unbiased observation；momentum 为新批统计权重；track_running_stats=False 的 eval 行为。关联 BN 论文未读。
3. [Autograd mechanics](https://docs.pytorch.org/docs/2.8/notes/autograd.html)：本批重点实际读“Locally disabling gradient computation”下 requires_grad、Grad Modes、No-grad、Inference Mode、Evaluation Mode（约 L149–199），eval 结尾另开页核至 L199。还读到前置部分与邻接说明，但不标整篇完整通读；首次工具输出有局部截断，未将其计入已读。章节不深入 inference_mode 限制或复数求导。
4. [torch.load](https://docs.pytorch.org/docs/2.8/generated/torch.load.html)：完整 API 主体、参数、安全提示、示例（约 L66–141）。weights_only=True 默认值、map_location、受限类型和只加载可信来源；没有执行不安全 pickle 案例。
5. [Serialization semantics](https://docs.pytorch.org/docs/2.8/notes/serialization.html)：实际 L138–354，包括 storage/view 注意、Module state_dict、ZIP 格式、FakeTensor 摘要、weights_only 及 allowlist/环境变量、部分 TorchScript 说明。写作使用 state_dict 与 weights_only 部分；不将整篇记全读，不宣称验证 ZIP 内部格式。受限加载不等于“文件里只能有模型权重”。
6. [Reproducibility](https://docs.pytorch.org/docs/2.8/notes/randomness.html)：完整技术正文 L66–157，包含版本/平台边界、Torch/Python/NumPy RNG、CUDA 非确定性、未初始化内存、DataLoader worker 初始化。CUDA 段只读不运行。本批验证仅 CPU。
7. [torch.utils.data](https://docs.pytorch.org/docs/2.8/data.html)：本批复核 Data Loading Order、自动 batching 与 single-process 小节 L115–201；页面其他范围沿用 407 的实际阅读记录，不新增整页通读数。首次打开前段有工具截断，未标那些遗漏行已读。
8. [Optimizer.load_state_dict](https://docs.pytorch.org/docs/2.8/generated/torch.optim.Optimizer.load_state_dict.html)：网页只确认入口；本地完整 docstring 和函数实现实际读完，详见下文。不能把网页入口算全文。

安装条件沿用 `torch-foundations-*` 已核实的 PyTorch 历史版本 CPU 安装与 NumPy 2.5.3 Requires-Python 条件；本批没有装包。环境为 Python 3.12.10 / torch 2.8.0+cpu / NumPy 2.5.3。

## 实际阅读的本地源码

从已安装 torch 2.8.0+cpu 使用 inspect.getsource 读取下列完整函数，不声称读完整文件：

- `nn.Module.train`、`nn.Module.eval`：递归设置子模块 training；不修改 requires_grad。
- `nn.Dropout.forward`：将 self.training 传给 functional.dropout。
- `_NormBase.reset_running_stats`：running_mean=0、running_var=1、num_batches_tracked=0。
- `_BatchNorm.forward`：训练计数、固定/累计统计权重、bn_training 判断、buffers 传入条件及 functional.batch_norm 调用；底层 C++ kernel 未读。
- `_BaseDataLoaderIter.__init__`：初始化 sampler iterator 后，使用 loader.generator 抽 base seed；因此 workers=0 也需防止迭代器构造挤占 Dropout RNG。本例隔离 generator，并保存其状态。
- `Optimizer.load_state_dict` 完整函数及 docstring：需先构造 scheduler；参数状态按组与位置映射，名字不自动改配；字典浅复制、参数组深复制、state tensor 传给 cast。程序真实测试发现同一 decoded checkpoint 反复用于对照时动量 tensor 可被后续更新影响，因此每次 restore 主动 deepcopy。
- `torch.get_rng_state`、`torch.set_rng_state` 完整 docstring：本例保存的是 CPU default generator 的 ByteTensor 状态。

SGD 单张量更新与 StepLR 实现复用 409 已读范围，见 `torch-optimization-notes.md`，不重复累加通读数量。

## 教学组织与数值口径

410 先让相同输入在 Dropout 下出现不同结果，再拆成两个开关：模块行为与梯度记录。BN 使用矩阵 [[1,2],[3,6]]；每列 mean=[2,4]，前向 biased variance=[1,4]，unbiased=[2,8]。momentum=.25、初始 running mean=0/var=1 后得到 [.5,1] 与 [1.25,2.75]。对比不是 BN 优劣试验。

411 延续四点练习用时回归，加两个原创验证点；输入/目标除以 5/10 是预定单位换算。训练模型 1→4→1，13 参数，float64，Dropout .25，SGD momentum .9，StepLR 每 2 更新减半。训练共 6 步，第 3 步保存正好在第二轮中间。刻意不引入生产流水线复杂度。

“连续与恢复逐步一致”只针对固定程序、环境、CPU 和操作顺序。正确验证与完全不验证的轨迹相同；错误验证只 no_grad 不 eval 会消耗 Dropout RNG。没有跨 GPU/CPU 或版本的 bitwise 承诺。

## 验证发现与已解决问题

- 实际行为检查发现同一加载状态重复使用时优化器动量污染，已经用 restore 开头 deepcopy 修正，并有重复恢复检查。
- 使用 torch.__version__ 的原对象可能引入 TorchVersion 自定义类型；保存为 str。NumPy RNG ndarray 转列表；整个结构可 weights_only=True 加载。
- 缺 scheduler 时不是第 4 步立即出现参数差异：当前 lr 来自已加载优化器，第 4 次更新后调度时机开始错位，第 5 步参数分开。报告分开登记状态首次不同与参数首次不同。
- 没有为“更漂亮的曲线”改动数据。训练 batch MSE 上下波动，验证六点下降；样本、Dropout 和参数时点均不同，不能据两列差值判断过拟合。

## 已落盘真实运行

`torch-checkpoints-run-20260919/report.json`、`history.csv`、`checkpoint-step3.pt` 是主程序实际执行输出。连续 6 步与恢复记录完全相同；四个遗漏对照的参数确实分歧。

独立 NumPy 验证器已实际复算主线 6 步、遗漏对照 12 步：MLP、ReLU、实际保存掩码、MSE、解析梯度、SGD 动量、学习率、验证值、BN 和 CSV。它不调用 Lab 的前向和反传。正式全量验证结果将在正文独立代码检查后写入 `torch-checkpoints-validation.json`。

19 组行为检查的原始输出由验证器保存。每章 6 个答案的容器计数只反映版式，数学/语义正确性需要实际人工通读与核算，不以“12 answers”输出冒充证明。

两篇正文已完整落盘并完成作者通读、公式/六题逐项核算。6 个独立 Python 块实际执行成功；19 组行为检查通过；磁盘恢复 CLI 实际完成第 4–6 步。最终结果写入 `torch-checkpoints-validation.json`。每章 6 个 details 是容器计数，答案的人工核算另行完成。

已检查已有前置 ID、同目录/跨编内链、模式与数据单位说明。正式运行文件未覆盖或改写。主程序、README、两篇正文和验证记录交接后冻结，由根代理独立审读、绘图及网站/手机验收；这些站点检查尚未由本子代理执行。没有代做共享构建，也没有公开半成品。
