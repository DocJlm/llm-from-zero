# 入门三页的例子和出处怎样对应

2026-12-09 复核 101、108 与单参数实验。另改 102 的承接句。这里记的是与采用结论有关的段落和摘要，未把这轮核查登记成论文全文阅读。原文版权与许可归各自的权利方。本轮写入的是本书自己的题目、代码、说明与资料指针。未将上游 HTML、图表或翻译稿放进教材。

## 101 先算两行，再讨论语言模型

- [线性回归的损失](https://developers.google.com/machine-learning/crash-course/linear-regression/loss)中的平方消除了残差正负号的差异。对 (1,2)、(2,4) 取两个平方的平均，得到 5(w−2)²/2。这里取预测减答案，求导时同样按这个方向求。[梯度下降](https://developers.google.com/machine-learning/crash-course/linear-regression/gradient-descent)的反复更新和[超参数](https://developers.google.com/machine-learning/crash-course/linear-regression/hyperparameters)的步长说明要一起读。不能只凭重复操作推断一定收敛。
- 本例减去最优参数 2 后得到递推乘数 1−5η。0.39 对应 −0.95，位置左右交替，距离缩为原来的 95%。0.4 对应 −1，距离不变。若一开始就在 2，五种设置都保持原值。以上是本书两条数据的推导。
- [因果语言建模](https://huggingface.co/docs/transformers/v4.57.3/en/tasks/language_modeling)核对只看前文预测后续 token 的任务。[生成策略](https://huggingface.co/docs/transformers/v4.57.3/en/generation_strategies)核对贪心选择和概率采样。用损失训练与从预测分布中选择候选分属两个动作。
- [检索增强生成](https://arxiv.org/abs/2005.11401v4) v4 摘要区分参数记忆和外部检索。[推理时计算量](https://arxiv.org/abs/2408.03314v1) v1 摘要讨论如何随题目难度安排计算预算。中文学习助手流程是本书的设想，两份摘要都不能替具体产品的内部实现作证。

## 单参数实验中的小数与记录

- [命令行和环境](https://docs.python.org/3.13/using/cmdline.html)、[在 Windows 上使用 Python](https://docs.python.org/3.13/using/windows.html)和 [argparse](https://docs.python.org/3.13/library/argparse.html) 分别查脚本和选项边界、启动器、参数解析。程序用标准库。页面的 Python 3.10 起点仍属本书环境约定。本轮命令核验只覆盖实际执行的解释器和终端。
- [浮点数格式](https://docs.python.org/3.13/library/string.html)中 f 的精度决定小数位数，浮点取舍见 [round 的舍入规则](https://docs.python.org/3.13/library/functions.html#round)。第 4 步的 5/128 可用有限二进制表示，乘 10⁶ 后是 39062.5，取相邻偶数 39062。[浮点运算](https://docs.python.org/3.13/tutorial/floatingpoint.html)用二进制分数讲为什么不能把这一结论照搬给每个以 5 结尾的十进制输入。
- [JSON 编码和解码](https://docs.python.org/3.13/library/json.html)核对编码与解码。程序先拒绝非有限计算结果，输出再用 allow_nan=False。第 0 步也进入列表，故索引 4 是第 5 项。页面明确指出重定向时要避开同名文件。

## 108 怎样按任务考虑设备

- [CUDA C++ 最佳实践指南](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html)核对并行规模与数据传输成本，[CUDA 内存管理](https://docs.pytorch.org/docs/2.9/notes/cuda.html#memory-management)核对活动张量与缓存分配器的保留量。此处未做任何 GPU 测速、显存实测或硬件推荐。
- [分布式数据并行](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)查模型副本间梯度同步与输入分配责任。[全分片数据并行](https://docs.pytorch.org/docs/2.9/distributed.fsdp.fully_shard.html)查参数、梯度、优化器状态的切分与计算前的临时聚合。两张 8 GB 卡分摊 10 GB 权重的例子只算静态载荷。切分粒度、临时收集和通信仍影响能否运行。
- [Pythia 训练检查点](https://arxiv.org/abs/2304.01373v2) v2 摘要支持沿训练过程查看检查点。取三个版本、六句材料是教学选择。[低秩适配 LoRA](https://arxiv.org/abs/2106.09685v2) v2 摘要核对冻结预训练权重和低秩更新。[用人类反馈训练指令模型](https://arxiv.org/abs/2203.02155v1) v1 摘要核对示范、排序和强化学习。这三处都没有重做原论文训练。
- 三条轨迹复用第一章的更新函数。验证另从闭式公式按分数算出每一步的损失、梯度和预测。0.4 作为命令行对照保留。0.5 的负预测用于讨论模型约束，没有把它裁成 0。

## 可复查的边界

[21 份网页抓取清单](../manifests/intro-sources-20261209.json)保留请求地址、最终地址、UTC、长度与 SHA-256。三份 PyTorch 文档首次请求返回 403，使用标明用途的请求头重新获取成功。Python round 的原地址经过重定向，落地页仍有 round 锚点。已逐份复核本地快照的长度、摘要和引用的片段标识，文件留在忽略目录。快照与阅读范围分别记录。

[更改前](./intro-sources-before.json)用原目录与已有构建，比对正文 main 中的原样 href。取的是每页每条来源是否至少命中一次。版本链接、等价重定向、正文里未加链接的文献名均可能产生差异。188 页有清单却没有一条原样命中，这个数不能推断正文没有引用。新增折叠区逐条读取本页元数据，不把全站清单再装入浏览器。唯一 HTTP 条目为 Schulman 的 KL 博客，HTTPS 请求未成功核实，故保留登记地址并在域名处标出 HTTP。全站链接的当前可达性和许可仍需另核。

## 页面与程序复查

[构建](./intro-sources-build.json)使用 9f20abec4，仍有压缩后单块超过 500 kB 的警告。[测试](./intro-sources-test.json)通过 545 项，另直接运行 tests/test_one_parameter.py 通过 4 项。[构建后核查](./intro-sources-after.json)时 HEAD 已多一笔阅读台账 5d08b858f，未改站点。505 页中 7 个导航页不加清单，其余 498 页的 1,970 条逐项核对标题、地址、域名、版本与外链属性，未批量访问外站。正文原样命中仍为 685 条。公式检查 19,975 处，当中独立公式 4,161 处。搜索覆盖 498 篇与 7 个导航。下载检查覆盖 146 个包和 677 个相对引用。

[本地浏览器试读与下载复算](./intro-sources-reader.json)覆盖 320 深色、360 和 1280 浅色，操作时高度 900，组件截图时 2000。首次按地址切换就检查展开状态，读到了旧页。修正为等待新清单条数，修正一次脚本语法错误后重跑，三组均通过。逐组检查从 101 点击四次，进入 108 核三条轨迹五个状态的数字与圆点位置、返回与重置、实验锚点和下载，从 44 条资料中按标题和网址筛选，清除、Esc、切换至 24 条资料页，检查状态不残留。已查看九张截图。未做真机和读屏器测试。

从每个视口取得的压缩包都与发布目录和项目公开文件目录内的 ZIP 一致。只取出核对过的 train.py，在空临时目录逐个用 0.1、0.2、0.5、0.4 运行，四组共 20 个状态和分数计算相符。用 PowerShell 实际执行正文两行文件命令得到 0.0390625 和 5.625，普通表格显示 0.039062。复跑时先在本地 4267 预览对应构建，再用 Python 运行 intro-sources-reader.py，唯一参数为 Playwright CLI 的 JS 入口路径。
