# 1214 / TS-F：唯一专家派发设计独立审查

日期：2026-09-21。审查代理 `/root/sharding_chapter`，设计研究代理 `/root/kl_independent_review`。本轮只写本文件；1213 三份课程候选保持冻结，没有修改本设计、其他研究、docs、labs、上游缓存或 Git。

**结论：在当前固定路由、无 bias 线性专家、两 owner、dropless/no padding、固定门权不求导的范围内，没有发现阻断实施的设计错误。** 16 个独立参数、33 对标量、两层排列、split 转置、反向 SUM 与 360 B 发送口径相互一致。可以进入实现前静态审查；尚未证明任何候选实现正确，也没有得到 Y、L、dX、dW 的数值结果。

## 1. 实际阅读与固定身份

亲自完整读取下列五份研究文件。没有将笔记中继承的 Switch/DeepSeek 原论文通读改记为本人新读；本轮没有打开那些 PDF、通读 MoE 官网或扩审后端。

| 文件（均在 research/reading） | 字节 | SHA256 |
| --- | ---: | --- |
| `training-systems-expert-parallel-notes.md` | 11561 | `5fef79cb9b66779a29c666a94fc3d013df5cc5f911b7d4bcea02a6022aeb1048` |
| `training-systems-expert-parallel-reading.md` | 7716 | `7a6b8fa9bf091d628317094c2d1436c66b6f194eedec0bd626aa41a970078cd0` |
| `training-systems-expert-parallel-design.md` | 9851 | `edae936781b8561cab3a5fe3066f00da9080f609ed2a484a6c24d70f6609ca81` |
| `training-systems-expert-parallel-design.json` | 3578 | `13c3ea5ff15e4c84a02504758a8a54edbd75db4e106ffba89aa850f903678ca1` |
| `training-systems-expert-parallel-handoff.md` | 5111 | `26c292454bd6be7850111e5d575f98191c2e1a5c6b90519fdda154c712162431` |

JSON 用标准库成功解析，schema/status 和已保存 planned/current 计数按字面读取。没有编写或执行派发表生成、排序、通信、矩阵、loss 或梯度程序；以下路由/排列是对原设计的纸面对照，不是新派发仿真。

为核对采用的源码依据，亲自只读固定 Core `core_v0.15.0` 提交 `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`。本地文件位于 `.references/training-systems-expert-parallel/`：

| 原件与身份 | 本人实际行段与观察 |
| --- | --- |
| `parallel_state.py`，87545 B，`94e25846f2cbca3548be66b72957a6f44ee2ad022c2ed2b577e6374d7bbf97eb` | 242–348、413–488、514–544、686–826、1119–1223。完整 rank helper/RankGenerator、初始化签名与两个 generator/相应专家组采用段；1223 到分支中间，不称完整初始化函数或全部专家组方法。 |
| `mappings.py`，20524 B，`4dbbe88b381dc92d276cfda9c3ba30962ec475207ebc16bed14658a512dbb05d` | 420–461，完整 `_AllToAll`；forward 存 input/output splits，backward 对调两者，未调用这个类。 |
| `moe_utils.py`，42525 B，`a26371f6759d8f509c69c71a73f86f852b2deab6c94a958b8905a6d7c940dc3c` | 219–411，完整 permute/unpermute 与后续 sort helper 的起始片段；重复 token 的取行与回填加法，未读完 sort helper 或整个工具文件。 |
| `mlp.py`，16606 B，`f774e53337febdd1257e93f2b9e2b4d549baf34bfb235a103a1d95f5bbdab39f` | 140–234，完整采用的 MLP.forward；非线性后的门权、第二线性层与 bias 带权分支。没有读构造、fused kernel 或 TE 实现。 |
| `token_dispatcher.py`，57734 B，`8b2a845777cddb605334730b994be756f98c0a8158f2f2d054c5233484fc1606` | 736–820，从 combine preprocess 尾部，经完整 token_combine/combine_postprocess 到下一 helper 边界；返回时 split 反向、最终 unpermute 未再次传 probs。未通读整个 dispatcher 类。 |

工具只读文字、解析 JSON 和计算文件身份 SHA，没有 import Torch/上游模块、没有创建分布式组。本次不扩大官网容量/drop/FP8/DeepEP 等其它结论的审查；那些采用边界保留原 reading，不因本审查而升级成后端验证。

## 2. 参数、列向量与比较坐标

