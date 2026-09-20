# 1212 原创课程候选：作者自查

日期：2026-09-21。作者代理 `/root/sharding_chapter`。本轮只写 `training-systems-tensor-parallel-course-candidate.md`、本自查和同前缀 `course-handoff.md` 三个文件。没有修改 docs、labs、已冻结研究或上游快照，没有 Git 操作。

## 交付身份

- 候选：`research/reading/training-systems-tensor-parallel-course-candidate.md`。
- 标题：《一层太宽，怎样拆开算同一个结果》。目标 ID `course-tensor-sequence-context-parallel`，order 1212。
- 拟正式路径：`docs/zh-cn/course/12-training-systems/tensor-sequence-context-parallel.md`。
- 最终候选 46942 B，841 行（按 LF 分割计），SHA256 `2efb5120bc10a16b01b48891277b28d510f47e9ab94b648943807c8ec74492ba`。
- 状态：完整正文候选与作者静态检查完成，等待 root 与独立审核。本记录不代表已经接入正式课程、通过网站验收或发布。

## 实际阅读范围与来源身份

本轮完整读取已由 root 推送到 `078dc8a` 的下列五份研究交接文件；最终静态检查重新计算字节与 SHA，均与阅读时身份一致。文件中的原文通读由研究代理完成，本作者没有把阅读研究笔记改记成亲自通读全部原始论文、官方文章或源码。

| 文件（均为 `training-systems-tensor-parallel-` 前缀） | 字节 | SHA256 |
| --- | ---: | --- |
| `notes.md` | 15351 | `e6af9b330397a0df6d1a2889aa61738c8bdfd7440e7a3fc0e2e9d0b286bf953c` |
| `design.md` | 8505 | `ff8aeea1e9f7525a51e767741663c34e9a1cc7948488f4054c5dfd35a24a9893` |
| `design.json` | 5832 | `3ff7b4feed10a82b4ed22ed110b0ce9b1939688868fa3a88cef1ae09e6cf8f01` |
| `reading.md` | 14542 | `6abf06a0d7a1d50529f2c65726a1fd502a0567660b404e164b2874cf8e6218e7` |
| `handoff.md` | 4324 | `fca19d831d784445126b6eb6f139263e65bef70e9188a3303436f93c4f177669` |

另亲自读取 `research/curriculum-training-systems.md` 的 145–160、185–204、224–232 行，核对 1212 范围、章节依赖与实验边界。此前读过本仓库 AGENTS.md，本轮沿用其路径限制与研究诚信规则。读取 1211 候选 frontmatter 1–32 行、正式 1208 页 1–45 行核标题和衔接，没有因这次局部读取新增整章通读声明。

为核对正文直接采用的细节，亲自读取固定 Megatron Core 源码选段。固定提交为 `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`，版本标签 `core_v0.15.0`；本地只读目录为 `.references/training-systems-tensor-parallel/core-v0.15.0/megatron/core/`。

| 文件与实际行段 | 本轮教学观察 |
| --- | --- |
| `tensor_parallel/mappings.py` 197–233 | 完整读取两个 f/g 对应的 autograd 类；identity/SUM 的安排依赖逻辑复制边界，不能把其中一个 wrapper 的 backward 当成一般 all-reduce 的数学导数。 |
| `tensor_parallel/mappings.py` 296–378 | 完整读取采用的 sequence all-gather/reduce-scatter autograd 类；backward 是否归约与输入梯度的含义相关，不能只背 AG/RS 名字。 |
| `distributed/finalize_model_grads.py` 310–378 | 完整读取 `_allreduce_non_tensor_model_parallel_grads`；所选 `sequence_parallel` 复制参数梯度走 SUM，另一标志分支可用 AVG，不能把所有复制梯度合成一种规则。 |
| `tensor_parallel/layers.py` 1265–1303 | RowParallelLinear 的 forward 尾段、输出 reduce-scatter/归约与 bias 加法，以及随后 helper/repr 的边界；不是该类或整文件通读。 |
| `model_parallel_config.py` 17–95 | TP、SP、CP 与初始化等字段的采用范围；SP 使用已有 TP 轴，不能再额外乘一份设备轴。 |

网页工具另打开同一固定 `mappings.py` GitHub 页面用于核定位；返回主要是导航和行号，不登记为整文件阅读，源码内容阅读来自上述本地固定快照。

