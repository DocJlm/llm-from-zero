# 407–409 与 Lab 15 制作/来源记录

日期：2026-09-19。作者代理read_foundations。仅拥有407–409新路径、labs/15-batches-loss-optimization及本组torch-optimization-*记录；不改404–406/lab13或共享配置。

## 当前状态

407、408、409完整正文、Lab 15、正式报告与独立验证器均已完成。14个正文Python块分别从独立命名空间运行，407的main入口确实执行；27组实验检查通过；报告的损失、梯度、参数更新和CSV已独立复算。作者逐篇读回全文并核算18个练习解答；脚本仅数答案容器，不能用来证明文字正确。根代理已收到审读通知，网站构建、图、移动端与根代理独立内容审查仍由根代理接手，未由本代理提前计为完成。

## 独立课程与原创数据

不移植easy-vibe内容。407仍用309的四条构造练习用时记录，按3+1分批；408用可手算三类小矩阵、指定软标签和布尔mask；409用人为指定梯度隔离更新算法，再用原回归数据实际比较一次大batch与不等microbatch累积。

人为指定梯度[2,-1,3]对应的是更新公式观测，不是从损失生成的真实训练轨迹。报告与CSV名称明确probes。四条回归的梯度与一步更新是真实autograd/SGD计算，但不构成模型能力或泛化结果。

## 实际读取的一手材料

所有API版本为PyTorch2.8。下列页只按具体范围计阅读，不将入口、下载或整页导航当全站通读。没有新增原论文通读计数。