四个专家各有一个 2×2 的无 bias 矩阵，因此独立可求导参数为 16 个。X 的 8 个坐标是输入导数对象，不计模型参数；固定 P/门权不求导。

设计用列向量关系 `z_te=W_e x_t`，W 存储为 `[expert][out][in]`。输入虽然以行列表存放，取一条 x 后的数学方向仍是列向量。参照若对行批 X 使用常规右乘，必须使用对应 `W_e.T`；不能因为列表按行存就改成 `X @ W_e`。

已有解析式的维度正确：`W_e.T g_t` 返回输入维，`g_t x_t.T` 的两个轴是 out/in，与 W 相同。每条路径都带给定门权一次，dX 按同一 token 的专家路径 SUM，dW 按同一专家的所有来源 token SUM。本审查只核这份链式法则关系与形状，没有将 X/W/G 数值代入求导。

比较对象应完整保留：Y 8 个、标量 L 1 个、dX 8 个、dW 16 个，总 33 对。有限性必须先通过，再使用设计中的 `atol=1e-12, rtol=1e-12`；不能把缺失的梯度、None、NaN 或未执行的路径填成零来凑满 33 对。

L 是给定 G 与 Y 的内积，无 mean 分母。G 已经是原 token 输出的上游梯度，既不除 top-k，也不除 owner 或 token 数。一次 token 被派两次不产生两个训练目标。此项设计清楚且与固定 P 的参照一致。

## 3. 独立 P 与路由表

原 JSON 的每个 P 行与两条固定路由对应：token0 使用专家0/2 的 1/4、3/4；token1 使用专家1/2 的各1/2；token2 使用专家0/1 的 3/4、1/4；token3 使用专家0/2 的各1/2。其余列为零，专家3整列为零。四行均与设计表相符。

P 是另写的完整字面矩阵，参照不通过候选的 routes/排序 helper 动态重建它。静态配置一致性检查可以发现两份手定输入不一致，但不能让参照在运行时借用候选的寻址来“修正”P，从而失去独立性。

参照计算完整 4 token×4 expert 的 16 行输出，再按 P 归并；候选只计算 8 条选中路径。前者多算未选专家是有意的正确性参照，不应被记录为性能劣势或当作同等工作量 benchmark。

专家3的全部输出仍连接在参照图中，再乘零 P，因此目标对该专家参数的梯度应为形状正确的零 tensor。候选以完整形状的零 accumulator 留下空专家梯度。两种表示要比较一致，不能把候选无调用的空专家写成丢失参数；本轮不计算或预填任何 dW 数值表。

## 4. 八条派工身份与 split

下面只对原设计的静态 metadata 逐项核对。route_id 在本例按 `2*token+slot` 区分每一条唯一派工：

| route_id | token | expert | source | destination | 本地/远端 |
| ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 0 | 0 | 0 | 0 | 本地 |
| 1 | 0 | 2 | 0 | 1 | 远端 |
| 2 | 1 | 1 | 0 | 0 | 本地 |
| 3 | 1 | 2 | 0 | 1 | 远端 |
| 4 | 2 | 0 | 1 | 0 | 远端 |
| 5 | 2 | 1 | 1 | 0 | 远端 |
| 6 | 3 | 0 | 1 | 0 | 远端 |
| 7 | 3 | 2 | 1 | 1 | 本地 |

据此，专家负载 `[3,2,3,0]`、owner 负载 `[5,3]` 与本地3/远端5一致。八个 `(token,expert)` 唯一，但每个 token 当然出现两次。

发送 count 的行是 source、列是 destination：`[[2,2],[3,1]]`。目的 owner0 从 source0/1 分别收2/3条，owner1 收2/1条，因此 receive splits 按目的列出为 `[[2,3],[2,1]]`。它们属于同一 count 矩阵的两个观察方向，不能把发送行不加转置当成接收行。

固定 `_AllToAll.backward` 交换 input/output split 的代码支持相应反向搬运语义；它自己不替你完成“不同路由对应同一 token”的加和。后者仍属于原 token 侧的回填/复制反向关系。

这份 fixture 两个 owner 都有收到的工作，四个 source→destination 数也都非零。它不仅没有测试整个 owner 为空，也没有测试零长度 EP 发送/接收 split 的后端能力。专家3的空列表是本地专家分组的零长度，二者不可互换。

## 5. 两层排列与逆映射

