# 1210 DDP 实际阅读台账

2026-09-20，限定研究已完成。下载不算阅读；本轮仅研究与设计，无模型、Torch导入、分布式工作进程、通信或benchmark执行。PDF提取/渲染以及文件/JSON/SHA工具调用不计成模型执行。

## 继承与去重

全文读 `training-systems-collectives-notes.md`、`design.md`、`root-intake.md`。首次合并输出被截断，随后补读设计/接收及notes第144行至末尾。继承SUM与平均、组成员、调用顺序、Gloo/NCCL异步边界，不重新开原语研究。

对 `language-batch11k.jsonl`、`11l.jsonl`、`31b.jsonl`、`31c.jsonl` 做DDP/assignment2筛选，首次大输出截断；随后重新完整读11l七个DDP实现/测试条目的path/status/read_scope/knowledge_points/technical_caveats，以及31b英文作业与31c中文去重条目的同字段。没有重读原源码/PDF，没有把原作者已读范围冒称本轮全文。记录显示 Datawhale快照`3afe8d3883167c1417d796f50c24e1f039f34a01`、CS336 Spring2025 assignment2 v1.0.4已有37页文字/图完整阅读。继承的问题包括：world_size=1不证明通信；延迟到整个backward末的callback不证明重叠；按ready顺序随意通信会错配；本地均值不适合不等token；模型权重文件不足以恢复训练。原语、FSDP等旁支不因命中检索就扩读。

## 2020 DDP原论文：14页全文与14张整页图已读

