# 1214 原创课程候选：作者自查

日期：2026-09-21。作者 `/root/sharding_chapter`。本轮只写同前缀 `course-candidate.md`、本自查、`course-handoff.md` 三文件，未改正式 docs、Lab76、其他 Lab、冻结研究、上游快照或 Git；1213 三文件继续保持冻结。

## 候选身份

- 文件：`research/reading/training-systems-expert-parallel-course-candidate.md`。
- 标题：《专家分开存，token 怎样送去又收回》。ID `course-expert-parallel-training`，order 1214。
- 拟正式路径：`docs/zh-cn/course/12-training-systems/expert-parallel-training.md`。
- 最终 40928 B，670 行（按 LF 分割计）；SHA256 `a10a25e8af611495093fa30451a6b2c4537909cdf3204a6eb8b8aa6652fa3030`。
- 状态：完整候选和作者静态检查完成，等待 root 接收及独立审核；不是正式页面/实验/发布验收。

## 阅读来源和真实范围

本代理上一阶段已完整读完 notes、reading、design.md/json、研究 handoff，并据此写成独立设计审查。本轮沿用同一连续任务中的完整阅读和纸面核对，没有把这些内容重记成新的原论文通读。六份冻结文件的最终 SHA 与采用身份一致：

| 文件（均为 `training-systems-expert-parallel-` 前缀） | 字节 | SHA256 |
| --- | ---: | --- |
| `notes.md` | 11561 | `5fef79cb9b66779a29c666a94fc3d013df5cc5f911b7d4bcea02a6022aeb1048` |
| `reading.md` | 7716 | `7a6b8fa9bf091d628317094c2d1436c66b6f194eedec0bd626aa41a970078cd0` |
| `design.md` | 9851 | `edae936781b8561cab3a5fe3066f00da9080f609ed2a484a6c24d70f6609ca81` |
| `design.json` | 3578 | `13c3ea5ff15e4c84a02504758a8a54edbd75db4e106ffba89aa850f903678ca1` |
| `handoff.md` | 5111 | `26c292454bd6be7850111e5d575f98191c2e1a5c6b90519fdda154c712162431` |
| `design-independent-review.md` | 16490 | `ab534966fc08d5a248b12edef1b4dbd7c978806fa5f0863c426803a32e21ce7f` |

研究代理 `/root/kl_independent_review` 的官网 0.15.0 MoE article 491 行及容量图完整阅读、Switch/DeepSeek 原论文继承范围，按其 reading 原记录采用。本作者没有在本轮亲自重新通读该官网、容量图或两篇论文，也没有扩展到 DeepEP/HybridEP/TE/NCCL 后端。正文没有使用它们的性能宣传替代实验。

本轮亲自读正式 907 `mixture-of-experts.md` 1–105 行，核已教的路由/门权内容与先修标题；其余正式1211/1212/1213通过路径、ID/标题定位与静态解析衔接，没有声明本作者新读 root 后加的实验结果。此前本代理写过对应候选，不把后来正式修订自动算作全文已审。

### 固定源码选读

全部绑定 Core `core_v0.15.0` 提交 `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`，本地只读缓存 `.references/training-systems-expert-parallel/`。取得/哈希完整文件不等于全文阅读。以下是本人在独立审和本轮写作中实际读取的并集：

| 原件 | 本人已读行段 | 采用观察与边界 |
| --- | --- | --- |
| `token_dispatcher.py` | 333–820 | 上轮736–820，本轮补333–441、441–524、524–623、623–736，合并连续覆盖类构造、preprocess、dispatch、两次排列和combine，到下个helper边界。仍未读完该类821–861，不称完整dispatcher或后端通读。 |
| `moe_utils.py` | 147–163、219–411、656–712 | 本轮新读完整get_capacity与apply_router_token_dropping，沿用已读permute/unpermute。sort helper只见起始部分，不称其全文；未追加完整router/aux训练。 |
| `experts.py` | 247–306、1014–1125 | 本轮完整读GroupedMLP.forward与SequentialMLP的构造、FP8补齐、forward和backward_dw采用段。没有读GroupedMLP构造/底层gmm、TEGroupedMLP或保存全栈。 |
| `mlp.py` | 140–234 | 沿用独立审时本人完整读的MLP.forward；非线性后门权和带权bias，未读完整构造及fused kernels。 |
| `mappings.py` | 420–461 | 沿用本人完整读_AllToAll；反向交换split，没有导入或调用。 |
| `parallel_state.py` | 242–348、413–488、514–544、686–826、1119–1223 | 沿用本人读rank helper/RankGenerator、默认order、dense/expert generator与组创建片段；初始化其余部分未读，不称整个函数或进程后端已审。 |

新增/补读原件身份：

- `experts.py`：54227 B，SHA256 `49dc28b1945d165313585c6d4c102f5ac40deaf728897da7e8a0c60b9cbf2bbe`。
- `moe_utils.py`：42525 B，SHA256 `a26371f6759d8f509c69c71a73f86f852b2deab6c94a958b8905a6d7c940dc3c`。
- `token_dispatcher.py`：57734 B，SHA256 `8b2a845777cddb605334730b994be756f98c0a8158f2f2d054c5233484fc1606`。
- 其余三原件身份沿用独立审中已列字节/SHA，不另声明本轮又完整读取。

实际教学观察：容量按源侧local routing map计，ceil保留；position分支没有显式稳定原位置优先；capacity padding可能取原token再零门权，FP8 helper则追加零行；空expert与空owner代码分支不同。前向hidden与probs各有A2A，expert-TP可引入AG/RS，两层重排与反向split分开；这些代码依据未转成真实通信通过或性能结果。