第一层是 source 的发送打包。source0 的原 route_id 顺序 `[0,1,2,3]` 变为 `[0,2,1,3]`；source1 的 `[4,5,6,7]` 变为 `[4,6,5,7]`。这都按 destination、expert、token、slot 的约定顺序排列，JSON 预期相符。

第二层发生在目的端。owner0 先按 source 顺序收 `[0,2,4,6,5]`，再整理成专家连续的 `[0,4,6,2,5]`；owner1 收 `[1,3,7]`，都属于专家2，本地顺序不变。这些是**路径行的位置重排**，不改变原 token/expert/weight 的身份。

实现前宜固定一种映射表示，例如 `new[i]=old[p[i]]`，则 inverse 满足 `inverse[p[i]]=i`。按这个定义，owner0 第二层位置排列为 `[0,2,3,1,4]`，inverse 为 `[0,3,1,2,4]`；不是随意把同一个数组再用一次。source 两份第一层位置排列都是 `[0,2,1,3]`，在本例恰好自逆，但不能把这个巧合当通用算法。

前向返回时应先逆转目的端的专家排列，恢复按原 source 的分块，再按反向 split 返回；回到源端再恢复各 route 的身份并按原 token 累加。反向 G 的派发及 dx_route 返回也要复用相同 route_id 和已声明的顺逆关系，不临时换一个只在 shape 上吻合的排序。

最终的 `route → token` 不是一个普通双射置换：8 条路径回到4个 token，需要 SUM。只有那两层对八条唯一派工的重排才有普通逆映射。固定 `unpermute` 从零结果开始用 `index_add`/`scatter_add`，正好支持这个区分。设计已经要求累加，实施时不要因“逆置换”一词把重复 token 写成覆盖。

本节只列位置关系，没有对 X、专家输出或梯度做一次实际派发，也没有新增 fixture。

## 6. 门权一次与反向贡献

本例前向合同明确为先算专家 z，再得到 weighted_z，最终回填只相加。若专家 owner 已经乘门权，source 再乘一次就会变成平方权重。单层线性专家有某些可交换性，但设计特意固定这个位置，有助于与一般非线性专家区分。

固定源码的 MLP 在非线性后使用 per_token_scale，并对输出 bias 作相应带权处理；alltoall 路径的 `combine_postprocess` 最后调用 unpermute 没有再传 probs。通用 unpermute 支持 probs 并不表示所有调用者都要再传一次。本人读取范围只支持上述具体路径，不能证明所有 fused 或 apply-probs-on-input 配置。

反向发送的是未带权 G。专家 owner 使用此前保留的门权，在 dW 路径贡献与 dx_route 中各按链式法则出现一次。这里“前向乘过一次、反向又用一次”并非双重加权错误：它是在不同计算方向上应用同一个乘法节点的导数；错误是同一方向重复把已经带权的输出/上游再额外乘一遍。

每个专家的 dW 汇集处理过的全部 token，不按专家工作条数取 mean；每个原 token 的 dX 汇集两条专家路径，也不因 top-2 取 mean。门权是固定输入，没有 router/门权梯度，更没有 TopK 离散选择求导。本审查没有数值计算这两种贡献。

## 7. 360 B 的统计对象

五条远端路径，每条有两个 float64 元素，所以每个向量方向的指定发送载荷是 80 B。前向 X、前向已带权返回向量、反向未带权 G、反向 dx_route 共四个方向，向量载荷共 320 B。

每条远端路径再随 X 发送一个 float64 门权，共40 B，并在专家 owner 保存到反向，反向不重新发送。于是合计360 B，设计 MD/JSON 与其“320+40”口径相同。

这里计算的是本固定逻辑事件模型下所有 owner 的**远端发送**：

- 本地3条路径不计网络发送。
- 接收端读到同一载荷不再加一次，不能又报720 B作为同一个口径。
- 重复 token 分别给两条专家路径记行；没有额外实现 token 合并传输或复用优化。
- 不含 route_id、索引、split/长度交换、协议头、buffer复制、router梯度、expert-DP梯度同步。

因此它不是完整训练通信量、实测网络字节、峰值内存或耗时。真实 Megatron 某个配置的门权布局、合并与后端行为可能另有差别；当前360 B只绑定这份原创设计，不属于源码性能复现。

## 8. EP folding 纸面表的采用范围

固定 `RankGenerator` 要求同一个 generator 中 EP 或 CP 至少一项为1；初始化实际创建 dense 与 expert 两个 generator。默认 rank order 为 `tp-cp-ep-dp-pp`，helper 使用前缀乘积作为轴 stride。

