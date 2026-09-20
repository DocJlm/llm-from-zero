# 第四编 401–403 / lab12：阅读范围与实际验证

日期：2026-09-19。文件范围只含分配的三篇新正文、lab12、本前缀研究记录。没有修改共享环境、旧 lab 的固定依赖、导航或网站配置。

## 完成内容

正文：
- `docs/zh-cn/course/04-neural-networks/two-layer-representations.md`：order401，id `course-two-layer-representations`，先修314。
- `torch-tensors.md`：order402，id `course-torch-tensors`，先修401。
- `autograd.md`：order403，id `course-torch-autograd`，先修402。

实验：
- `labs/12-torch-basics/torch_basics.py`。
- `check_examples.py`、`README.md`、`requirements.txt`。
- 正式输出 `research/reading/torch-foundations-run-20260919/report.json`。
- 独立验证器 `torch-foundations-validate.py` 与结果 `torch-foundations-validation.json`。

401 使用 XOR 四点的仿射不等式反证，再给出人工确定的两层 ReLU 权重。402 独立讲 shape/dtype/device 与存储关系。403 将自动求导逐项对应308/309已手算的例子，未提前实现 nn.Module 或完整优化器训练章。

## 环境核查与依赖调整的真实经过

最初任务沿用上一批 NumPy2.5.2 的记录。但实际核查发现：

- 默认全局 `python` 没有安装 torch。
- 项目 `.venv`：Python3.12.10，torch2.8.0+cpu，NumPy2.5.3。

已向根代理报告。根代理明确要求不改共享环境，允许本 lab 采用实际的 NumPy2.5.3，旧 lab 继续保留原记录。本批没有执行升级、降级或重新安装。

已实际读取安装元数据：
- NumPy2.5.3：`Requires-Python >=3.12`。
- torch2.8.0+cpu：`Requires-Python >=3.9.0`。
- PyPI torch2.8.0 JSON 元数据同样为 >=3.9.0，且列出的 cp312 wheel 包含 Windows win_amd64 与 macOS arm64。
- 正式运行限定 CPU，float64，实验进程线程数1。没有 GPU 操作。

因 NumPy 的版本要求，组合以 Python3.12 为教学环境。README区分 Windows/Linux CPU index 与 macOS 普通wheel，不承诺 Intel Mac 支持。文中安装路线已核官方，但本批没有进行全新安装演练；Windows已有环境中的所有代码实际运行。

## 复用的已通读资料，不增加通读次数

1. math-for-ai commit `8a73d6b3c037981f575b877c77b7c7eda9ea32cc`：`docs/ch8/ch8_2.md` 容量/泛化，`docs/ch5/ch5_6.md` 计算图与分支累加。既有 `foundations-005.jsonl`、`foundations-003.jsonl` 等记录保持原来的全文范围和图像/外链缺口。
2. thorough-pytorch commit `4fe55664dc6b37dd32d551a96e317a61ba69e83e`：
   - `source/第一章/1.2 PyTorch的安装.md`：已有全文阅读，历史Python/安装条件不能直接沿用，本批另核当前官方2.8说明。
   - `source/第二章/2.2 自动求导.md`：已有全文与代码阅读，原笔记强调 detach共享存储、VJP非完整Jacobian、不能用.data绕过修改检查；本批全部落实为原创小例子。
   - `source/第三章/3.4 模型构建.md`：已有全文阅读，用于层数/参数/隐藏表示边界；本批不引入原文CNN或完整Module训练器。
3. 本书308/309公式与数据已完成独立检查，本批只是使用PyTorch复算42/140和回归首步，不冒充新数据研究。

上游内容未复制为正文，XOR反证、特征解释及所有实验输出为本项目原创表达与计算。

## 新核查的一手资料台账：精确范围

以下为2026-09-19实际打开和阅读的官方材料。文档路径固定为 **PyTorch2.8**；“2.8”是文档版本，不伪称某个Git提交hash。没有阅读所有PyTorch文档或递归跟进全部外链。