原始 Megatron-LM 论文采用 `1909.08053v4`，日期 2020-03-13。研究代理记录已全文读取 15 页（含附录 A–E）；PDF 3850425 B，SHA256 `fa89e54e23c0cea5cbd9d24720db7647c61af299afdb9a170c7119160e6d207a`。本作者继承该阅读与核查记录，没有在本轮重新打开并通读这 15 页。固定官方文章、其余源码采用段、CP 图和 Transformer Engine 包装边界亦以研究台账为准；外部 Transformer Engine 算法实现没有在本轮补读。

候选写完后，亲自按 1–245、246–460、461–650、651–841 行连续复读全文，并单独核对修订处。没有新读 Datawhale 教程，也不追加相应已读记录；课程主题、推导与输入由本项目任务独立组织。

## 内容核查

1. 同一 MLP 固定 `[4,2]→[4,4]→[4,2]`、右乘 `A[input,intermediate]` 与 `B[intermediate,output]`，先解释列拼接和行部分和。明确非线性不能移过求和；若第一层改切输入特征，需先合并乘法部分和，再加一次完整第一层 bias，之后才做 GELU。
2. 逐项给出输出 bias、第二层分片权重、非线性、第一层权重/bias 和输入梯度；dX 收集不同特征路径的贡献，使用 SUM。两份物理输出复制视图不自动增加第二份独立 loss；一个逻辑目标的归一化优先于进程数量。
3. 单独解释 `torch.nn.Linear.weight[out,in]` 的物理轴：逻辑 A 切列对应 axis 0，逻辑 B 切行对应 axis 1。深读框只解释原始 f/g 逻辑边界，不把前向 SUM/backward identity 写成任意集合通信的导数。
4. attention 分 head 与切 context 分开；原论文四次通信仅指其完整 Transformer 层与相应假设，未套到一个 MLP、任意 attention 或当前实现所有配置。
5. 初始化按完整坐标对应：复制参数一致、不同片对应不同坐标；同 seed 不保证正确切片，不同 seed 也不是一般解法。CPU 初始化临时完整 master、GPU RNG 路径和优化器 FP32 master 分开解释；没有执行随机初始化或宣称跨路径逐位一致。
6. 所选 SP 是沿现有 TP 组改变 token 激活归属：前向输入 AG、输出部分和 RS，反向输出梯度 AG、输入梯度 RS。逐 token LayerNorm 的条件与复制参数 token 贡献分开；按指定全局分母的 bias 梯度需要 SUM，不能误平均不同 token 的贡献。
7. CP 保留全局 query/key 位置与因果关系：本地 Q 需要合法远端 K/V。完整推导 `D=G V^T`、softmax 行导数、dQ、partial dK/dV；相同 key 坐标的贡献先 SUM 再归还 key owner，不能按 query 行拼接。
8. 官方 AG/RS 是依赖语义；逻辑拼完整 K/V 的候选不代表 ring 性能实现。源码证据仅到固定 TE 包装，保留外部实现、通信类型与依赖版本边界，没有编造精确消息数或重叠收益。
9. 组表限定 dense、EP=1、PP=1，采用 `r=t+2c+4d` 的 TP=2、CP=2、DP=2 映射，列 TP、CP、DP、不含 CP 与 DP+CP 的不同职责。SP 不再乘新轴，CP 复制相同 TP 参数片；参数梯度同步与 K/V 激活梯度归还不是同一件事。目标分母链接 1210，不重复大篇幅讲 DDP。
10. 状态资源分别列参数/优化器、激活、复制量和暂存；不把单卡总内存统一除 TP×CP。矩阵主 FLOPs 写明均匀 P 片、符号与排除项，不等同时间。历史强扩展固定 1.2B、batch 8 的 1/1.64/2.34/2.98 与改变模型规模的弱扩展分开；不用于当前设备预测。
11. SP 理想发送量比较明确等输入/输出宽、同精度与对应边界条件，只谈这一部分载荷。异步通信调用不是测得重叠，不给实际显存或时延结果。
12. 六道练习分别覆盖物理轴、bias/dX、SP 复制梯度、CP key owner、rank 5 各组、正确性与性能证据；全部逐项给答案。另有一个 f/g 深入框，不用统一套话替代推导。

## 两份设计核对与执行边界

