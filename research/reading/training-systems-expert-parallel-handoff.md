# 1214 专家派发研究交接

2026-09-21，`/root/kl_independent_review`。本轮限定研究完成并停止写入；**不是章节/Lab/数值执行验收**。没有改课程、任何 Lab 或 Git。此前 Lab74 九文件与作者交接保持封版，未执行。

## 完成文件与入口

- `training-systems-expert-parallel-acquisition.md`：先定范围/0 执行预算，保留最初获取状态与最新完成阶段。
- `training-systems-expert-parallel-reading.md`：真实阅读者、复用原论文身份、页面与源码逐范围台账、未读边界。
- `training-systems-expert-parallel-notes.md`：面向教学的派工单、两次排列、权重一次、空专家/容量/padding、实际 EP folding 组表、解析反向和载荷口径。
- `training-systems-expert-parallel-design.md/json`：唯一固定例及保存/失败/只读核验合同。
- `training-systems-expert-parallel-sources.json`：13 个上游/提取缓存的路径、URL、字节/SHA、真实范围与静态检查。
- 本 handoff 与 `training-systems-expert-parallel-freeze.json`：最终包身份；freeze 不包含自己，避免循环 hash。

源码固定 `core_v0.15.0` commit `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`，tag 解析继承 1212 已有台账。官方 0.15.0 MoE 页面是本轮完整阅读的 491 行 article（含完整 Bash、表和 ASCII 图）；页面 HTML 把容量 PNG 注释掉，本轮从固定 commit 另取并实际看图。官网页面包含与固定源码不一致的后来字段，两个身份分开，不把 URL 上的版本号当页面永不变的保证。

Switch v3 40 页与 DeepSeek V3 v2 53 页原文阅读**继承原研究记录**；本轮只回读相应笔记，未冒称重新读原论文。源码采用范围是完整 AlltoAll dispatcher 类、permute/unpermute 等完整 helper、专家前向与明确 group 初始化片段；没有读整库、DeepEP/HybridEP/TE 后端、完整 router 训练和 optimizer 全栈。具体行号见 reading，不以文件下载或 AST 成功代表通读。

## 值得进入正文的结论

1. top-k 复制的是路径，原 token/目标数不翻倍；`(token,expert)` 身份不能丢。alltoall 前后两层排列要分别记录；回填是加法。
2. 固定 alltoall 路径已在专家内带门权，最终 unpermute 不再乘一次；一般非线性专家不能把门权任意移到输入前。
3. `get_capacity` 有 ceil 且使用本地路由输入范围；容量 padding 可以搬原 token 内容并用零权重消去有限贡献，不等于所有 padding 都是零输入。
4. 空专家和整个 owner 无 token 不同；源码保留了相关图路径，但本轮没有执行验证后端。fixture 只含空专家，未测试空 owner。
5. 固定源码使用 dense/expert 两套 generator；notes 的 8-rank 纸面例给出 dense DP 与 expert-DP 不同的实际组成员。不能普遍相乘 TP×CP×EP×DP。
6. 负载和逻辑字节数不能推断时间、峰值显存或专家能力。

页面/注释边界亦已记录：group-limited 文档 top-2 在函数体为 `topk // group_topk`；position drop 分支未显式保证稳定的原位置优先；普通 token_combine 的 DeepEP 注释与函数体不符；页面 quantization/HybridEP 字段与采用源码部分分支有差异。这里只收窄教材采用表述，不扩为框架审计。

## 唯一 fixture 与未来预算

4 token、4 个 2×2 无 bias 线性 expert、2 owner、固定 top-2，共8路径；expert3为空，owner负载纸面为5/3。保留梯度的理由是检验重复 token 梯度归并和专家带权梯度，门权/离散 router 不求导。

计划全量 Torch float64/autograd 1F1B 与标准库派发/解析候选 1F1B，合计2F2B、1autograd、1解析反向、0update/随机/FD/特殊函数/真实通信/计时。全量参照16个 token-expert 行，候选8行，二者不是性能对照。Y/L/dX/dW 共33对标量，有限且使用预定容差；结构与分组按ID精确核。

逻辑5条远端路径各2个float64，四个hidden/gradient方向合320B，加一次固定门权发送40B，共360B；只计远端发送、不重复算接收，排除metadata/协议/DP同步等。该值是输入合同推导，未执行或测量。

设计 MD 当前 SHA `edae936781b8561cab3a5fe3066f00da9080f609ed2a484a6c24d70f6609ca81`；JSON `13c3ea5ff15e4c84a02504758a8a54edbd75db4e106ffba89aa850f903678ca1`。notes SHA `5fef79cb9b66779a29c666a94fc3d013df5cc5f911b7d4bcea02a6022aeb1048`。其它最终身份由 freeze 统一记录。

## 实际检查和未完成事项

实际只下载/复用文件、HTML 文本提取、读文字/图、7 源 AST、JSON 解析与 SHA/字节核对。没有 import Torch/上游/Lab，没有任何机制、派发、矩阵、特殊函数、模型、训练、进程或 benchmark 执行。设计 metadata 是纸面列举；未跑程序验证其数值，未预填 Y/L/梯度结果。

后续由 root 接收研究与独立审设计；是否实施另行分配。尚无 Lab 实现、首次运行、独立数值验收或正式章稿。真实 GPU/后端层只是条件化设计，不能声称已有测量或因 CPU 逻辑正确就自动通过。
