# 412–413 / Lab 17：一手核查与交付范围

本批只制作训练排错与 CPU→设备迁移两章、Lab 17 及本记录组。410/411 等既有内容保持冻结。案例来自本课程原先自写的九条中文练习请求，实验与解释独立设计；没有沿用 easy-vibe 的选题或内容。

## 实际阅读范围

固定 PyTorch 2.8 文档，与安装的 2.8.0+cpu 接口相互核对。以下是实际读到的范围，网页入口、截断段和未执行分支单独说明。

1. [Numerical accuracy](https://docs.pytorch.org/docs/2.8/notes/numerical_accuracy.html)：完整读 L68–96 的浮点/跨平台、批计算、极值、非有限数和病态矩阵开头；第一次打开 L79 以后存在工具截断，随后重开补到 L96。第一次输出还实际读了 L106–165 的低精度/AMD 特定段，但本批不使用、不运行。没有把全文或遗漏 L97–105 标作已读。
2. [CUDA semantics](https://docs.pytorch.org/docs/2.8/notes/cuda.html)：设备语义 L70–108、TF32 L109–160、FP16 示例与相关邻接段 L161–211；重点完整读 Asynchronous execution L212–228。还读了返回输出包含的 streams L229–260，但章节不教多 stream，不表示完整 CUDA 文档已读。
3. [MPS backend](https://docs.pytorch.org/docs/2.8/notes/mps.html)：完整技术正文 L66–98，含 available/built 区分、设备上 Tensor 和 Module 的使用。未运行 MPS 示例；当前后端不可用。
4. [Autograd: debugging and anomaly detection](https://docs.pytorch.org/docs/2.8/autograd.html#debugging-and-anomaly-detection)：完整小节 L343–418，含 detect_anomaly、set_detect_anomaly 和自定义 Function 报错例。阅读返回的 graph 导语等 L421–458 不作为整节完整通读。正式实验使用 sqrt 的标准反向产生 NaN，不照搬文档自定义 Function。
5. [Tensor.to](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.to.html)：完整 API 主体 L66–123 与本地完整 docstring，含返回对象/复制、整数转换、non_blocking、copy；本章不实验异步内存拷贝。
6. [cuda.synchronize](https://docs.pytorch.org/docs/2.8/generated/torch.cuda.synchronize.html)、[mps.synchronize](https://docs.pytorch.org/docs/2.8/generated/torch.mps.synchronize.html)：网页只确认入口；实际读了本地两者完整 docstring。CUDA docstring 明确设备及所有流 kernel 完成等待，MPS 说明所有流等待。底层实现与 GPU 行为未执行。

本地实际使用 inspect/docstring 读取：

- `Tensor.to`、`Module.to` 完整 docstring，包括 Module 原地修改、只转换浮点/复数参数与 buffer 的 dtype、整数 buffer 只搬 device。
- `Module.cuda` 完整 docstring：迁移可能改变参数/缓冲区对象，先迁移再构造 optimizer。
- `torch.isfinite` 完整 docstring：NaN、正负 inf 的判定，以及复数条件。正文只用实数。
- `nn.utils.clip_grad_norm_` 完整实现及 docstring。
- `clip_grad._clip_grads_with_norm_` 完整实现及 docstring，明确 `max_norm/(total_norm+1e-6)`，上限 clamp 为 1；底层 foreach/C++ 及 _get_total_norm 函数本批未读，不记为完整底层实现。

SGD、CE、ReLU、状态恢复与随机性资料复用 408–411 和更早实际记录，不新增原始论文通读计数。没有把“随机标签可记忆”的演示归为阅读过泛化论文；结论来自当前原创 ID 线性模型的直接可检查构造与真实训练。

## 官方文档核查中发现的局部问题

2.8 Numerical accuracy 的 L76 写 `A.sum(-1)[0]` 与 `A[:,0].sum()` 作为同一数学计算的不同执行方式。一般二维矩阵中，前者是第一行之和，后者是第一列之和，本来就不相同，疑为例子中的索引笔误。本项目不复用这个例子；只采用独立手算与相同 CPU 初值的前向/梯度比较。此观察不能推为整篇文档失效。

## 数据、设计与边界

九条请求、类顺序和关键词规则与 Lab 09 相同，源代码中完整保留原文。输入(9,3)、标签(9,)、float64 CPU；MLP 为3→8 ReLU→3，59个参数，加一个值恒为1的注册buffer用于迁移教学。

四组独立状态：

- 正常标签：seed29、SGD lr=.2、250次全batch更新。
- 零学习率：与正常组相同初始参数，10步；非零梯度但参数不动。
- 固定seed811乱标签：同初值与250步。t4/t5、t7/t8两组相同特征产生冲突，确定性accuracy上界7/9，自由预测分布CE下界4ln2/9。不能把达不到100%笼统归因于“随机标签不可学习”。
- ID特征：同一组乱标签、9维单位矩阵、Linear9→3零初始化、lr1、150步，全对且CE约.04456；与MLP不是算法性能公平排名，而是表示/记忆能力反例。

不使用验证/测试集、不挑最佳步、不作语言理解或泛化结论。四组共660步真实记录更新前后参数、梯度、loss/accuracy与范数；普通SGD更新范数关系只在本组无动量/衰减条件下成立。

数值探针真实执行：上游detach、整段detach报错、错绑优化器、sqrt前向有限/反向NaN、极端logit的稳定BCE、梯度[3,4]裁剪。异常探针的非有限值在JSON中明确保存成字符串，不输出不合规NaN数值。

## 设备与计时实际范围

实际环境：Python3.12.10 / torch2.8.0+cpu / NumPy2.5.3。CUDA available=False、build=None；MPS available=False、built=False。两种GPU路径仅按官方接口静态审查，未运行算子、训练或计时；维护记录如实保留，不在正文写用户硬件配置。

设备正确性实际完成CPU float32两份同初值模型的logits、loss、梯度和一次SGD更新对照；NumPy另做数值复算。默认CPU包不为CUDA/MPS安装规格，实验不会改共享依赖。

真实计时：float32、highest matmul precision、单线程，(288,3)输入、3→8→3 MLP、eval/no_grad。预热10、每组100次、5组，范围含Python前向调用/分配，不含I/O、传输、反向或优化器。正式report保存全部原始计时，只在维护报告记录环境；正文不硬编码性能承诺。没有GPU预计数字，也没有把CPU耗时波动当失败。

## 初次验证记录

`torch-diagnostics-run-20260919/report.json` 与 `history.csv` 是实际主程序输出，没有覆盖旧运行。主程序摘要随报告保存。

`torch-diagnostics-verify.py` 以NumPy独立复算660步：MLP/线性前向、稳定softmax CE、解析梯度、普通SGD、范数、更新后指标；核对660行CSV、冲突下界、同乱标签、设备比较与计时checksum。没有调用Lab的前向/反传。

实际通过19组行为检查、两篇11个独立Python代码块、CPU默认CLI在临时目录不创建结果文件。结果保存 `torch-diagnostics-validation.json`。答案容器共12个只用于结构检查，数学与语义答案另由作者逐项人工核对。

已完成作者全篇通读与现有前置/内链检查。剩余根代理独立审读、图与网站/手机验收；本子代理不运行共享构建、不修改全局配置、不发布半成品。

## 根代理审校后的 MPS 校验和修正

根代理发现 `timed_forward` 原先在计时区外调用 `result.double()`，但结果若位于 MPS，转换 float64 会失败。现改成 `result.cpu().double().sum().item()`：计时结束以后先回 CPU，再提升精度求和。计时范围本身不包含搬移或 checksum，没有修改训练、模型、数据和设备正确性比较。

这是一项静态 GPU 路径修复。当前 CUDA/MPS 都不可用，未运行或伪造 MPS 验证，也没有把 CPU 检查称为 GPU 支持证明。没有为不可用设备编写假性能测试；已有真实 CPU checksum 与 NumPy 独立复算继续检查该计算输出。

新正式输出另存 `torch-diagnostics-run-20260919-checksum-cpu/report.json` 与 `history.csv`，原 `torch-diagnostics-run-20260919/` 及原 `torch-diagnostics-validation.json` 保留。新数据的四组全部训练状态/历史、设备正确性结果、CSV 原始字节和计时输出 checksum 与原运行一致；真实耗时重新测量，不要求与上次相等。

- 原代码 SHA256：`9adf15f5a3849a2ca9ebf859a73440b0f8e8ac58ddf899a6f1d32c3c96a5073d`。
- 新代码 SHA256：`2cb4af2542cf477a9b1c195a0a9d09c208b77c6df3f7374205ed45d8056d8504`。
- 原报告 SHA256：`38964e1758d71ec4ac3812b5cfb6c7fd525df4a0f876026797c4bcd7e432d700`。
- 新报告 SHA256：`f9b9c54c206dcd063c22e73a4550c6166b0d51464b712ae73d73bf461e6002f8`。

当前 `torch-diagnostics-verify.py` 的 SAVED 已指向新目录，结果写入 `torch-diagnostics-mps-fix-validation.json`。实际完整复验：660 步 NumPy 独立前向/梯度/更新及 CSV 复算、19 组行为检查、11 个正文代码块、默认 CPU CLI 不写输出，全部通过。12 题仍是人工审读；脚本只检查答案容器结构。新 CPU 计时中位数约 16.866 微秒仅记录当前运行，不是性能保证。

当前交付摘要已更新 `torch-diagnostics-delivery-sha256.json`，包含新主程序、验证器和新正式输出。412/413 正文、README、测试程序与依赖文件未改动；网站与 GPU 真机验证仍由相应后续流程处理。