- MLP：输入、A/a/B/c、上游分子六组常量与冻结 JSON 对应；22 个独立参数、因输出 bias 复制而存 24 个参数数值、加 8 个输入梯度形成 30 个梯度比较坐标，三者不混淆。
- MLP 使用精确 GELU，参照约定 `approximate='none'`，候选解析导数写出 `erf` 与指数项；本轮没有调用这些函数。
- CP：Q/K/V/上游分子四组常量与冻结 JSON 对应，序长 4、单头、宽 2、全局因果含自身、10 个合法位置。Q/K/V 是输入，没有可训练投影参数；24 个输入梯度不能升级成对模型全部权重梯度的验证。
- 两份目标均为 `sum(output * upstream_numerator) / 4`，上游实际梯度为分子除 4。MLP bias 的三个数值向量属于给定常量的纸面推导，明确不是运行输出。
- 未来预算为 2 次 dense 参照前后向（autograd）与 3 次标准库候选前后向（解析），总计 5 F + 5 B、0 optimizer step。只有两份 fixture；八 rank 表不计第三次实验。
- 保留独立参照：dense/autograd 参照不借用候选的矩阵、导数或 owner helper 自证。标准库候选之间可用所需公共基础算子，但相同代码错误不能被这种共享掩盖成独立证据。
- finite 检查先于 `atol=1e-12, rtol=1e-10`；shape、owner、坐标、mask 和复制参数关系精确核对。保存完整数组、partial 和目标，不只留一个最大误差。
- 原始有限分数与 mask 分开保存，避免严格 JSON 放负无穷。观察远端概率质量从已有 P 读取，不新增独立片 attention、有限差分、随机扫描、计时或错误模型对照。
- 未来实现需拒绝覆盖已有结果目录，保存输入原字节、源码/版本/dtype、调用计数和失败阶段。只读 verify 不导入 Torch、不重跑候选、参照或反向；只验证既有记录不替代算法参照。
- 本轮上述预算均未实施：0 次模型/张量前向、0 次 autograd、0 次解析反向、0 次 GELU/erf/exp/softmax 计算、0 次机制仿真、0 次 optimizer、0 次真实通信或 GPU 运行。正文没有 Lab 74 的运行误差、通过标记或性能成绩。

## 静态检查实际结果

2026-09-21 使用 PowerShell here-string 将 JavaScript/Python 送 stdin。只读文件与生成内存中的 Markdown HTML；未创建额外检查脚本、未构建网站。最终检查对象为首节候选 SHA。

- gray-matter 成功解析 frontmatter，ID/order 正确；3 个 prerequisite ID 与目标路径、4 个 related ID 全部找到。
- 正式课程与候选合并后共 192 个有 ID 的页面节点，候选 ID 无重复；先修 DAG 无缺失、无环。
- KaTeX `strict: 'error'`、`throwOnError: true`：180 个公式通过，其中 35 个显示公式、145 个行内公式。
- MarkdownIt + `@mdit/plugin-katex` + 项目 `checkMathOutput` 实际转换得到 180 个 `.katex`，与单独提取数一致。不是只用正则检查 `$`。
- 1 个 H1，7 对 details 开关，其中 6 个精确的 `展开详解` summary；5 条正文站内链接目标存在，无异常控制字符。
- 2 个 Python 输入字典代码块均 `ast.parse` 通过；用 `ast.literal_eval` 读取字面常量，10 组输入数组逐项与固定 design.json 相同。没有执行代码块、求导、矩阵计算或调用数学函数。
- 静态复核中补清第一层输入分片时 bias 只加一次、资源式 P 的含义，并将不准确的“上一编”链接文字改为“通信原语一章”。最终修改后重新完成上述全部检查。

开始本任务时 1211 仍是候选，因此其先修链接曾需按计划正式路径核对；最终检查时 root 已在工作区创建 `docs/zh-cn/course/12-training-systems/sharded-training-state.md`，于是所有先修路径均按实际本地文件核对。这个观察不等于本作者已验收 1211 或确认其公开上线；本章依赖的正式接入时机由 root 决定。

## 尚未验证

没有运行两份实验，没有新增 Lab 实现或结果；没有实际检查任意 shape/mask、dropout/RNG、LayerNorm 数值、混合精度、TP+CP 联合后端、DP+CP 参数归约、底层 TE ring、真实多卡、性能或容错。

没有全站构建、Vue 页面/浏览器、搜索/收藏/前后篇、移动端宽度、截图、网络外链批量遍历或部署验收。显示公式已按含义拆行，但是否手机溢出须由接入后实际页面确认。正文的固定版本出处不被称作发布时最新兼容组合。

需要 root 完整阅读、独立技术审查和正式接入。若之后改变候选，需更新其身份并针对改动重新检查；若以后执行实验，应另记录执行与独立参照结果，不能倒填成本次已经运行。
