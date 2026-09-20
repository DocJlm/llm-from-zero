# 1214 专家派发：真实阅读台账

阅读者：`/root/kl_independent_review`。日期：2026-09-21。状态：限定阅读、研究笔记与唯一 fixture 设计已完成；尚无实验。

## 继承与排重

| 材料 | 本轮实际范围 | 所获与边界 |
| --- | --- | --- |
| `research/curriculum-training-systems.md` | 169–179、189–204 | 1214 从给定路由开始；TS-F 总体四个问题中本次只占专家派发一个 fixture，不重新训练 router。 |
| `moe-mtp-source-reuse.md` | 全文 | 核对 Switch 与 DeepSeek 已有研究者、版本及本轮不新增论文通读计数。 |
| `moe-mtp-switch-primary.md` | 全文 | 继承 Switch 2101.03961v3 的 40 页全文、附录 A–F 和既有图表阅读。容量是局部 group 的合同，Top1 原门权不必为 1；overflow 不等于删除序列目标。此次没有重新打开该 PDF。 |
| `deepseek-v3-primary.md` | 1–17、41–51、67、77 | 继承 2412.19437v2 的原有 53 页阅读；门权与选择偏置分开，route_scale 可使权重和不为 1，原论文 dropless 结论带其系统条件。负载图不是能力证明。本轮不增报 DeepSeek 原文通读。 |
| `training-systems-tensor-parallel-notes.md` | 103–130，重点 106–121 | 已有 dense TP/CP/DP 的 8 rank 例只限 EP=1；本次才核 expert generator，不能照乘全部缩写。 |
| `training-systems-tensor-parallel-reading.md` | `rg` 定位后读取命中的版本、范围条目，重点 68–89 对应内容 | 复用已核 tag `core_v0.15.0` → commit `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`。此处不是重新完整读 15 页 Megatron 原论文或整个上游源码。 |

初次把多个文件与网页合并输出时中段截断，仅作入口发现。上述采用范围后来分别在有限输出中补读；不把被截断的输出登记为全文。

## 新读官方页面

