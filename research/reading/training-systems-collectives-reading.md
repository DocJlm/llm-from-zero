# 1209 通信原语：本轮实际阅读记录

状态：本轮限定研究完成，待root接收；2026-09-20。仅原始资料阅读与实验设计，没有导入 Torch/NCCL/MPI，没有启动进程、通信、模型、计时或安装。下载与索引不计全文阅读。

## 已有资料排重

- `training-systems-course-planning.md`：全文实际读取。继承其中指向的历史台账，不将它引用的整套源码/PDF算本轮重读。
- `smollm-playbook-notes.md`：全文实际读取。基础设施笔记区分 NCCL bus bandwidth、算法带宽和物理链路带宽；不同拓扑/消息长度的曲线不能泛化所有集群。原 MDX 与全部原图本轮未重读。
- `language-batch11n.jsonl`：唯一 Notebook 台账完整读取。旧示例 world_size=1 和仅 rank 0 进入 collective profiler 的边界，说明单卡输出不构成通信证据；本轮不重跑。
- `language-batch31b.jsonl`：assignment2 原文记录全部字段读取。继承 Spring2025 v1.0.4、37 页的原作者阅读，重点 p25 全局/本地 rank、p27 有效目标加权、p29 CPU wait 与 CUDA stream。没有把此笔记阅读登记为本轮 37 页原论文阅读。
- `language-batch11k/11l.jsonl` 仅按路径筛选；此次 collective 关键字筛选无显示条目，不记阅读原代码。
- `curriculum-training-systems.md`：1209 完整9行；1210/1211/1214 与 TS-E/TS-F 规划匹配段。首次大范围搜索和组合输出有截断，未显示内容不补计已读。

本轮选择重新核 PyTorch 2.8 的通信接口和 NCCL 固定版本页面，补齐 API 边界；不重做 CS336 作业，不沿部署产品或模型并行扩审。

## 固定版本与早期阅读状态

