# Lab76 保存结果审读

2026-09-21。审查者 `/root/kl_independent_review`。**参与披露：本人是 1214 原研究与 fixture 设计作者；Lab76 实现由 olmo 完成、首次执行与独立源码审查由 root 完成，本人未参与该实现或运行。** 本记录独立核其保存结果，不冒称完全独立于原设计的研究。

**结论：当前唯一 fixture 的保存身份、全部已存路由/排列/复制关系、33 对标量与原数组对应、有限性及载荷/调用账核对通过，未发现实质问题。** 原包未改。本轮没有重新派发、计算矩阵、求 Y/L/梯度，未 import Lab/Torch、调用 CLI 或原检查函数。

## 1. 实际阅读范围

全文回读 `training-systems-expert-parallel-design.md`（97 行）及 JSON（90 行）；全文读独立设计审查（155 行）、lab-root-review（19 行）与 results-root-record（19 行）。设计版本仍是 `edae9367…60ca81` / JSON `13c3ea5f…678ca1`，原文资料与 notes 结论继承此前固定研究，没有新通读 Core/Megatron/论文。

本轮直接读了五个实现文件全部正文：candidate.py 1–193、reference.py 1–57、checks.py 1–234、protocol.py 1–105、run_lab.py 1–136。采用其记录字段、原调用及保存核验边界，未执行源码。README/作者 handoff 本轮未重读，不把 root 的完整源审当作本人重复读取。Lab config 以字节/JSON 与已读设计核合。

| 本轮读取的三份背景记录 | 字节 | SHA256 |
| --- | ---: | --- |
| `training-systems-expert-parallel-design-independent-review.md` | 16490 | `ab534966fc08d5a248b12edef1b4dbd7c978806fa5f0863c426803a32e21ce7f` |
| `training-systems-expert-parallel-lab-root-review.md` | 2738 | `2d4a17841a3fd9318d9e4154946c689ddbec9bea244a85e17884735d81130697` |
| `training-systems-expert-parallel-results-root-record.md` | 2121 | `3ca06ffe7e8f9fd76c0001fb40d9462b2f0403bd01b08aa5df32294214f51b6f` |

原保存文件经完整 JSON 解析，全部数组参与形状/身份/复制/有限性检查；没有把重复行全部打印出来。完整参照输入、中间输出、Y/L/dX/dW、33 条 pair 和关键 metadata 已直接输出阅读。原报告中的 2956 个数值出现位置（包含重复副本、计数及容差，**不是独立参数数**）均为有限值。

## 2. 原包身份

位置：`labs/76-expert-dispatch/results/reference-v1/`。

| 原文件 | 字节 | SHA256 |
| --- | ---: | --- |
| input.json | 3578 | `13c3ea5ff15e4c84a02504758a8a54edbd75db4e106ffba89aa850f903678ca1` |
| manifest.json | 1976 | `f011430444c583aebbcdafb17df7f21a08cc70687c939385056eaf56f9c37e6f` |
| report.json | 180512 | `5178c698caf7d6bfb9279b2ae94919b90fcd64ad0abdc823447dc4a08a574d9f` |
| progress.json | 180512 | `5178c698caf7d6bfb9279b2ae94919b90fcd64ad0abdc823447dc4a08a574d9f` |

manifest 中三份 artifact 与九份 source/contract 的字节/SHA 逐项匹配当前文件；九份为五 Python、config、设计 MD/JSON、notes。README 不在其中。input 与 Lab config、冻结设计 JSON 原字节相同；report/progress 完全同字节，config/input_identity/sources 对应一致，complete/stage 完整，无 failure.json。

参照保存环境为 PyTorch `2.8.0+cpu`、CPU、`torch.float64`，记录 num_threads=20。Python 完整版本为 `3.12.10 (tags/v3.12.10:0cc8128, Apr 8 2025, 12:21:36) [MSC v.1943 64 bit (AMD64)]`。这些来自原报告；制作时间戳不能用作模型 benchmark。

## 3. 全部已存路由与两个排列

使用原设计字面顺序作独立只读关系核对，没有调用 candidate 的 pack/transfer/permutation，也没有按输入重新生成向量缓冲区。检查所有 8 个 route_id 的 token、slot、expert、source/destination、门权与 X 行身份；每个 `(token,expert)` 唯一，每 token 对应两条路径。

已存第一层 source 打包为 `[0,2,1,3]`、`[4,6,5,7]`；目的端接收为 `[0,2,4,6,5]`、`[1,3,7]`，专家次序为 `[0,4,6,2,5]`、`[1,3,7]`。owner0 第二层 permutation=`[0,2,3,1,4]`、inverse=`[0,3,1,2,4]`，逐位置核 inverse[p[i]]=i，且核已存 old/new 行的对应；没有把第一层恰好自逆的性质套到第二层。

前向和反向的八个阶段 `source_original/source_packed/destination_received/expert_ordered/expert_outputs/destination_restored/source_returned_packed/source_restored`，共 **128 个保存行出现位置**均检查顺序、身份、形状及复制。返回四阶段的完整行等于对应已存专家结果。全部 combine_contributions 的 route_id/token/source/向量与该路径结果吻合；这是复制和归属核查，**没有把贡献重新相加计算 Y/dX/dW**。