本轮没有新增 Datawhale 阅读记录。内容按已批准专家派发问题独立组织，没有借官网或其他教程的主题结构代替课程。

## 内容与设计自查

1. 导入从一个token去两个专家的实际身份问题开始，明确owner负责对应专家参数及计算。选择结果先给定，不重教router训练，不将专家默认说成固定语义职业。
2. 四token、八route_id、两个owner、四专家的唯一表按冻结设计给出；重复token不增目标数，唯一(token,expert)不能意外重复。
3. 数学采用列向量 `z=W x`，W[out,in]，行批需 `X @ W.T`。16独立参数与dX对象分开，空专家参数仍存在，未把小例规模外推到真实模型峰值。
4. 先打包source→destination再在接收端按expert整理；input_splits是发送行、output_splits是接收列。owner0位置p与inverse清楚给出，不利用源排列恰好自逆的偶然性。
5. 最终8路回4token用SUM；唯一回填函数只是结构片段，使用前需身份/shape验证。已带权输出不再次乘w；一般E(wx)与wE(x)的区别用符号x²解释，没有运行新例子。
6. 深读用方阵Q的逆排列与矩形R的复制/伴随区分，说明复制反向为什么SUM；没有建立或执行R/Q矩阵。
7. 给定门权的dX与dW逐项推导，外积out/in方向明确。反向发送未带权g，owner使用缓存w，参数贡献在专家处相加，输入贡献返回原token相加，不按top-k/owner/负载取mean。
8. 负载[3,2,3,0]、owner[5,3]是metadata；不能直接推耗时倍数。空expert3不等空owner，当前四个source→destination split都非零。零tensor、None、缺失参数及未来优化器行为分开。
9. 容量ceil与local范围、所选padding分支下C×expert-TP×EP、丢弃路径与序列/损失目标分开；不替模型自动归一化剩余门权。position名称不足以证明稳定顺序，容量padding与FP8零行不同，0×NaN不清洗非有限值。
10. EP与expert-DP职责及双generator坐标完整给出，default order有独立准确锚点。world8的dense TP2/CP2/DP2和expert TP1/EP2/DP4不叠乘成16；shared expert与SUM/AVG目标条件保留。
11. 5远端/3本地，四向量方向320B+首次缓存门权40B=360B，严格只计远端发送、不加接收；索引/metadata/协议/buffer/router/expert-DP等排除项明确，未称完整网络通信量或耗时。
12. 实验76保持一份固定输入、无bias/非线性/shared/residual/capacity/padding/router。P是独立字面矩阵；完整参照16行，候选8行，不作性能对照。Y8/L1/dX8/dW16共33对，有限检查先于预定容差。
13. 回填拒覆盖不是输出目录拒覆盖的替代，两者分别说明；路径attempted/completed、失败留存、只读verify零Torch/零派发/零矩阵保留。源码/输入身份不等于算法正确性，README说明不破坏旧生成身份。
14. 六练习覆盖轴/参数数、两层逆映射、权重与链式法则、梯度归属/空owner边界、发送口径、rank2组身份。每题有具体答案；另有一个深入，总7个details。没有新fixture、故障输入或实际机制运行。

复读时发现“expert3的权重列为零”可能让人误以为W3为零，已明确改为“P中expert3列全零，W3并不为零”。另补owner的计算职责，将默认order出处定位到签名实际行段。均在最终静态检查前完成。

## 最终静态检查

候选按1–220、221–450、451–末行完整复读；局部修订另核。使用PowerShell here-string将JS/Python送stdin，只读文件、在内存转换Markdown，不写额外脚本或报告、不构建站点。

- gray-matter解析通过，ID/order正确；3个先修ID/实际路径、4个related ID齐全。
- 正式文档加候选共194个有ID节点，候选无重复，先修DAG无缺失/无环。907/1211/1212/1213均按实际正式页路径核。
- 严格KaTeX `strict:error, throwOnError:true`：87公式，22 display、65 inline；MarkdownIt+实际项目数学插件及checkMathOutput渲染也为87个`.katex`。
- 1个H1、7对details、6个精确的`展开详解` summary，7条正文站内链接有实际目标，无异常控制字符。
- 2个Python块都`ast.parse`通过；combine函数没有被调用。只对输入字典用`ast.literal_eval`，8个顶层字段逐一与冻结design.json相同，包括X/W/G、owner、expert_ids、门权和独立P。
- 冻结六份研究身份未变，三个本轮补读原件身份如上；最终候选字节/SHA如首节。没有执行矩阵/导数来生成或核对预期输出。

这些是作者静态检查，不能替代独立技术审查。源码链接使用固定commit及采用行段，但没有逐一在线访问全部外链，也没有证明此版本所有安装组合兼容。

## 未执行与未验收

本轮实际 **0 fixture、0派发/回填函数执行、0矩阵、0 Y/L/导数数值计算、0 Torch导入、0模型F/B/autograd/optimizer、0真实通信/进程/GPU/benchmark、0随机数/特殊函数/有限差分/故障注入**。理论公式、排列metadata和360B仅为纸面关系，未写入任何伪造的Lab76运行成绩。

没有读写Lab76实现或产物；后续root若实施，应另记真实范围，不能倒填成本作者已经执行。真实空owner/零split、非线性专家、router梯度、capacity/drop/pad路径、shared expert、TP/CP/DP组合、TE/NCCL/DeepEP/HybridEP、性能和任意输入均未验证。

没有全站构建、浏览器/手机宽度/搜索/书签/前后篇/图片或部署验收。公式严格Markdown渲染通过，不等于实际移动端UI通过。root接收、独立审查、正式接入及后续实验结果仍待完成；若候选修改，需更新身份并复核受影响内容。