PyTorch 固定 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`（2.8.0）。NCCL 固定 2.27.3 文档档案；它是教学 API 的明确参考版本，不声称当前项目 CPU 轮子带有 NCCL，也不声称它恰是所有 PyTorch 2.8 GPU 发行包捆绑版本。

初始在线读 NCCL 2.27.3 `usage/collectives.html` 全部正文，以及 `usage/streams.html` 全部正文。原生页面只列5种基本 collective，不能拿当前 NCCL 2.31 新接口混入2.27。后来完成其5图、点对点组合页面与PyTorch必要实现，实际范围见下表。

已在线读 Sylvain Jeaugey 2019-02-04 NVIDIA 官方 NCCL2.4 博客原文章节、错误处理代码与参考目录；未把页面新增的 AI 摘要作为依据。后来完成5个原图实际查看。博客引用的2009论文以及外链训练论文尚未读，也不引用其独立证明。

PyTorch2.8网页初次只显示入口/初始化与部分正文，正式采用范围以随后固定源码的逐段阅读为准，不将网页整页算全文。

## 本轮实际读取的固定源码与官方页面

以下路径相对`.references/training-systems-collectives/`。范围按实际显示逐行阅读填写；整文件下载不等于整文件读完。缓存中在选段之外的源码仍属未读。

| 来源 | 本轮实际读取范围 | 具体观察/教学用途 |
| --- | --- | --- |
| PyTorch `pytorch/distributed.md` | 1–153、340–396、452–503完整；其它仅标题/关键字定位 | backend/平台表；组销毁、默认world与子组；CPU和CUDA等待不同。同一语义不保证所有后端具有相同限制 |
| `pytorch/distributed_c10d.py` | 1011–1098、1142–1203、1543–1673、2322–2374、2785–2947、3005–3070、3791–4005、4318–4475、4490–4756、5177–5265、5282–5363 | 核rank转换、默认组和root的global/group参数；六原语对应函数的完整body/docstring；列表/单Tensor输入差异；all-to-all splits按dim0；new_group默认全体参与且排序ranks。部分范围包含紧邻其它函数开头，不据此宣称那些函数全读；未读初始化剩余实现、其余对象通信或全库 |
| `pytorch/Work.hpp` | 全文1–178 | C++基类注释是一般合同，不能覆盖NCCL具体override的等待行为；API弃用说明不等于本版本Python异步入口不能用 |
| `pytorch/ProcessGroupNCCL.cpp` | 198–239、580–621、631–664、744–858、3628–3668、4639–4730 | 当前流等待ncclEndEvent；blockingWait/timeout/barrier例外；`isCompleted`还可能因异常为true；异步stash与allocator生存期，不代表用户可覆写在途buffer；allgather不等长分支由多次broadcast组成 |
| `pytorch/ProcessGroupGloo.cpp` | 1377–1485、2059–2102、2239–2315 | 已有SUM reduce-scatter clone/allreduce/chunk实现，不能沿用旧版“不支持”的记忆；op局部变量没有传入调用；allgather检查同shape；alltoall_base输入连续性。没有执行后端 |
| `pytorch/ProcessGroupGloo.hpp` | 296–309 | allreduce声明缺省使用`AllreduceOptions()`，补齐上一个静态疑点的调用证据 |
| `pytorch/Types.hpp` | 112–139 | AllreduceOptions默认SUM，故不能承诺上述Gloo路径正确传播其它op；未阅读其余结构全部字段 |
| NCCL2.27.3 `usage-collectives.html/.txt` | 完整正文、5图逐张查看；先在线后本地完整文字核对 | 图中all-gather按rank拼接、reduce只对root定义结果、reduce-scatter按分片编号。5图并不展示all-to-all，不虚构第6图 |
| `usage-streams.html/.txt` | 完整正文 | 函数通常在入队后返回，跨流关系另行保证；Group内多流会施加共同依赖 |
| `usage-p2p.html/.txt` | 完整正文与全部5段示例：sendrecv、scatter、gather、all-to-all、neighbor | NCCL2.27的all-to-all可由grouped send/recv表达；每个发送/接收配对count/type，而不是所有边同包长；示例未编译 |
| `usage-inplace.html/.txt` | 完整正文及2段示例 | 原地reduce-scatter/all-gather要求对应rank偏移，不能任意别名；示例all-gather多了op参数，以API签名为准 |
| `usage-groups.html/.txt` | 全文与全部示例 | group calls和process group不是同一概念；多设备一线程/互相P2P、聚合、nonblocking GroupEnd有不同入队/完成边界；未执行C++ |
| `api-colls.html/.txt` | 全文5原语与legacy Bcast的签名/说明 | count/sendcount/recvcount、root与in-place缓冲区含义，修正inplace页示例笔误 |
| `api-types.txt` | 121–228显示选段；实际采用121–140归约类型 | ncclAvg定义是sum/组大小；不据此推全部PyTorch后端都支持AVG。其余配置条目只读显示段，不全面配置审计 |
| `nccl-2.27.3/all_reduce.h` | 1–146完整，另147–154相邻runTreeSplit开头 | runRing先归约后复制的融合primitive；runTreeUpDown上树reduce/下树broadcast。未读完整TreeSplit、其它算法、device primitives、拓扑/调优或测试 |
| `nccl-tests/PERFORMANCE.md` | 全文（Time、Bandwidth、各原语和Summary） | algbw/busbw换算，reduce-scatter与all-gather的S是全数组；指出量纲与offset笔误，不跑测试工具或读全计时实现 |
| `nvidia-blog/nccl24.html` 对应官方网页 | 作者原文全部段落、错误处理代码、参考目录、作者说明；5编号图全看。AI摘要不作证据，页外引用未读 | 双树内部/叶子角色互补，各处理半数据；8B延迟与64MB带宽不能混，ResNet图是另一负载；特定历史结果不保证当前硬件 |
| `nccl-release.html` | 仅tag→commit身份与页面定位，非全文 | v2.27.3-1解析到72d243…dbf94；作为源码身份，不作全部release notes阅读声明 |
| `nccl-tests-repository.html` | 仅默认分支currentOid身份，非README全文 | 当前头b4d5be…94d96用于固定随后读取的PERFORMANCE.md，不把整个仓库计已读 |

下载失败如实留在acquisition：最初猜`distributed.rst`为404，实际为`distributed.md`；GitHub contents API受到403 rate limit；NCCL `api/collectives.html`为404，正确是`api/colls.html`。这些没有任何正文阅读结果，也没有模型/实验失败。

## 图像实际查看记录

通过本地`view_image`逐图查看原PNG，没有重画或用图像模型解释。没有把下载过而未看的图片补记已看。

| 图 | 实際看到的内容与采用边界 |
| --- | --- |
| `figures/nccl-allreduce.png` | 四rank不同颜色输入、四份相同输出，逐元素sum；长度不变 |
| `figures/nccl-broadcast.png` | root为rank2，四rank最终均得到其内容；根不必为0 |
| `figures/nccl-reduce.png` | 只有rank2根显示输出，其余空白；不是说其它rank输出为0 |
| `figures/nccl-allgather.png` | 四种颜色按rank堆叠，输出每份含全部颜色；有rank偏移公式 |
| `figures/nccl-reducescatter.png` | 每输入分4块，四rank分别拿归约后对应块；偏移为rank×count |
| `figures/blog-Btree.png` 图1 | 32rank二叉模式，根0→16，底层奇数叶；是逻辑树示意，不是网卡物理线缆图 |
| `figures/blog-DBtree-625x346.png` 图2 | 两棵互补树，左根0右根31，内部/叶子角色转换；无需外推未读2009论文证明 |
| `figures/blog-Summit-Latency.png` 图3 | Allreduce 8 bytes，横轴96–24576 GPU，纵轴us，NCCL2.4 trees与2.3 rings；不能当64MB时间 |
| `figures/blog-Summit-BW.png` 图4 | Allreduce64MB，横轴同规模，纵轴MB/s；正文标bus bandwidth，与图3测不同消息 |
| `figures/blog-NCCL2.4-DL-625x342.png` 图5 | ResNet50，images/sec，32/256、64/512、128/1024节点/GPU，2.3 flat/hierarchical与2.4 tree对比。该页未给完训练配置；不把它精确归因于唯一算法改动 |

额外缓存`figures/blog-DBtree.png`是页头视觉资源，本轮未单独查看，不计第11张已读图，也不作为原理证据。网页中同一图片的lazy-loading占位/重复引用去重，不冒算更多图。

## 原创部分和未完成边界

原创notes从4rank小数组解释六原语、sum/均值、组与调用顺序、异步生存期、ring字节模型和后续DDP/分片/EP接口。设计固定四rank主输入、不等包长/零包、子组、16项检查与61条远程消息上限；手算预期是纸面推导，没有运行模拟程序确认。

只运行了文件检索/文本抽取、网页获取、JSON读取与来源SHA工具。没有运行标准库数值模拟，没有Torch/NCCL/MPI导入、模型/前后向、真实通信、多进程、安装、benchmark、计时采样、Git或站点构建。

未读且不采用独立结论：2009 two-tree论文及博客中训练论文；Baidu/Horovod全实现；NCCL完整拓扑、自动调优、网络插件、NVLS/CollNet与协议；Gloo通信算法内部；其余PyTorch distributed代码。后续真正需要才有界补读。本研究足以为1209写作供证据，但不是1209教材或实验验收。