| 来源 | 实际读取范围 | 用途/限制 |
|---|---|---|
| [torch.utils.data](https://docs.pytorch.org/docs/2.8/data.html) | 66–152介绍、两种Dataset、采样顺序/自动分批；默认collate可见180–186；187–223单多进程/平台/随机性；259–320DataLoader参数、Dataset定义 | 首次合并输出中153–179部分被工具截断，**不把这一段记全文已读**；已另完整读本地default_collate源码补充所用规则。未测试workers>0/GPU/pin_memory/IterableDataset |
| [CrossEntropyLoss](https://docs.pytorch.org/docs/2.8/generated/torch.nn.CrossEntropyLoss.html) | 66–149完整API正文/公式/参数/形状/两个示例 | 索引/软标签，加权mean分母不同，ignore只适用索引；不把label_smoothing附带论文链接计为已读 |
| [BCEWithLogitsLoss](https://docs.pytorch.org/docs/2.8/generated/torch.nn.BCEWithLogitsLoss.html) | 66–132完整API正文/公式/参数/形状/示例 | logits稳定计算、相同shape、target范围、mean对元素；pos_weight正文读过但不完整展开代价敏感分类 |
| [Adam](https://docs.pytorch.org/docs/2.8/generated/torch.optim.Adam.html) | 66–117算法与截至foreach的参数说明 | 一二阶矩/偏差修正/eps/默认耦合L2；2.8明确有decoupled_weight_decay选项。其后全部方法及优化实现参数未在网页全文阅读 |
| [AdamW](https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html) | 66–117算法与截至foreach的参数说明 | 单独参数衰减不进入moment；原论文链接未跟进，不冒充全文通读 |
| [StepLR](https://docs.pytorch.org/docs/2.8/generated/torch.optim.lr_scheduler.StepLR.html) | 66–95定义/参数/完整主示例；100–141方法短说明 | 定义调度调用时点；页面StepLR.png没有实际查看，原始数值由本书代码生成 |

沿用上一批已读SGD2.8算法/参数66–157、Module及MSELoss/API安装资料，不重复增加阅读计数。沿用前期已全文读thorough-pytorch模型训练、math-for-ai梯度与回归基础，具体原记录留在foundations系列；本批没有重新执行上游Notebook。

### 当前安装版本的实际源码

使用inspect.getsource完整打印并读过：

- torch.optim.sgd._single_tensor_sgd：L2加到梯度、首步momentum_buffer取当前梯度、dampening/Nesterov分支、原地更新。
- torch.optim.adam._single_tensor_adam完整函数：decoupled参数缩放分支、耦合梯度分支、exp_avg/exp_avg_sq、偏差修正、普通非capturable路径的eps位置。也读到complex/capturable/differentiable/AMSGrad分支，但未执行这些路径。
- torch.optim.AdamW.__init__：继承Adam时传decoupled_weight_decay=True。
- torch.optim.lr_scheduler.StepLR.get_lr：last_epoch计数、step_size取余与gamma。
- torch.optim.lr_scheduler.LRScheduler.step：检查optimizer调用顺序、推进计数和更新参数组lr。
- torch.utils.data.default_collate：完整docstring/类型映射/示例与委托collate调用。没有全文读它调用的所有底层collate函数。
- torch.nn.functional.cross_entropy、binary_cross_entropy_with_logits完整Python包装函数/docstring：前者委托C++，后者显式同shape检查；未跟进C++后端。

版本为实际torch2.8.0+cpu，不伪装成另行克隆的Git提交。Adam论文、AdamW论文和任何GPU内核均未在本批通读。

## 当前实际检查结果

运行环境Python3.12.10 / NumPy2.5.3 / torch2.8.0+cpu，CPU float64，num_workers=0。没有修改环境。依赖Requires-Python信息沿用上一批实际metadata核查，不虚记为这批重新安装。

命令：

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/15-batches-loss-optimization/check_examples.py
```

27组检查已通过。第一轮之后补充了原生CE不主动检查软标签逐行和为1的对照，再次通过。最终全部测试名、输出、正文代码哈希和stdout保存在torch-optimization-validation.json。

可核算观测：

- 固定2*x评估：3+1两批MSE为2/3和1，整体.75，错误平均5/6。
- CE索引：logits两行[ln2,0,0]/[0,ln2,0]，labels[0,2]，mean1.5ln2，梯度[[-.25,.125,.125],[.125,.25,-.375]]。
- CE软标签[[.5,.25,.25],[.1,.7,.2]]：mean1.4ln2；梯度第二行[.075,-.1,.025]，第一行零。
- 类别权重[1,2,3]：索引mean=7ln2/4；soft mean=2.9ln2，分母分别4和2。
- BCE错误自信±1000：每项loss1000且有限；mask3/4时正确mean=ln2，不是3ln2/4。
- supplied梯度[2,-1,3]下：SGD参数.8/.9/.6；momentum .8/.72/.348；Adam与AdamW在decay0时.9000000005/.8733300578/.8099008374。
- fresh state、theta1、gradient实际零Tensor、lr.1/decay.1：默认Adam≈.90000001，AdamW=.99；grad=None时AdamW跳过，测试覆盖。
- 大batch与3+1按实际总数加权累积梯度都为[-50,-13.5]，一步w2.5/b.675。错误批均值等权累积梯度[-70,-49/3]；每批分别step两次则w2.983333333/b.83。
- 按每次optimizer.step后调度的StepLR每2次减半：实际使用lr[.1,.1,.05,.05,.025]，下次lr[.1,.05,.05,.025,.025]。

## 正式输出与复核命令

真实运行生成的文件：

- research/reading/torch-optimization-run-20260919/report.json：原始构造数据、Tensor形状、标签和mask、更新规则配置、参数和优化器状态、实验实际结果。
- research/reading/torch-optimization-run-20260919/optimizer-probes.csv：4种更新规则各3步，共12行；均是人为指定梯度的算法观测，**不是拟合任务的训练曲线**。

生成命令如下。该目录已经存在，重复执行会拒绝覆盖；复跑另选新目录。

```powershell
.\.venv\Scripts\python.exe -X utf8 labs/15-batches-loss-optimization/batches_loss_optimization.py --output-dir research/reading/torch-optimization-run-20260919
```

主程序SHA256：740d8a20d39e6424212620f8e8218f9e1856f6d60cabaaa2b09af904666031ed。正式报告保存同一个哈希；README后续文字修改不改变实验来源哈希。

独立验证命令：

```powershell
.\.venv\Scripts\python.exe -X utf8 research/reading/torch-optimization-validate.py
```

2026-09-19实际结果：

- 14个独立正文代码块全部运行成功，warning设为error，并核对关键输出；各块不依赖之前的变量。
- 27组unittest通过，包括输入边界、差分梯度、mask/ignore、加权分母、优化器状态、累积、调度和不覆盖输出。
- 普通Python标量公式复算14步更新：4组无衰减各3步，加2组全新状态的衰减各1步；核对12行CSV。
- 从报告原始数据复算两批评估、CE/BCE与mask/序列损失、4种回归更新安排和5次调度的实际lr/下一次lr。
- 元数据ID/顺序、related ID和前置文件存在；一级标题唯一、details闭合、每篇6个答案容器，共18个。人工读回与核算18份答案另行完成，未把容器计数当答案正确性证据。

## 交接文件

正文：

- docs/zh-cn/course/04-neural-networks/data-and-batches.md（407）。
- docs/zh-cn/course/04-neural-networks/loss-input-contracts.md（408）。
- docs/zh-cn/course/04-neural-networks/optimizers-and-learning-rate.md（409）。

代码与说明：labs/15-batches-loss-optimization/batches_loss_optimization.py、check_examples.py、requirements.txt、README.md。

维护记录：本笔记、torch-optimization-validate.py、torch-optimization-validation.json和上面的正式输出目录。只在分配路径写入，未运行共享build，未改共享环境。

## 尚未覆盖的范围

本批分配的正文/实验/作者验证已完成，等待根代理独立内容与网站验收；不代表第四编或整书完成。保存续训、dropout/BatchNorm、进阶调度和真实模型的优化器比较属于后续任务，本批不以缺失页占位。

来源阅读未覆盖范围保留如上：DataLoader网页153–179的截断部分、StepLR.png、Adam/AdamW原论文、全部优化器API方法、C++后端、GPU/fused/capturable等分支运行。本批没有将这些标为通读或验证。没有做多进程加载、CUDA、混合精度、分布式及其他平台安装测试。
