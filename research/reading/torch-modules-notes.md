# 404–406 与 Lab 13 交接记录

日期：2026-09-19。作者代理：read_foundations。范围仅为新建的404–406、lab13和本组独立记录；没有修改共享导航、config、catalog、其他正文或实验环境。

## 原创范围与教学承接

课程按大模型的参数组织、非线性表示和梯度训练依赖独立设计。easy-vibe只作为自然中文讲解方式与网站展现形式的参考，没有采用其产品思维、vibe coding或工具拼装内容。

- 404将401的原创学习助手两标记分歧XOR手工参数，逐项转成nn.Module/Linear。新增非方阵2→3算例、普通Tensor有梯度但未注册、训练侧常量buffer案例。XOR没有训练。
- 405从局部导数连乘、手算对称单元和死单元，进入有条件的初始化推导。输入平方均值与方差分开，权重相互独立/零均值/与输入独立、预激活分布对称等前提明确。补充sigmoid+BCE整体梯度并不等于sigmoid自身小斜率，连接310。
- 六层初始化观测完全由固定种子人工随机数构造，三组共享随机方向；输出均值是检查梯度的标量探针，不是假装任务损失或训练轨迹。
- 406沿用309已公开的四条原创练习用时训练记录，首步及第二步可手算；100步为真实CPU执行。没有把小样本训练误差下降推广为真实任务能力。

## 文件

- docs/zh-cn/course/04-neural-networks/modules-and-parameters.md，order404，id course-torch-modules-parameters。
- docs/zh-cn/course/04-neural-networks/activations-and-initialization.md，order405，id course-activations-initialization。
- docs/zh-cn/course/04-neural-networks/training-step.md，order406，id course-torch-training-step。
- labs/13-modules-and-training/modules_training.py、check_examples.py、README.md、requirements.txt。
- research/reading/torch-modules-run-20260919/report.json、regression-history.csv：实际正式运行结果。
- research/reading/torch-modules-validate.py、torch-modules-validation.json：独立复验入口及实际输出。

三篇先修403→404→405→406，内链指向已有正文。无未来章节占位。

## 环境与固定条件

本批实际使用仓库.venv：Python3.12.10、Torch2.8.0+cpu、NumPy2.5.3，CPU float64，当前进程Torch线程数1。没有安装、升级或降级共享环境。沿用上一批已核查的包metadata：NumPy2.5.3 Requires-Python>=3.12，Torch2.8.0>=3.9；不虚记成这批重新下载。

此前根代理已授权本批沿用NumPy2.5.3。旧lab使用其他固定版本的记录未更改。

初始化seed为20260919；先用独立CPU Generator生成128×64输入，再生成六个64×64标准正态方向。三组scale=.25/1/2复用同输入方向，乘scale×sqrt(2/64)，bias0、ReLU。模块演示与回归构造器的随机参数均立即被完整手工覆盖，因此它们的最终观察不依赖构造器消耗到哪一段随机数。

回归数据x=[1,2,4,5]、y=[3,5,8,11]，固定4×1形状；w=b=0、SGD lr=.05、momentum/weight_decay0、foreach/fusedFalse、mean MSE、100步全批量。没有验证或测试选择。

## 本批一手阅读范围

下列为实际查阅的具体API正文/小节，不将工具打开网址、下载或导航栏算作全站通读。网页版本为PyTorch2.8；行号为本次网页解析定位，不代表上游源码行号。

