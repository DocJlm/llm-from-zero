# Mixed Precision / Sublinear Memory：实际阅读台账

日期：2026-09-20。任务范围是1205—1206采用的两篇原论文；不读取整库，不执行模型、GPU或上游代码。初始状态：来源版本已核，PDF正文尚未阅读。后续按实际读完的页追加记录。

## 排重与版本选择

先以`1710.03740`、`1604.06174`及两个英文题名，在`research/reading`、`research/manifests`的Markdown/JSON中检索，仅命中`training-systems-course-planning.md:66`。回读该位置前后说明：旧记录是元数据与摘要入口，不是全文阅读。在`.references`文件名检索只找到Datawhale混合精度教程条目，没有找到两篇原论文快照。这个结果限定于所检索路径/格式/关键词，不把其它可能别名资料一概声称不存在。

2026-09-20实际打开arXiv官方摘要页与提交历史后，选定：

- [Mixed Precision Training，1710.03740v3](https://arxiv.org/abs/1710.03740v3)，2018-02-15提交，ICLR 2018论文版。此前版本v1/v2分别为2017-10-10/12，本任务固定v3，不做版本差异普查。
- [Training Deep Nets with Sublinear Memory Cost，1604.06174v2](https://arxiv.org/abs/1604.06174v2)，2016-04-22提交；v1为2016-04-21。本任务固定v2。

将使用本地逐页文字和PDF渲染图同时读公式/图表；资料下载与提取不计入下方全文完成状态。固定URL、字节和SHA由同前缀acquisition记录，缓存只写`.references/training-systems-precision-recompute/`。

## 逐页记录

已取得两篇各12页PDF，pypdf逐页layout提取并用Poppler以120dpi渲染；提取共出现两次旋转文字警告，所以保留所有页PNG并实际看图，不用纯文本冒充完整图表阅读。下载/提取本身不算读完。

### Mixed Precision Training v3，第一阶段：物理/印刷第1—4页

逐页TXT全文与对应PNG均已实际阅读，页号一致。

| 页 | 实际知识点/疑点 |
|---:|---|
| 1 | 摘要给出三种技术：FP32主权重、loss scaling、半精度乘积以FP32累积。速度/近减半内存是文内条件经验，不作为所有现代训练的保证；摘要不是现代AMP接口合同。 |
| 2 | related work完整读；3.1开始明确FP16工作副本与FP32 master，不把两个词等同。前文“all tensors/arithmetic FP16”概述要与后文FP32归约例外合读。 |
| 3 | 图1逐条核：FP32 master→float2half→前反向FP16工作输入/输出→更新FP32 master。权重本身6 byte而非4 byte，所以权重存储增加50%，整体近减半依赖激活占主导。原文“所有小于2^-24都归零”忽略就近舍入边界，教学须区分最小正次正规数与舍入到零门槛。 |
| 4 | 图2a三条训练/验证路径、图2b每4000步采样的梯度指数；图3不等宽指数bin、独立零bin(67%)，不能把柱高当等宽密度。缩放8只支持此SSD条件；先scaled loss反传、再unscale、再clip/update的顺序已读，不把事后放大已归零梯度当补救。 |

### Mixed Precision Training v3，第二阶段：物理/印刷第5—12页

逐页TXT全文与PNG均已实际阅读；本篇12页完成，包含全部6图、3表、脚注和参考文献，无附录章节。没有进一步打开参考文献链接。

| 页 | 实际知识点/疑点 |
|---:|---|
| 5 | loss scaling有overflow上限，检查非有限梯度可跳过更新。3.3点积FP32累积、BN/softmax大归约FP32但读写可FP16，区分存储/累积/输出。MP通常V100而baseline Maxwell/Pascal；语音是Maxwell伪FP16，仅准确性不能冒认同设备速度对照。 |
| 6 | 表1六模型全部核读，Inception v2为70.03/70.02，其余也只是接近，并非逐比特一致；表2SSD不缩放发散，缩放8恢复。Faster-RCNN与SSD训练集不同，不能跨行归因混合精度。语音215M/2600小时与早期消融800小时不同。 |
| 7 | 表3CER英语2.20→1.99、中文15.82→15.01，较低更好；正则化只是suggests。图4三次FP32本身有差异，MP loss scale1024在其范围内；bigLSTM 50epoch/Adagrad/793K词表/8K负样本/总batch1024说明非现代decoder训练实证。 |
| 8 | 图5scale128与FP32训练困惑度近似，无缩放后期恶化；图6左右各25张人脸只能作定性质量展示。DeepBench操作2—6倍并非本论文所有端到端训练实测倍数。脚注只定位仓库，不读/不运行代码。 |
| 9 | future work承认库/框架优化尚影响整网速度；动态调loss scale/overflow跳步是后续方向，本篇没有给出等同今日GradScaler的完整状态机。 |
| 10 | 参考文献完整读，识别Faster-RCNN/历史TensorFlow教程等来源入口；没有将引用论文或代码登记为已读。 |
| 11 | 参考文献完整读，SSD/CelebA、Volta白皮书、PyTorch AD等定位；不因已读引用条目扩大源码范围。 |
| 12 | 唯一DoReFa参考条目与余页核完；确认没有正文外附录或遗漏表。 |

### Training Deep Nets with Sublinear Memory Cost v2，物理/印刷第1—12页

本阶段分三批实际读取1—4、5—8、9—12页TXT全文及每页PNG。12页全部完成，覆盖7图（含所有子图）、3个算法框、3个编号公式、附录A和参考文献；无表格编号，没有执行算法或计时。以下每行均对应已经读过的原页。

| 页 | 实际知识点/疑点 |
|---:|---|
| 1 | O(sqrt(n))明确针对中间feature maps；参数在论文目标场景中相对小，不可推出现代LLM整机状态也次线性。多一次前向不等于所有训练时间翻倍。 |
| 2 | related work承认AD checkpointing先例；与offload/模型并行正交，不要求额外PCIe交换。图计算先省略权重/参数梯度只是为了示意，不能据图把它们从训练账中删掉。 |
| 3 | 图1左网络/中梯度图/右共享分配逐项核；sigmoid backward利用输出可不依赖原输入。inplace需最后使用者条件，sharing需不重叠生命周期，不能在PyTorch中随手inplace冒认合法。 |
| 4 | 图2五步liveness计数和tag复用完整看；先释放不再使用结果只能给训练常数倍改善，反向仍用到的结果需保存或重算。分段只存边界、反向逐段重建是方法核心。 |
| 5 | Alg1逐步核：temp[k]实际存段入口；先完整前向，再逆序重跑段前向、存localtemp并反向，未执行代码。Eq1 max段内+边界O(k)，等分且等层成本下O(n/k+k)，k=sqrt(n)。正文便宜算子先丢是特定成本选择，不是BN现代状态无副作用证明。 |
| 6 | 图3镜像图与control dependency逐条看；Alg2镜像计数0保留、>=1重建，输出遍历顺序也是内存方案一部分。异质层不能盲设sqrt(n)；B扫描是在给定候选中启发式找好方案，不是全局最优证明。 |
| 7 | Alg3按近似输出大小预算分段，B不是严格运行时显存硬上限；图4子程序递归；Eq2/3省略边界常数与整除条件，k=1递归才得到log级槽位，伴随更多前向。 |
| 8 | 特征图静态报告排除参数和临时卷积workspace；另用Titan X取运行时总占用。ResNet batch32、输入3×224×224；脚注conv-bn-relu按一层计，不能拿“1000层”直接对应1000个Transformer block。 |
| 9 | 图5/6两组各左右子图：左静态feature map，右nvidia-smi total，缺点因OOM；对数轴不按线性读差值。48G大网络基准不是在同一Titan X成功实际分配48G的测量。LSTM四层/1024hidden/batch64/input50/output5000，原句“equals64”语病不补造明确协议；展开长度以横轴为准。 |
| 10 | 图7两子图共核：20 batches、Titan X、time/batch与论文约30%额外运行时，而非新设备恒定比例；可运行重叠区以sharing对照，不把OOM点编出时间。LSTM inplace同时避免每时间步单独参数梯度空间。结论与致谢完整读。 |
| 11 | references1—12完整读，确认Revolve作为AD先例、MXNet/TF作为历史框架；不据引用条目申报这些作品已读。 |
| 12 | references13—19和附录A全文。B=0先出x/y，B=sqrt(xy)初猜，再在[B/sqrt2,sqrt2 B]六点网格细化，用静态分配核成本；是经验启发式，几秒Python运行是作者历史报告，不是本次实现。 |

## 最终阅读范围

两篇合计24物理页逐页文字与PNG均完成；13个图编号、3个表编号、3个算法框、重计算附录A已读。Mixed Precision第10—12页包含长参考URL，PNG存在上游排版越界，逐页提取文字补齐URL文本；这些参考入口没有继续下载。精度论文没有附录。没有读取任何上游源码或当前PyTorch AMP/checkpoint文档；该部分遵从root后续单独分配。