| 官方来源 | 实际阅读范围 | 本批使用及边界 |
|---|---|---|
| [Previous versions](https://pytorch.org/get-started/previous-versions/) | v2.8.0完整安装小节，网页解析行229–250 | OSX与Windows/Linux各安装分支；没有把整页历史版本列表算成全文通读 |
| [PyPI torch2.8.0 JSON](https://pypi.org/pypi/torch/2.8.0/json) | 读取requires_python字段与cp312的Windows/macOS wheel文件名 | 版本与平台核查；没有下载/执行wheel，不声称检查了全部依赖或平台安装 |
| [torch.from_numpy](https://docs.pytorch.org/docs/2.8/generated/torch.from_numpy.html) | API正文与完整示例，66–87 | 双向共享、支持类型、不可随意调整大小、只读写入不支持；不尝试未定义行为 |
| [Tensor.view](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.view.html) | shape重载正文、步幅条件与示例，66–101 | 与reshape/contiguous区别；dtype重解释重载不作为本章教程范围 |
| [Tensor.detach](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.detach.html) | API正文与存储注记，66–79 | 断图仍共享；forward-mode说明看过但本批不讲其完整机制 |
| [Tensor.backward](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.backward.html) | API正文与全部参数说明，66–89 | 叶梯度累积、上游向量、图保留；CUDA stream等外链未跟进 |
| [no_grad](https://docs.pytorch.org/docs/2.8/generated/torch.no_grad.html) | API正文、创建函数例外与示例，66–110 | 临时禁用普通运算的反向记录；不是永久关闭参数requires_grad，也不清旧grad |
| [Tensor.is_leaf](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.is_leaf.html) | 定义和完整示例，66–99 | 叶张量、非叶梯度默认不保存、retain_grad；CUDA示例只阅读，未运行GPU |
| [torch.clone](https://docs.pytorch.org/docs/2.8/generated/torch.clone.html) | 正文与参数，66–83 | 数值复制仍可微；未检查所有memory_format实现 |
| [Tensor.numpy](https://docs.pytorch.org/docs/2.8/generated/torch.Tensor.numpy.html) | 正文与参数，66–79 | 默认CPU/无需梯度/受支持类型布局等条件和共享；force分支读过但未作为教学代码演示 |
| [torch.tensor](https://docs.pytorch.org/docs/2.8/generated/torch.tensor.html) | 构造、复制、参数说明与可见示例，66–107 | dtype/device推断与创建记录；不把未查看的页面后续内容计作全篇读完 |

这些API网页没有需用于本章结论的教学图；没有声称审过图片或链接的C++/CUDA源码。阅读范围写成具体小节，不能以网页被下载或工具返回入口视为整站通读。

402安装链接、from_numpy/view关键边界与403的detach/backward/no_grad等结论均有正文附近原始链接。负步幅拒绝、ReLU零点约定以及具体非连续view成功例，由当前2.8CPU实际行为检查验证，未伪称所有布局/后端都相同。

## 实际运行与可复验命令

在项目根目录：

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/12-torch-basics/torch_basics.py
.\.venv\Scripts\python.exe -X utf8 labs/12-torch-basics/check_examples.py
.\.venv\Scripts\python.exe -X utf8 labs/12-torch-basics/torch_basics.py --output-dir research/reading/torch-foundations-run-20260919
.\.venv\Scripts\python.exe -X utf8 research/reading/torch-foundations-validate.py
```

第三条已创建正式输出；再次保存要换新目录。原报告不覆盖。第四条可重新核查，并更新独立维护验证JSON。

实际结果：
- XOR logits `[-1,1,1,-1]`、预测 `[0,1,1,0]`，隐藏表示 `[[0,0],[1,0],[0,1],[0,0]]`。
- 仿射合并权重 `[-1,2]`，偏置4.5，四分数 `[4.5,3.5,6.5,5.5]`。
- 链式导数42、分支导数140；中心差分在容差内一致。
- 梯度累积序列4/8/4/4；detach分支梯度4、clone保留两分支梯度8。
- 回归起点loss54.75，梯度−50/−13.5，学习率.05，一步后w2.5/b.675，MSE3.093125。
- 非连续转置展平的view失败；步幅(4,2)切片的view成功；结果已保存。
- 23组针对性检查通过。

维护验证器执行三页的全部13个独立Python代码块，并核对实际stdout。它还使用普通Python索引与求和，从保存的原始四点和手工参数重建隐藏表示/分数；从原始回归数据独立重算首步梯度与更新。报告SHA匹配最终实验脚本。

## 人工审读与自动检查分开

三篇合计18道折叠解答。作者逐题核算，根代理已独立全文审读三篇与18个解答，并要求删除401无关插话、修正403“沿图向前”的歧义；均已修改。

脚本只验证18个答案容器的数量和平衡，**不把容器数量当作答案正确性的证明**。数学反证覆盖实数参数；代码只核对几个具体权重满足四角恒等式，不冒充穷举实数证明。

## 后续验收边界

根代理负责基于正式report制作原始XOR→隐藏空间图、检查手工映射标注、拆分手机可能超宽的公式、全站构建与浏览器验收。本代理未修改图位置或共享配置。

尚未进行XOR训练、完整神经网络训练循环、GPU、真实任务泛化、macOS/Linux实际执行或新的模型家族研究。没有新增云费用，也没有把不存在的训练过程写成日志。

交接后冻结本批，等待下一项明确分配。

