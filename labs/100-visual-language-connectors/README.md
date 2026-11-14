# Lab100：视觉接入、信息可见性与监督位置

数学输入和独立参考已在待测处理器创建之前冻结：66个算例，含38个有效输入和28个预期拒绝。NumPy首次完整运行全部通过；CPU自动微分检查也已通过。没有预训练模型质量结果。

从[合同](./CONTRACT.md)开始：手工投影，冻结链式导数，Q-Former三种可见性，包含latent的重采样，双门，多图历史路径，decoder/encoder-decoder目标移位及全局分母。它们是原创可审计算例，不能把几维数组称成LLaVA、BLIP-2或Flamingo完整复现。

在有NumPy 2.3.5的环境中，从本目录执行：

```powershell
python run.py --output results/my-run
python run.py --output results/my-subset --case R05
```

已有输出目录会拒绝覆盖；子集报告明确`full_matrix=false`。实际计算完成后才读取参考答案比较。结果包括冻结输入/实际源码快照、每例完整trace、逐字段比较、关系检查、环境和文件清单。

自动微分入口需要PyTorch；本次已执行环境为CPU版2.9.1+cpu，张量使用float64和CPU，不下载权重：

```powershell
python check_autograd.py --output results/my-autograd
```

它实际检查`requires_grad=False`、`eval()`、`detach`、`no_grad`的不同结果，比较双门SGD更新、decoder与encoder-decoder交叉熵梯度、以及query同时参与Q/K/V时的梯度。断梯度时的实际异常和`grad=None`保留，不伪造零梯度。高维Transformer、完整Q-Former和真实多GPU通信不在这次CPU检查范围。

已保存证据：

- [独立参考检查](../../research/connector-reference-checks-v1.json)：Decimal80位，105项闭式、关系与有限差分检查。
- [NumPy完整运行](./results/development-v1/report.json)：66例，2403个比较字段（718个数值字段），14项跨算例关系检查。
- [子集运行](./results/subset-v1/report.json)：只运行R05，不声明完整通过。
- [CPU自动微分](./results/autograd-v1/report.json)：15个输入、114项检查；2个chain输入分别执行4种冻结/断梯度模式。

从[真实模型实验协议](./REAL_MODEL_PROTOCOL.md)继续：固定LLaVA-1.5检查点、12幅原创图、24条问答及4条诊断，明确CPU、单GPU、DDP和FSDP的输入、监督、冻结、分母、资源与保存条件。原始CPU数学输入和期望保持不变。

实际输入准备已保存[104份记录](./results/real-inputs-v1/report.json)，随机小型HF模型的[28项CPU检查](../../research/connector-tiny-model-v1/report.json)也已通过；这包括真实库的图像位置替换、冻结后的梯度、检查点和缓存路径。它们不是预训练7B推理、训练质量或多卡通信结果。复核范围见[维护记录](../../research/connector-model-protocol-validation-v1.md)。

来源详见[SOURCES](./SOURCES.md)，追加的1.5论文/固定实现和分布式文档在新协议中分别链接。[1604正文](https://github.com/DocJlm/llm-from-zero/blob/main/docs/zh-cn/course/16-multimodal/visual-language-connectors.md)已接入网站，六组交互展示32个已保存算例；本轮作者检查见[集成记录](../../research/reading/multimodal-connector-course-browser-review-v1.md)。独立审阅仍待后续安排。输入参考检查、CPU机制检查、模型质量和章节验收分开记。