入口：[Megatron Core 0.15.0 MoE 页面](https://docs.nvidia.com/megatron-core/developer-guide/0.15.0/api-guide/moe.html)。原 HTML 存 `moe.html`，`moe-article.txt` 是使用标准库 HTMLParser 提取 article 的 491 行；**1–491 已完整读**，含所有正文、参数表、完整 Bash 示例、checkpoint ASCII 图、并行对照表和末尾基准条件。提取后的标题锚点和导航格式不用于推断原文内容；外链文章、脚本、Docker 镜像未因此记作已读或运行。

| article 行 | 具体阅读观察 |
| --- | --- |
| 1–75 | 发布特性、并行、router、派发及 Quick Start。dropless 是此页面给出的默认；capacity 因子和 padding 是另选行为。公式未写整数取整，需以固定实现补充。 |
| 76–143 | checkpoint 兼容图、shared expert、recompute/upcycling、DeepEP/HybridEP 使用介绍。shared expert 按 dense 部分布局，不能算成被 EP 分出去的一批 routed experts；兼容性/速度宣传不转为本书实测结论。不扩读后端。 |
| 144–248 | CUDA graph、重叠、完整参数表。动态形状会影响捕获；dtype、容量、drop policy、router 权重位置有选择。参数说明与固定代码有差异，见 notes；不能直接把本页面所有 flag 当固定 commit 都支持。 |
| 249–353 | 完整训练示例。从注释“32 GPU”到默认 NNODES=1、GPUS_PER_NODE=8 与 PP=4/EP=8 等必须一起看；示例需要环境调整，不是单机复制即能跑的教程。未执行 Bash 或 torchrun。 |
| 354–446 | mapping 建议、EP folding、dispatcher 选择、OOM、重叠。经验性“大/小消息”“更快”受模型/硬件/软件条件约束；不承诺固定 fixture 的性能。 |
| 447–491 | v0.8 Mixtral 两行映射与 H100/NVLink/IB、PyTorch 24.09/TE1.11 条件完整读；不是当前 CPU 实测。 |

页面 HTML 791–793 注释掉了容量 PNG，正文仍说“下图”。本轮从相同固定 commit 获取 `docs/source/images/moe/token_drop.png` 并实际查看完整图：dropless 的 3/6/5/2，容量 4 下 3/4/4/2，补齐后 4/4/4/4，绿色真实项与灰色 padding 分开。图下 flag 有旧拼写/换行，采用源码字段而不照图抄命令。网页中的 ASCII checkpoint 图亦在上述全文中阅读。无其它 article 内 `<img>`；网站品牌 logo 不计技术图。

## 固定源码：完整采用函数与明确片段

全部代码固定 commit `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`，缓存位于 `.references/training-systems-expert-parallel/`。**取得整个文件不等于全文阅读。** 以下范围之外均未审。

| 文件 | 实际范围 | 知识要点与边界 |
| --- | --- | --- |
| `token_dispatcher.py` | 1–72；333–861（完整 MoEAlltoAllTokenDispatcher 类） | 基类 init 取 expt_tp/ep 组；两次本地重排、EP A2A、可选 expert-TP AG/RS、逆 split、最终按 token 累加。metadata DtoH 和同步亦读完；没有运行或核 DeepEP/Flex 实现。 |
| `moe_utils.py` | 147–163；219–620；656–712；875–890；1013–1030 | 完整 get_capacity、permute、unpermute、sort_chunks_by_idxs、group_limited_topk、pad_routing_map、topk_routing_with_score_function、apply_router_token_dropping、maybe_move_tensor_to_cpu、get_default_pg_collection。重点零权重 padding、重复回填的加法、选择/权重差异及实际组入口。未读 loss/aux tracker 和 router 训练实现。 |
| `moe_layer.py` | 1–294 | imports、BaseMoELayer 完整类，MoELayer init、router/preprocess、dispatch、shared_experts_compute、routed_experts_compute、combine、forward 完整方法。局部专家连续分配、权重随 token 派发、共享路径另外相加。末尾 296–309 两方法未读。 |
| `experts.py` | 247–306；1014–1125 | 完整 GroupedMLP.forward（仅为空 owner 分支，未读其构造/底层 gmm）、SequentialMLP 的 init、FP8 padding helper、forward、backward_dw。零 token 的 owner 与零 token 的单个专家分开；代码保留空 tensor 图路径，不等于本轮验证全部后端空输入能力。未读 TEGroupedMLP 和 checkpoint 实现。 |
| `mlp.py` | 140–234 | 完整 MLP.forward，门权作用于非线性后的中间表示、fc2 bias 单独带权，因此 alltoall 最终 unpermute 不应再次乘门权。未读完整 MLP 构造与其 kernel。 |
| `mappings.py` | 420–461、535–538 | 完整 _AllToAll 类与 wrapper：反向交换 input/output splits。未把数学上的逆置换叫作真实通信实测。该文件按字节复用 1212 固定缓存。 |
| `parallel_state.py` | 242–348、413–488；514–544、686–826、1119–1285 | 完整 orthogonal rank helper、RankGenerator；initialize_model_parallel 的签名和 dense/expert generator/专家组构造片段。初始化函数其余行未读，不报整函数/整库通读。该文件复用 1212 固定缓存；采用专家大小、组成员与 dense 的区别，未审 NCCL/SHARP/优化器全栈。 |
| `LICENSE` | 1–45 | 默认许可、保留版权与不背书、后续第三方许可导言。没有逐项审完全部第三方许可；本次不复制上游实现进 Lab。 |

上述范围用文本输出实读；AST 仅列出函数边界帮助限定阅读，没有 import、eval 或执行上游函数。图的查看、提取失败的终端编码问题均不产生机制执行；第一次打印提取文本遇 GBK 编码错误后，改 UTF-8 输出并读完已保存文件。

## 本轮明确未覆盖

未重新读 Switch、DeepSeek、2019 Megatron 原论文；未读整个 Megatron 库、完整 router 训练/aux 梯度、TE/fused/DeepEP/HybridEP、NCCL 空消息/拓扑实现、CUDA graph 与优化器/保存全栈；未安装依赖、创建进程或运行任何机制。后续 fixture 是自定义线性专家语义例，不能称 Megatron MoE 完整 CPU 移植或吞吐复现。