notes 的 world=8、PP=1，dense TP=2/CP=2/DP=2，给出 `r=t+2c+4d`；expert-TP=1/EP=2/expert-DP=4，给出 `r=e+2d_e`。源码中 dense 的 EP=1、expert 的 CP=1，且 expert-DP 按同一 world_size 除 expert-TP×EP×PP，支持这份表的两个不同坐标分解。

所以 EP 对应 `[0,1]`、`[2,3]`、`[4,5]`、`[6,7]`；expert-DP 对应 `[0,2,4,6]`、`[1,3,5,7]`。dense DP 仍是 `[0,4]`、`[1,5]`、`[2,6]`、`[3,7]`，并非同一个组。notes 的其余 dense TP/CP/DP+CP 表与这两个坐标式一致。

这里核的是给定源码版本、默认 order 和这些大小下的纸面坐标，未调用 group generator 或启动8进程。它说明不同专家的派工组与同一专家副本的梯度同步组不能混用，也不能把 TP×CP×EP×DP 直接相乘成16卡。

唯一 fixture 只用某个 EP 组的两个逻辑位置，没有模拟其余 expert-DP 副本，也没有验证 attention TP/CP 到 expert 布局的实际转换、梯度平均系数或优化器。课堂可用该组表讲坐标，但不能把它列成第二项实测。

## 9. 有界工作量、独立性与保存

2F2B 的定义是两条完整路径各一次前后向：参照一次 Torch float64/autograd，候选一次标准库解析。行工作量分别16与8，不能把“都是1F”误称同等计算成本。保留一次候选反向有实际必要：它检查重复输入的梯度 SUM 与专家带权梯度，不是为了新增一个训练任务。

来源独立性足够明确：参照持有完整 X/W/P，不通过 owner 排序，不导入候选的矩阵、反向或寻址 helper。候选使用 routes 和 owner 布局。静态核 P/routes 一致是输入合同，不构成共享算法自证；未来实现应继续遵守这一分界。

原始33对结果及完整中间数据应先保留，再生成误差摘要。独立参照能支持当前固定输入的对照，不是任意输入/所有shape/全部实现的证明；所有结构身份检查也不能被一个“最大误差小”替代。

设计在运行入口先做普通条件的优化模式 guard、排他建目录、预建共享 progress、分阶段 attempted/completed、异常保存已完成内容，能约束一次运行范围。当前尚无实现，不能宣布这些措施已通过实际失败测试；本审查也不要求追加故障注入。

只读 verify 用标准库检查已保存身份、shape、ID、计数和比较关系，不导入 Torch/调度候选、不重新派发、不重做矩阵或反向。源路径从脚本位置解析、README不锁作旧报告的生成源、不得从结果目录加载Python，均有助于把读包与重新执行分开。后续实现审查需确认模块导入没有隐藏执行，当前无需新增运行验证。

## 10. 需要在后续正文和实现保留的边界

没有要求修改冻结设计的实质问题。建议后续实现优先明确以下已有合同，而非增加 fixture：

1. W 的 out/in 轴及行批右乘转置；返回的 dW 轴保持相同。
2. route_id 在两层排列与返回时不变，普通置换 inverse 与最终多对一 SUM 分开。
3. 不让参照从候选派发表生成 P，也不让候选直接拷贝参照 Y。
4. 每个方向门权只按合同应用一次；反向发送未加权 G，专家使用缓存权重。
5. 空专家3保留参数和正确形状的零梯度，但不声称覆盖空 owner 或零 EP split。
6. 33 对比较覆盖完整数组，提前拒非有限值；未执行、失败、None 不转换成成功零值。
7. 报360 B时同时写远端发送、四向量方向+一次门权、排除项与0真实通信。

本轮实际 **0 个 fixture执行、0 次派发仿真、0 次矩阵运算、0 次 Y/L/梯度数值计算、0 次 Torch 导入、0 次模型F/B/optimizer、0 次真实通信/进程/GPU/计时**。未新增 router、capacity/drop/pad、shared expert、随机/有限差分或空owner输入。仅作文件读取、JSON解析、SHA与纸面审查；没有借核验之名提前跑未来预算。

后续由 root 接收本记录并分配实现/课程。首次实际数值结果、保存/只读核验和独立实现审都尚未完成，不能把本设计结论登记为数值或真实后端验收。