固定 [arXiv:2006.15704v1](https://arxiv.org/pdf/2006.15704v1)，2020-06-28提交，题名《PyTorch Distributed: Experiences on Accelerating Data Parallel Training》。PDF 1,189,823字节，SHA `246af7a675cfb58a4110c1f92b952baa571038e0a57457459137e8c49f8fcf96`。缓存为 `.references/training-systems-ddp/paper/`。pypdf提取提示旋转文本不完整，故每页另以Poppler110dpi渲染并实际看完整PNG；渲染有Symbol/ArialUnicode字体提示，图表/勾选/算法均实际可辨。以下页码是物理页。

| 页 | 实际范围 | 教学观察与条件 |
| --- | --- | --- |
| 1 | 全文+整页PNG | 论文研究PyTorch1.5，不把历史近线性256GPU摘要当本地实测或2.8所有负载保证；等价、接口、性能是三类要求。 |
| 2 | 全文+整页PNG | 相同参数初值与同步梯度须配相同优化器状态/步骤；局部更新后平均权重不一般等价，尤其有动量时。32卡独占与256卡共享环境分开。 |
| 3 | 全文+整页PNG，图1 | Python/DDP Reducer/ProcessGroup分层；all-reduce原语求和，DDP梯度平均另有实现；模型副本独立优化器。引用“allreduce开始”不替代1209更细的入队/设备完成合同。 |
| 4 | 全文+整页PNG，图2和23行示例 | 图2对60M FP32参数测不同消息数，NCCL GPU与Gloo CPU路径不能混成同设备纯库排名；小桶启动成本/大桶延迟就绪。示例只做一更新，扩循环时需zero_grad。 |
| 5 | 全文+整页PNG，图3、算法1 | ready顺序与固定桶通信顺序不同；未用参数必须明确处理。算法1广播只画发送端是伪码，真实broadcast所有rank参加；最终回写被正文说明省略，不能照伪码抄完整实现。 |
| 6 | 全文+整页PNG，图4、no_sync示例 | 每rank本地微批累积后才同步与step；本地未用不等全局未用。不能把不通信称整个上下文任何通信都消失，也不能把局部更新后同步称等价累积。 |
| 7 | 全文+整页PNG，图5 | buffer广播和参数梯度归约不同；历史25MB桶是折中。4服务器/32 V100独占条件；文中NIC打印100GB/s未额外核物理规格，本书不转引为带宽参数。 |
| 8 | 全文+整页PNG，图6 | 图6每组不重叠基线归一为1，“speedup百分比”应据时长/倍率分母谨慎转述；不同模型/后端最优桶不同。合成输入与模型质量验证分开。 |
| 9 | 全文+整页PNG，图7–8 | 16/32GPU桶大小曲线含每100步重建/再造输入的outlier。256GPU迭代变慢仍可能有更大总吞吐；共享集群噪声不能当算法规律。 |
| 10 | 全文+整页PNG，图9–12 | 图9扩展、图10同步频率、图11MNIST loss及图12多组并发分别读。图11b大batch/lr下no_sync可伤最终loss；平滑用3阶滤波，不能只摘“无精度损失”。 |
| 11 | 全文+整页PNG | 未来改进包括按真实就绪顺序重建桶，后续2.8已需核实现而不能仍称未实现；层跳过不自动省桶载荷。相关工作入口不计被引论文已读。 |
| 12 | 全文+整页PNG，表1 | S/A、跨/内迭代、数据/模型并行的历史分类表；本轮不顺势读ZeRO/PP。历史结论需带实验条件，不推任意网络近线性。 |
| 13 | 全文+整页PNG，参考1–30 | 引文入口逐条读；正文Jayarajan[24]与参考[24]Kosaian题名不对应，课程不依此追引/采用。不会为了旁支编号疑点扩文献审计。 |
| 14 | 全文+整页PNG，参考31–40 | 完整末页，无另附录或补充算法未读。参考论文不算本轮通读。 |

本阶段完成论文全部14页、图1–12、表1、算法1与两个内嵌代码例；论文没有附录。原论文实验未复跑，未验证其软件/硬件测量。随后完成的2.8固定必要源码范围如下，不能以下载完成替代该范围。

## PyTorch2.8阶段（完成限定选段）

- `docs/source/notes/ddp.rst`全文已读；它自己声明主要设计基于1.4，正文链接有v1.7旧路径，不把2.8网站路径当全文内容已经更新到2.8。文字含两个外链图，图像像素尚未另看；论文对应概念图已读。页面新加compile段只作接口边界，不扩TorchDynamo源码。
- `torch/utils/data/distributed.py`全部150行已读：全rank同seed与epoch产生同一排列，补齐可重复前缀，drop_last是为rank数整除截尾；最后按rank跨步切片。`set_epoch`在新iterator前调用，仅保存epoch不保存样本游标。

以下路径相对 `.references/training-systems-ddp/pytorch/`，固定提交均为 `ba56102387ef21a3b04b357e5b183d48f0afefc7`。范围为本轮实际输出并阅读的一基行号，完整方法与相邻残段分开；未列部分只下载未读。

| 文件（总行数） | 本轮实际范围 | 提炼及边界 |
| --- | --- | --- |
| `docs/source/notes/ddp.rst`（225） | 1–225全部文字 | 文档有1.4历史声明、v1.7链接和后来compile说明；不能当统一2.8源码说明。两张外链图未新开像素读取；本次PDF图1–12另已完整看。 |
| `torch/nn/parallel/distributed.py`（2414） | 326–867 | 类文档326–633完整、构造638–867选段。核CPU device_ids、初始化形状/参数同步、buffer、grad平均、25MiB及bucket view；构造867以后未顺读。 |
| 同上 | 1168–1235 | 首轮bucket上限、compute_bucket_assignment调用及Reducer构造；不把默认25MiB当首轮实际分桶。 |
| 同上 | 1420–1461、1503–1640 | no_sync1423–1450完整；pre/post-forward完整。forward必须入scope，后续buffer同步标志另有作用；no_sync不禁止所有通信。 |
| 同上 | 1747–1852 | join文档与return完整，含初始/活跃rank除数、最后模型同步、额外collective须考虑throw_on_early_termination；本次设计不使用join。 |
| 同上 | 1935–2038 | register_comm_hook至2014完整；builtin hook说明只读开头。自定义hook输入不预除world size，本轮不采用压缩/自定义hook。 |
| 同上 | 2122–2190 | buffer同步predicate、`_sync_buffers`及`_sync_module_buffers`；下一方法仅到声明。广播buffer不等SyncBatchNorm。 |
| `torch/csrc/distributed/c10d/reducer.cpp`（2454） | 347–451、545–563 | dense梯度入桶355–442完整；divide_factor函数体选读（声明543未含在读取输出），默认组大小及join特殊路径。grad拷贝/别名时默认先除，再走SUM。 |
| 同上 | 650–738、869–1008 | autograd_hook650–735完整；mark_variable_ready877–938、通信hook940–953、all_reduce_bucket955–995完整，含邻近残段；就绪记录不是随意通信顺序。 |
| 同上 | 1046–1102 | mark_bucket_ready1046–1070完整，future安装1072–1081，下一方法只读开头；`next_bucket_`固定推进，防止rank错配。 |
| 同上 | 1658–1730 | finalize_backward选段，核等待future、结果转回/写回与divide_factor复位；方法末尾未完整读，不能声称整个finalizer或进程组实现全审。 |
| 同上 | 1834–1948 | 前段为映射同步方法尾部；rebuild_buckets1866–1942完整，后续方法开头。2.8已含按就绪顺序重建，不把2020未来建议当仍未实现。 |
| `torch/csrc/distributed/c10d/default_comm_hooks.cpp`（61） | 1–61全文 | AllReduceCommHook先除再SUM；Reducer默认调用`_AllReduceBySumCommHook`48–59，不重复除。FP16 hook也实际读了，但不采用/不扩精度研究。 |
| `torch/distributed/utils.py`（376） | 284–331 | `_sync_module_states`284–310、`_sync_params_and_buffers`313–323完整，下一函数仅声明；参数与可选buffer共用构造广播辅助。 |
| `torch/utils/data/distributed.py`（150） | 1–150全文 | 全局同排列、padding复制前缀、drop截尾、rank跨步切片、set_epoch；类不提供消费游标检查点。 |
| `torch/utils/data/dataloader.py`（1664） | 132–228 | 类文档135–228完整；核DataLoader的batch层drop_last、num_workers=0、prefetch和in_order边界。不读worker/队列实现。 |
| `torch/utils/data/sampler.py`（348） | 285–348 | BatchSampler全文至EOF；batch层drop_last不同于DistributedSampler的rank整除截尾。读取命令曾要求349，实际文件只到348，不虚增一行。 |

源文件的下载字节/SHA、实际范围已同步到acquisition.json。网页层只打开官方arXiv元数据页和2.8 DDP API/设计入口必要首段，主要正文阅读由固定源码文本承担；不声称另完整浏览这些HTML或其外链。没有以搜索摘要替代论文全文。

## 产物与未覆盖边界

`notes.md`按初值/全局目标/no_sync/桶/sampler/检查点组织可教结论；`design.md/json`提供两个固定CPU等价案例和条件式GPU等价扩展，未创建Lab。模型、Torch import、分布式worker、通信、GPU、benchmark均0次。没有复跑论文、CS336/Datawhale作业，没有检查整个distributed库、CUDA/NCCL实现、TorchDynamo/FSDP/TP/PP/EP；没有测量bucket重叠、吞吐或模型质量。

预设计算术仅为纸面核对：54参数、两例计数5+1与5+0、10F/10B/6step/22有效目标呈现、48个CE物理位置，以及notes内两个rank的标量梯度与sampler索引例。无机制函数、autograd、有限差分或训练执行。最后的JSON/SHA检查只验证资料身份和设计数据自洽，不构成数值实验通过。
