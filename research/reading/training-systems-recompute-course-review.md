# 1206 候选独立正文审校

2026-09-20。结论：**本次完整章审没有发现阻塞接入的技术或教学问题。** 可继续正式接入；本记录不是网站、GPU 或新一轮模型验收。

## 被审身份与实际范围

| 文件 | 本轮范围 | SHA256 |
| --- | --- | --- |
| `research/reading/training-systems-recompute-course-candidate.md` | 全文 1–541 行，含前置、来源、9 节、六份练习详解；39,787 字节 | `56e8408be79e3094b473dc7ca5a6c2e06cf92c983848ecc63f7873039ae26a73` |
| `research/reading/training-systems-recompute-course-check.md` | 全文 1–72 行；7,415 字节 | `4acbcb1f41282bd1219fc2be5a435e2bb34f1e6570e7a93d606b27fdbedc3e2f` |
| `research/reading/training-systems-recompute-course-handoff.md` | 全文 1–20 行；2,621 字节 | `99685274de8af68a461763aa81660842453822fd4a05c120b420a0ac96a11149` |
| `labs/68-activation-recompute/results/reference-v1/report.json` | 标准库只读下述保存字段；196,263 字节 | `699d1f7aa538d2f2b2b89a9fedf85614913110af24638f85f96abf22912c4418` |

必要背景只读：设计及既有独立设计审查的合同相关关键词命中行；`training-systems-precision-recompute-notes.md` 69–119 行连续范围，另核固定论文身份行与少量关键词命中。继承已有研究，不将本轮读协作笔记计为重新通读 1604.06174v2 或 1710.03740v3 原论文。

本轮定点直接读既有缓存 `.references/training-systems-amp-checkpoint/torch/utils/checkpoint.py`：738–766、840–908、1042–1053、1060–1109、1481–1573 行，分别核 early_stop 上下文、保存结构检查、默认元数据、提前结束及 RNG/autocast/context；固定 PyTorch 2.8 commit 继承候选所列 `ba56102387ef21a3b04b357e5b183d48f0afefc7`。没有扩为整库或全部 checkpoint 源码复审。

## 主要核查结论与位置

1. **从导数到分段的教学链成立（57–193 行）。** `u=wx,h=u²` 的前向与 `dw=36` 正确。段入口和当前段局部数据分列，`s(k+n/k)` 明确是等层近似账；16 层表为 17/10/8/10/17。连续极小点、整数约束及 `sqrt(bn/a)` 均正确。`O(sqrt(n))` 只用于中间项，没有被写成总训练内存结论。递归对数保存与 `O(n log n)` 前向工作分开，没有与“仅多一遍前向”拼接。
2. **4/3 的分子分母条件清楚（195–214 行）。** F、B 是同口径工作量，需额外重建约 F 且 B 约为 2F，才得到 4/3；不包含优化器等阶段，不代替墙钟时间。现代 early_stop、搬运、启动和并行条件均已限定。
3. **固定现代接口与正确性条件一致（222–320 行）。** `use_reentrant=False` 与独立 `set_checkpoint_early_stop` 上下文符合 2.8。区域输入保持图联系，形状 `[2,4,8]→[2,4,7]` 与模型边界一致。原前向记录 AD 关系、内部保存占位、函数尾部未必再次执行均解释准确。RNG 仅 CPU 与一种推断设备类型相关状态；kwargs、外部随机源、显式 Generator、buffer、副作用与闭包没有被误纳入保证。默认检查不逐值比较；源码还有结构/数量检查，稿件也写出这层区别。
4. **F 集合没有冒充实际释放或峰值（341–361、404–424 行）。** 原前向/loss 后、证据 clone 与 backward 前的观察时点清楚；packed 弱引用、最内层 hooks 遮盖、历史与当前可达、逻辑载荷与 storage 去重、空管理槽及参数别名均有独立解释。读者可以看出为什么外层集合变小不等于权重消失，也不等于进程或设备峰值下降相同字节数。
5. **真实结果与失败解释匹配（365–424 行）。** report 为 complete/true；8 类检查通过；两路各一次原前向/loss/backward/step，总计 2 次更新、16 目标，未有更新后验证 forward。输出/loss 的 2 个 Tensor、29 参数梯度、118 个一步后状态 Tensor 的 exact count 与总数相同，最大绝对差 0。两路实际改过参数、Adam step 为 1；无随机模块模型的 RNG 对照未推广为随机重放验证。`optimizer.step` 中断可能部分修改的提醒准确，不把 completed=0 写成对象未变。

保存报告的 F 摘要独立读取结果：普通历史/可达均 63，逻辑字节 34,568，storage 33,096；checkpoint 均 15，逻辑字节 3,304，storage 2,856；两个 dead 列表为空，checkpoint `empty_storage_slots=[2]` 是唯一零基槽号 2。按保存的 storage groups 相加分别得到 33,096 与 2,856；差 30,240 与正文一致。另读有名别名列表，普通有 Block 权重，checkpoint 仍有边界输入、final norm、head 与目标，对应 413 行解释。未跨路线用地址判断对象身份。

region 日志也独立读到：两路原前向均完整进入/返回两个 Block；checkpoint backward 为 region 进入、Block 0 进入/返回、Block 1 进入，缺 Block 1 与 region 的正常返回。正文将其限于入口计数 3/6，没有自行补全 FLOPs 或耗时。

## 六题手核

| 候选位置 | 核查结果 |
| --- | --- |
| 451–464 | u=2、h=4、L=4.5；dw=24、dx=12；重建和 detach 断图区别正确。 |
| 466–479 | n=64、s=2MiB：k=4/8/16 为 40/32/40MiB；128→32 是中间项 4 倍，384→288 总账降 25%。当前稳定稿没有 n=48/k=8 题，本轮按真实题面核算。 |
| 481–494 | n=36、a=4、b=1：连续极小 k=3，费用 24；k=6 为 30；合法区间/取整条件明确。 |
| 496–509 | 工作比 400/300=4/3、360/300=1.2；额外工作 60 为题设，不从缺少 return 推算。 |
| 511–524 | 可达三槽、96 逻辑字节、64 storage 字节；死包装/零地址/模型仍持有的边界解释正确。 |
| 526–541 | 默认检查不足、起点不同、early_stop、RNG 范围、step 部分更新五类错误均被具体纠正。 |

算术为纸面核对；程序只做文件读取、SHA 与报告中已有 storage 容量的求和，没有算任何模型张量。一次较宽报告输出带出不需要的 named_objects 并截断，随后只读明确标量、事件及 also_named_by 列表补齐所需内容；不将被截断数组登记为全文审读。

## 边界与交接

此次 0 Torch/Triton 导入，0 forward/backward/step，0 模型/差分/Timer/Profiler/故障实验；不解码 `.pt`，不重跑保存检查，不运行候选代码块。未重新独立证明保存张量每个元素，只核已保存对照范围与叙述是否一致。前五章衔接沿用已完成审校，未重读全部原文；没有浏览器、桌面/手机或正式接入差异验收声明。

无需因本次审校新增实验或扩张章节。后续正式页的排版与网站验收由根代理处理。本记录封版后继续原 1207 Triton 研究。