send splits=`[[2,2],[3,1]]`，receive splits=`[[2,3],[2,1]]`，逐 source/destination 核转置。专家 route IDs=`[[0,4,6],[2,5],[1,3,7],[]]`，负载 `[3,2,3,0]`；owner 负载 `[5,3]`。原报告没有测试空 owner，四个 split 也都非零，不能把空专家解释为零长度 EP 通信后端已验收。

## 4. 权重、空专家与 33 对结果

反向全部八阶段的 g 行及 `backward_to_expert` 消息向量等于原输入 G[token]，没有在发送记录中提前乘门权。每条反向专家结果的 cached_weight 与同 route 的前向门权及原配置相同，x 身份也一致。weighted_g、dW_contribution、dx_route 均完整保留且 shape/finite 正确；本轮没有重新求它们。

前向已存 z/weighted_z 还逐路径对照了参照 `all_expert_outputs[token][expert]` 与 `weighted_expert_outputs[token][expert]` 的对应原值，只作两个已存数组的相等关系，没有计算 W×X 或 w×z。权重应用位置的代码证据为 candidate.py:128–144、167–190；同一方向不应再额外加权，反向使用前向乘法节点的导数并非重复前向加权。

参照保留了全部 `[4,4,2]` 专家输出，包括未路由专家3；其 dW3 是 `[2,2]` 零数组，候选同形同值。报告的 `empty_expert_gradient_is_tensor=true` 与 shape 记录，结合 reference.py:47–56 直接保存 autograd 返回 tensor、没有 None→零转换，支持这次运行的真实空专家梯度记录。本轮没有重新构造 tensor 或运行 autograd 来验证该类型。

33 条比较的 `(name,index)` 覆盖完整且无重复：Y 8、loss 1、dX 8、dW 16。每条 candidate/reference 值均逐坐标对应两条路径原数组，再独立核已有值之差、原 `atol+rtol*abs(reference)` 与 passed；最大绝对差为 0，原容差保持 `1e-12/1e-12`。这只是已存 pair 算术，不是重新计算输出/损失/导数。

以下仅摘录原值，以便核正文，未重新求值：

- Y=`[[1.25,3.25],[0,4.5],[0,-4],[0,2.5]]`；L=`2`。
- dX=`[[-2.5,0.25],[1.5,2],[-2.25,1.75],[1,4.5]]`。
- dW0=`[[0.25,2.5],[7.25,-2]]`；dW1=`[[-1.5,3.5],[0.5,0.5]]`；dW2=`[[1.25,5],[3.25,1.5]]`；dW3=`[[0,0],[0,0]]`。

## 5. 消息、检查和实际调用账

32 条已存消息恰好覆盖四方向×八个 route_id，逐条核发送方/接收方、向量角色、完整向量与原输入或对应已存输出的复制关系。共20条远端记录、12条本地记录；这相当于五条远端路径分别经历四方向，不能误说有20条不同原始路由。

| 方向 | 远端记录 | 向量发送 B | 门权发送 B | 小计 B |
| --- | ---: | ---: | ---: | ---: |
| 前向到专家 | 5 | 80 | 40 | 120 |
| 前向返回 | 5 | 80 | 0 | 80 |
| 反向 G 到专家 | 5 | 80 | 0 | 80 |
| 反向 dx_route 返回 | 5 | 80 | 0 | 80 |

逐条累加得到远端向量 320 B、首次门权 40 B、合计360 B，与原 logical_payload 一致；本地消息计0网络发送。完整 Python 行字典里的校验 metadata 并不意味着整份字典都计入网络；没有重计接收，也没有纳入索引/split/协议/缓冲/router梯度/expert-DP 同步等排除项。真实网络调用仍为0。

七组原 checks 的 details 数逐数组计为 **30、494、6、24、67、72、5，总698**；组名与设计对应，status 和逐条 passed 均通过。四条路径阶段 attempted/completed 各1，合计2F2B；autograd1、analytic_backward1 是这两次 B 的分类，不能再加成4B。参照前向完整16个 token-expert 行，候选前/后向各8条路径，不是相同工作量性能比较。updates、RNG、router/TopK、FD、特殊函数、实际通信、benchmark 全部记录0。

## 6. 结论边界

原 run 与唯一 foreign-cwd verify 的 exit0 由 results-root-record 提供；本轮未再执行。protocol.py:71–105 显示该 verify 读取当前身份匹配的 checks 模块作已存 shape/ID/复制/差值检查，不导入 candidate/reference/Torch；本轮连这个检查模块也没有 import，而是独立标准库读取同一原包。

本轮只做文件 SHA/JSON、完整保存数组形状/有限性/身份关系、原比较值差与容差、计数和载荷求和。没有重新 dispatch、W×X、z、weighted_z、Y、L、weighted_g、dW/dX 贡献或聚合求值，没有额外 fixture/训练/通信/故障/后端/浏览器测试。未改原包、源、README、设计或 Git。

结果只支持固定路由、线性无 bias 专家、float64、两个逻辑 owner、dropless/no padding 的这次对照。没有验证 router、非线性专家、容量丢弃、空 owner、零 split、真实 Megatron/DeepEP/TE/NCCL、EP folding 多组通信、质量或性能。当前结果可交正文采用，不建议为本次审读增加重跑或随机扫描；本记录到此封版。
