# Lab156神经核心：采用的API与实际阅读

2026-10-25。此前数据/评分阶段已完成，本批在相同原创数据上实现小型神经翻译器。上游PyTorch快照仍不提交；本批不新增论文全文或Datawhale通读信用。以下均为选段阅读，不称通读整个框架。

## 固定版本与阅读范围

- `pytorch/pytorch`标签v2.9.1的`torch/nn/modules/transformer.py`：97–331、332–407、583–643、727–780、1011–1066。核了构造、张量布局、布尔遮罩、encoder/decoder参数、复制层及矩阵重新初始化。源码明确Transformer布尔mask的True是禁止关注，不能把SDPA的布尔语义直接套过来。实验用显式上三角遮罩，并验证改动未来token不改变过去输出。编码器禁用nested tensor，在固定CPU路径验证。
- 同版本`docs/source/notes/randomness.rst`：1–100。采用CPU固定种子、确定性算法及独立采样RNG，并保留Python/Torch状态。文档不保证跨版本、设备或平台位相同；本实验的恢复结论也限定为同一运行时。
- 同版本`docs/source/notes/serialization.rst`：226–285。采用plain state_dict和`weights_only=True`。优化器、游标、RNG与配置使用普通容器和张量保存；不反序列化自定义模型类，也不通过关闭weights_only来绕过失败。

Context7按`/pytorch/pytorch/v2.9.1`查询过相同采用点，最终以下载的版本化源码、实际读到的行和本地2.9.1+cpu运行共同核对。网页只核对应API与序列化章节身份：[Transformer](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Transformer.html)、[serialization](https://docs.pytorch.org/docs/2.9/notes/serialization.html)；未称整站阅读。三个来源SHA256见本批`sources.json`。

## 本批采用决定

学生d128、2+2层、4头、FF512；教师d256、4+4层、8头、FF1024。两者使用共享源/目标词嵌入、分别学习的位置嵌入、GELU和前置归一化；输出投影不与词嵌入绑定。各克隆层矩阵单独初始化，避免把相同初始化误当作独立抽样。

SFT用参考前缀；Doff使用冻结教师贪心生成的前缀；Don使用学生采样前缀。两种蒸馏均在相同前缀上比较学生和教师的KL(S||T)，去除PAD/BOS后归一化分布；EOS参与，PAD不参与。它是原创受控对照，不是完整RG-OPD复现，也不声称教师前缀来自现成离线数据集。采样阶段不保留梯度，KL阶段才反向。

梯度累积先将每个小批loss求和，再统一除以整个批次的有效目标数。不能先对长短不同的小批各取平均再平均。解析算例验证了梯度等价，老师分支禁止requires_grad。源padding、因果遮罩、超长/全空目标和生成结束均有检查。

首轮教师和SFT在step0验证生成后，因长度耗尽的`None`响应不符合既有字符串合同而退出，尚无优化更新。已改成空响应，原始文本与`budget_exhausted`另存；这使该输入保留失败分母。失败首轮的详细神经调用计数未落盘，不能补编为精确统计。当前运行证据与该失败分开。

训练、恢复与项目外验证完成后的实际数值以本批检查JSON、运行日志和验收记录为准。完整CPU预算、多seed、融合、量化、GPU及正式页面整合仍需继续，不因一次短诊断通过而缩小任务。
