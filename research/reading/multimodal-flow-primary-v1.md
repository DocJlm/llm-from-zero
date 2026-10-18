# 1615首轮一手阅读与采用边界

2026-10-18。实际阅读记录，不能从文件已获取倒推已通读。父08bd61ddda0435243ea7e0751915ee9ee5b1d648。详细逐页/逐文件记录见`multimodal-flow-primary-v1-ledger.json`。

## 论文版本与实际范围

[Flow Matching for Generative Modeling](https://arxiv.org/abs/2210.02747v2)，2023-02-08 arXiv v2，PDF 25147129B，SHA256 `5eeb39ba516396924aba4787452f9d0abdee88467a4d0c264d9f66cad0c5ee14`。本地28页全部文字与渲染页面已读，包含参考文献、证明、密度/似然、扩散关系、实验细节及样例图。页眉是Preprint；不将其标成已取得OpenReview正式版。

web PDF工具因25MB体积拒绝读取，随后636d35从同一公开arXiv固定版本取得原PDF并渲染；OpenReview入口返回验证页，未作为正文。901291读1—6页，13c8df读7—10页，d0edfe读11—14页，13ae72读15—18页，049b25读19—28页；28张页图按1—3、4—6、7—10、11—14、15—18、19—21、22—25、26—28逐组实际查看。

采用的核心：条件速度后验平均生成整体密度路径；条件损失与整体损失差一个参数无关项；均值/标准差的仿射路径可直接给监督；条件OT并不保证整体最优传输。正文1—2节使用新的四坐标算例和可解析二维高斯，未搬用作者的图像成绩作为本项目实验。

### 本版附录的score符号不自洽

第19页式42把s定义为score，即log密度对x的梯度；高斯的该梯度应为`-(x-mu)/sigma²`，但紧接的式43使用相反号的目标。第20页式46若仍按真实score解释，也与第18页式40及第5页条件路径导数相冲突。它后面令`s=epsilon/sigma`，相当于改成了负score，却没有在前面的定义中一致说明。

本项目不静默重写原PDF，也不据此宣布作者历史训练程序必然错误。Lab111 A第9项直接对高斯log密度做有限差分：alpha=.6、sigma=.8、端点2、当前位置1、beta=2，真实score=.3125；仿射路径导数和反向probability-flow公式都得1.3125，若把真实score代入原式46则得.6875。后续正文统一以明确定义及直接推导为准，重现历史基线还需其实际实现证据。

第16页小标题和末句偶尔写“p1的无偏估计”，推导及式35实际得到的是log p1的无偏估计；不能对其直接取指数就宣称概率密度无偏。第20页均匀去量化后log平均密度还另有采样数K，不能与单次连续密度或原MSE混称同一个指标。

### 实验表格如何限定使用

Table1中FM-OT的CIFAR10 NLL/FID/NFE为2.99/6.35/142，ImageNet32为3.53/5.02/122，64为3.31/14.45/138；128的NLL/FID为2.90/20.9。这些是作者报告，不是本机结果，也不应与不同架构/条件的DiT直接排名。其主图采用U-Net，FM不依赖Transformer。

NFE来自dopri5指定容差，不能当固定“采样步数”；Figure7的256种噪声与1000NFE数值参照，又不同于50K质量评测。Table3分辨率改变时有效批量/更新数/精度也改变，不能只比较迭代次数。Table1与Table4的ImageNet32 SM与FM-Diffusion NLL数字有差异，逐字记录，未经原实验记录核实不自行合并或选最好值。

Figure2比较的是条件score与条件OT速度，Figure8才展示扩散条件速度；不能把前两图说成同一输出参数化下的性能证明。Figure11—13为作者声明的非挑选无条件样例，14—15是有低分辨率条件的超分辨率，16—17是同噪声不同NFE。查看图不等于逐图质量标注或重算任何指标。

## 后续Guide代码，不是2023实验环境

固定[facebookresearch/flow_matching](https://github.com/facebookresearch/flow_matching/tree/11568d37f8d5a080e12aa7b5305d9c35ae07d136)，commit时间2026-01-05。99ef96取得所选13文件，Git blob SHA与冻结tree逐项一致。实际全文读12文本1532行，另连续2D Notebook22单元（9教学文字/13代码，213源行）；不是整库阅读。

| 实际读过的文件 | 范围 | 具体观察 |
| --- | --- | --- |
| README.md | 99行全文；展示图/badge未看 | 属于2024 Guide；本快照说明不发布预训练模型，不能假设C已有checkpoint |
| LICENSE | 407行全文 | CC BY-NC4.0文本；缓存原样保留，未将上游代码重新标MIT |
| setup.py | 75行全文 | numpy/torch/torchdiffeq无精确锁；license字段CC-by-NC但classifier误列MIT，按实际LICENSE保留来源 |
| environment.yml | 25行全文 | Python3.9与CUDA等环境建议，不是本次安装记录，也不是2023论文环境锁 |
| path/path.py | 61行全文 | 端点配对由调用者负责，t须一维且批数匹配；没有完整维度/有限值防护承诺 |
| path/path_sample.py | 53行全文 | dx_t是条件路径导数；离散数据类虽读到，未因此扩张本单元范围 |
| path/scheduler/scheduler.py | 199行全文 | CondOT为alpha=t、sigma=1-t；VP反向时间导数带符号；这里snr_inverse的比例是alpha/sigma而非平方 |
| path/affine.py | 260行全文 | sample显式扩张时间并同时构造xt/dxt；参数化转换有alpha/sigma/行列式分母，端点与广播要由实际使用方式核对 |
| solver/solver.py | 17行全文 | 抽象采样接口，没有提供具体求解步数语义 |
| solver/ode_solver.py | 203行全文 | 委托torchdiffeq，time_grid可能只是输出点；likelihood反向1→0，默认固定一次随机投影；exact-divergence循环按二维特征索引，不能未检查便推广到图像形状 |
| utils/model_wrapper.py | 43行全文 | 传递(x,t,extras)，条件输入不自动改变路径目标 |
| utils/utils.py | 90行全文 | expand_tensor_like明确按批次扩形；gradient对给定输出和权重求VJP |

这些都是读取所得，未声称已经执行库函数。文档小例中的torch.rand标量与正式sample的一维t约束、转换函数不自动扩形、likelihood注释t=0与实际反向入口等需在本书采用时明确写出，避免直接复制示意代码。

### Notebook的实际观察

22单元全文读取280e45。先独立抽噪声与棋盘数据，再抽每样本时间，直接构造路径/MSE；MLP最终配置hidden512、四个隐藏Linear层，Adam lr.001、batch4096、20001次迭代。采样用midpoint、step_size .05，而10个输出时间点不等于10次网络调用。求似然在200×200网格上对Hutchinson log估计平均10次，并另算二维精确散度。

03e035只提取原存输出，三文字输出实际读取，两张PNG实际查看；其中GPU和约3.45ms/step是上游Notebook留下的历史输出，不是本项目运行。两图分别呈现从高斯到棋盘的演变、随机散度估计与精确散度的对比；没有重新训练，也没有把截图当作质量分数。

第7单元数据生成器原空间有8个单位方格，然后坐标除以.45。变换后总面积为8/.45²，密度是.45²/8=81/3200=.0253125。第21单元色条注释称真实密度1/32=.03125，与该缩放不一致；Lab111 A第11项按几何面积核对。这只影响采用该注释时的解释，未据此断言模型训练无效，原Notebook/输出一字节不改。

## 本项目实际计算与剩余范围

3b7a21首轮11组全部通过，4418b7读回所有结果：Fraction精确算术、有限差分和三个小型标量求解器；连续性方程20点最大残差约4.663e-10。模型实例/optimizer/网络/GPU均0，没有新训练曲线或质量分数。具体输入与源码身份在Lab111首轮报告。

尚未读的RF、Multisample FM、Guide论文正文与现代图像flow来源都保留在intake队列。README展示图、其他Notebook/图像训练代码/torchdiffeq实现本轮未读。start-mllm限定搜索不算通读；无新Datawhale信用。本轮只推进前两节及来源核查，不代表1615完整交付或正式网站验收。