| 来源 | 实际范围 | 采用的结论与阅读边界 |
|---|---|---|
| [Linear](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Linear.html) | 66–103完整API正文与示例 | 输出×输入布局、最后一维变换、默认均匀界；无CUDA运行 |
| [Module](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html) | 构造66–98、apply113–154、buffer174–198、cpu224–241、double267–284、eval286–304、float317–334、forward335–344；参数/子模块枚举612–719；register_buffer737–754；forward_hook757–788 | 注册与转换、调用路径、buffer/state_dict边界；相关可见内容阅读但不把全1315行文档或全部方法标全读 |
| [Parameter](https://docs.pytorch.org/docs/2.8/generated/torch.nn.parameter.Parameter.html) | 66–78全部API正文 | 属性赋值时注册、普通Tensor区别、默认requires_grad以及no_grad创建例外；首次错误地址torch.nn.Parameter返回错误，改为实际parameter.Parameter地址后读取 |
| [ModuleList](https://docs.pytorch.org/docs/2.8/generated/torch.nn.ModuleList.html) | 66–90定义、参数与完整主示例；append/extend/insert93–129可见说明 | 本文只用注册列表与普通列表区别，不讲复杂容器课程 |
| [nn.init](https://docs.pytorch.org/docs/2.8/nn.init.html) | 66–106 no_grad/gain；Xavier uniform/normal273–337；Kaiming uniform/normal338–409 | gain、fan-in/out、布局条件；未通读后续trunc/orthogonal/sparse等其他初始化正文 |
| [GELU](https://docs.pytorch.org/docs/2.8/generated/torch.nn.GELU.html) | 66–101公式、approximate/shape、完整示例文字 | 精确CDF与tanh近似选项；页面GELU.png未实际查看，本批数值结论来自公式与原创算例，不声称图已审 |
| [MSELoss](https://docs.pytorch.org/docs/2.8/generated/torch.nn.MSELoss.html) | 66–112完整正文/参数/形状与示例 | mean对所有元素，不只是batch数；none/sum；旧参数弃用说明已读但未采用 |
| [SGD](https://docs.pytorch.org/docs/2.8/generated/torch.optim.SGD.html) | 66–157算法、全部构造参数、例子和动量实现注记 | 本批只使用momentum0/weight_decay0普通更新及默认不对更新求导；后续optimizer保存/调度/钩子方法未通读、未展开 |
| [Optimizer.zero_grad](https://docs.pytorch.org/docs/2.8/generated/torch.optim.Optimizer.zero_grad.html) | 66–75完整API正文 | set_to_none及未收到梯度时的None/零区别；不泛化成所有优化器情况下都等价 |

各页引用在正文邻近结论处。以上没有新增长篇报告，也没有称通读He/Glorot/GELU原论文。初始化推导是本文写出的有条件推导，PyTorch文档用于接口与公式核对。

### 实际本地源码

通过inspect.getsource读取当前安装的torch.nn.Linear整个Python类（构造、reset_parameters、forward、extra_repr与docstring）及torch.nn.init.calculate_gain完整函数。Linear内部kaiming_uniform_(a=sqrt(5))与默认±1/sqrt(fan_in)一致；该事实同时经固定随机序列对照验证。report保存该Linear源码文本SHA。

没有通读整个torch.nn源码目录，没有阅读链接指向的GitHub issue讨论或C++/CUDA内核。源码版本来自实际安装包2.8.0+cpu，不把它伪装成另行克隆的新Git提交。

### 复用已有资料

沿用已完成的基础组通读所形成的知识依赖，如math-for-ai固定8a73d6b3c037981f575b877c77b7c7eda9ea32cc的链式法则/回归部分，以及thorough-pytorch固定4fe55664dc6b37dd32d551a96e317a61ba69e83e的模型构建与训练评估。具体先前full_text_read记录仍在foundations系列台账；不为这批引用再次累计“新通读篇数”，不称这批重跑了上游Notebook。这里运行的都是本书原创代码。

## 实际验证

在仓库根目录执行：

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/13-modules-and-training/check_examples.py
.\.venv\Scripts\python.exe -X utf8 labs/13-modules-and-training/modules_training.py --output-dir research/reading/torch-modules-run-20260919
.\.venv\Scripts\python.exe -X utf8 research/reading/torch-modules-validate.py
```

第二条目录已经正式创建，再保存请换新目录。第三条重算正式结果，更新本组独立验证JSON，不改正式report或CSV。

结果：

- 27组lab检查通过，具体检查列表与stdout/stderr保存在validation.json。
- 三篇全部10个Python围栏独立执行，warnings作为错误处理；输出及代码SHA保存。
- 使用普通Python求和与解析公式，逐条重算保存的100行w/b/loss/gradient及更新后状态，核CSV与report一致。
- 用固定种子、独立重建代码核对21个层观测（3组×含输入共7层）与三组输入梯度。
- 手工XOR四点由保存参数用Python索引/求和复算；仍无训练标记。
- 文件保存检查包含默认CLI不写结果文件、已有目录拒绝覆盖，CPU小实验不产生外部服务费用。

正式数值：

| 项目 | 数值 |
|---|---|
| XOR分数/参数数 | [-1,1,1,-1] / 9 |
| 同单元梯度 | 两个输入权重均4，示意修改后均0.6 |
| 负区间ReLU w/b梯度 | 0 / 0 |
| GELU(-1)导数 | -0.08331547059 |
| 六层末尾二阶矩 scale .25/1/2 | 5.822934013e-8 / .9769262169 / 4001.4897844 |
| 输入梯度RMS scale .25/1/2 | 4.838951758e-8 / .0001982034640 / .01268502170 |
| 首步loss/梯度 | 54.75 / -50、-13.5 |
| 首步后w/b/loss | 2.5 / .675 / 3.093125 |
| 第二步梯度/参数 | 11.55、2.85 / 1.9225、.5325 |
| 第100步后w/b/loss | 1.9173484890515413 / .9846731465905366 / .16342882040177895 |

## 审读和待根代理验收

作者逐题核算18题，根代理已通知其逐行读完三篇和18答案，参数注册、二阶矩推导、缩放、首步/第二步/错误累积成立。随后作者补充sigmoid+BCE整体梯度一句以避免将局部饱和推广到整个损失。没有修改核心实验或正式输出。

自动脚本只数18个答案容器，不证明文字或数学答案正确；人工审读独立记录。405另有一个深入折叠框，不计入练习答案数量。

根代理将负责图、全站构建、手机公式分行与浏览器验收。作者没有运行共享构建，也没有修改图/导航。可能需要手机排版处理的位置为406最终参数与MSE同一行、第二步梯度式。

未包含：XOR训练、完整文本模型、优化器比较、DataLoader、保存续训、GPU及跨操作系统执行。当前100步只核对微小回归优化流程，不构成真实新数据泛化结论。

本批交接后冻结404–406/lab13，等待新的明确分配。
