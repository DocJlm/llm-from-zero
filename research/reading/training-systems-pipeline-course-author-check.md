# 1213 原创课程候选：作者自查

日期：2026-09-21。作者代理 `/root/sharding_chapter`。本轮仅写 pipeline 的 `course-candidate.md`、本自查、`course-handoff.md` 三个文件，没有修改正式 docs、labs、已冻结设计/阅读记录、上游快照或 Git。

## 1. 候选身份与状态

- 路径：`research/reading/training-systems-pipeline-course-candidate.md`。
- 标题：《把不同层放到不同设备，为什么仍有空等》。ID `course-pipeline-parallel-training`，order 1213。
- 拟正式路径：`docs/zh-cn/course/12-training-systems/pipeline-parallel-training.md`。
- 最终正文 45808 B，709 行（按 LF 分割计），SHA256 `e8f381e4273a0c5687b03e4d0d7673b08b29c766677d5df01ad7b9cca1d6ece6`。
- 状态：完整正文候选与作者静态检查完成，等待 root 全文接收和独立技术审查，不等于正式接入、网站验收或公开发布。

## 2. 本人实际读取和继承的区别

沿用本代理紧接上一阶段完成的设计独立审查。该阶段已经完整读取 root 阅读台账、本人 PipeDream 笔记、两份设计，另补齐 curriculum 的 1213/TS-G 范围；没有把这次写章登记成第二遍新的原论文通读。五份本章依赖的研究文件在最终检查时身份未变：

| 文件（均在 research/reading） | 字节 | SHA256 |
| --- | ---: | --- |
| `training-systems-pipeline-reading.md` | 13496 | `60afb59f3800c0057e206dde3f2901ddc2efc276f16602f8da79f4b99cd98a99` |
| `training-systems-pipeline-pipedream-reading.md` | 20905 | `75c0ac387964c063638a9c97f79f1deb17f5a4f6dab672888c1a394dbf254441` |
| `training-systems-pipeline-design.md` | 8076 | `596abfa1b4fb0ce31be2392ebb2a671975f54b9a06ba986bb57794be638be187` |
| `training-systems-pipeline-design.json` | 2408 | `e5327cad6f86782bdcc1b2907344a21cc1f73cfd9b8f9234214979de88a10620` |
| `training-systems-pipeline-design-independent-review.md` | 14755 | `f63dc7df8d8f5818ba7c900b848d97c0aa9c3db3b0edeca1abd2ea76e07b3be0` |

原文阅读责任保持如下：

- GPipe arXiv `1811.06965v5`，2019-07-25，11 页和图表/参考文献：继承 root 全文图文阅读。PDF 539195 B，SHA256 `697f257e85667829053707594800447f3a75482226ddb6eb24374905c5af6d44`。网页题名与所用 v5 页内题名有差别，frontmatter 保留页内题名及版本说明。
- GPipe NeurIPS 2019 补充 6 页：继承 root 实际阅读，不称本作者新读，也没有将其代码或梯度范数观察当成本章实验验证。另一个 10 页会议主论文未被追加为全文已读。
- Megatron `2104.04473v5`，2021-08-23，13 页全文/附录/图表：继承 root 实际阅读。PDF 1035739 B，SHA256 `7d78344f7fd322c901ad14046eeeaa9fd798416ad35190ffc6a6ecca0f7f79b0`。采用同步 flush、比例分母、interleaving 条件和 TP/PP 边界；没有搬入所有规模/吞吐成绩。
- PipeDream `1806.03377v1`，2018-06-08，14 页：本代理此前确已逐页 TXT/PNG 全文读取，含全部图表、脚注和参考文献。PDF 629717 B，SHA256 `8705b51efbb8b8a54162a9859cf78f56edb70fae3a51927dc534e48b61bcaf26`。本轮复用已冻结笔记，不声称重新打开 PDF 或读完后续 SOSP 2019 版本/源码。

`research/curriculum-training-systems.md` 上一阶段实际补读 161–168、189–205、229–236 行，包含 1213 前置、TS-G 两种同步调度×两种耗时布局、无额外异步训练、成稿要求。首轮宽检索输出截断后已补齐，未把截断当完整阅读。

## 3. 固定源码的本人阅读范围

只读本地 `.references/training-systems-pipeline/pytorch-2.8/` 的固定 PyTorch 2.8 提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7`，没有导入或运行这些文件。

| 原件 | 原字节身份 | 本人采用范围 |
| --- | --- | --- |
| `schedules.py` | 113840 B；`f20a2df5bcb9577d1598509cbcda8d49f7798837e612d33fb70284a6a0c64061` | 本轮读取 190–365、445–601；上一独立审已读 601–871，合并覆盖本章使用的初始化、loss/检查、单 stage step、GPipe 完整类和 1F1B `_step_microbatches`。 |
| `stage.py` | 61677 B；`c1779619cae8fba25e2a1d77b99346025fb1cee96a67879525b3425f8a1eb490` | 本轮读取 503–587、663–850。覆盖 clear_runtime_states、接收映射、forward no_sync、scale_grads、forward_one_chunk、backward_one_chunk；663 起是前方法尾段，不称完整读 backward_maybe_with_nosync。 |

190 起的格式化尾部、365 附近 `_split_inputs` 方法开头、forward-only 类及 1F1B IR 开头虽然进入读取窗口，但正文没有扩成这些功能的完整讲解。没有完整读整个 schedules.py、整个 stage.py、1F1B 的后续 IR、交错/零气泡实现、底层 P2P 或 DDP/FSDP 组合全部回调。

具体观察：

1. `ScheduleGPipe` 前向/后向均编号升序；本书固定 FIFO 后向，不和论文另一种合法顺序混合。
2. `Schedule1F1B` 实际 warmup 是 `min(M,P-stage)`，之后先 B 再 F；单 stage 构造又明确要求 M≥P，所以不能从 min 推断该版本已支持 M<P。
3. `PipelineScheduleSingle.step` 拆输入、清运行缓存和调度，未做 optimizer step。模型参数清梯度由训练者处理，接收 buffer 的 `.grad=None` 不替代它。
4. 默认 scale_grads 最后除 microbatch 数；正确性取决于用户 loss 的归一化。结构示例的 token loss 已除窗口总 token 数，因此关闭该重复缩放。
5. `fwd_cache.pop` 后输出、输入及 autograd 仍有引用；末段 output_chunks 及 detach 分支说明简单在途槽不是全部真实存储。
6. `last_backward` 涉及 DP 同步边界，不当成隐式优化器更新。本章未验证其组合后端。

最初尝试查正式 1212 页时该路径尚不存在；同一批也猜错了 1206 slug，并在 PowerShell 使用了不适用的路径 glob。随后用目录级 `rg -g '*.md'` 定位，采用真实 `activation-recompute`。root 在本轮期间接入正式 1212，最终先修检查按实际正式文件完成，不保留虚构目标，也不把目录/自动解析称为亲自重读整个正式章。

本轮没有新读 Datawhale 内容或增加该类已读标记。写法参考项目自然讲解约定，主题、结构、推导与案例均围绕独立批准的流水线范围组织。

## 4. 逐项内容自查

1. 从单批穿过四段时的等待开始，先分“切模型”与“切 batch”。microbatch 沿样本批切，明确不等同 CP，也不等同单独 optimizer step；没有把 PP 写成只分状态或 DDP 复制模型。
2. 边界激活与返回的激活梯度分开，推导 VJP 链式法则与本地参数梯度。H 的编号、首输入 H_-1=X、形状身份和 microbatch/version 绑定均解释；没有把真实 Jacobian 构造当所需实现。
3. 边界 b×S×h×q 字节公式说明样本数、序长、隐藏宽、精度，梯度同量需同布局/精度，且不直接换秒。
4. 完整列出 fill-drain 队列、四条同步 1F1B 队列、warmup/交替/cooldown。前向依赖上游、反向依赖本地 F 与下游 B、设备串行均给出；B0 完成不立即更新，flush 与工作顺序分开。
5. 指定 F=1/B=2、4 stage/8 microbatch、零通信、无重放等假设后推导 33、24、9。补 1F1B 首末段与返回路径的纸面解释和 E_B=12−2s+3m；不是运行日志，也不推广非均衡。
6. 两种 bubble 分母分别用理想忙时与实际窗口；3/8 不错写成实际窗口的空闲占比。设备总忙/闲与墙钟单位区分，增加 M 的固定总 batch/固定 microbatch 两种代价明确。
7. 状态寿命统一为 [F_start,B_end)，先释放后申请。队列推 8/8/8/8 与 4/3/2/1，载荷表均为人为字节预算；没有冒称模型峰值。真实引用、末端输出、allocator/通信排除项与重计算新增工作分别说明。
8. 全窗口有效 token 分母推导、microbatch mean 的限制、零有效批与全局目标链接 1210。各 stage 本地一步合成一次逻辑更新；完整窗口不在每个 microbatch 后更新。结构代码不是完整真实 PP 启动器，运行边界写在附近。
9. BN 跨样本统计、dropout/RNG、归约次序、共享 embedding 和非相邻连接都限制等价；没有说同步更新自动保证 bitwise 相同。
10. PipeDream 2018 v1 的 minibatch 单位、默认仅 stashing、不默认 vertical sync、跨段混合旧版本、延迟梯度施加当前参数均保留。深读统一用明确版本差 d，不照搬原纸相差一的 stage 计数，也不继承其较强 BSP 等价措辞作证明。
11. 非均衡只给各 stage 忙时、关键下界和利用率/总空闲式，没有填完成时长。interleaving 解释逻辑/物理 stage、均衡 v 分块下约 1/v 空泡与更多边界通信；所选论文 m 整除 p 的实现条件不推广。
12. TP 层内通信与 PP 边界通信分开。重复边界表示的 scatter/gather 优化保留接收侧本地通信，不把单链路量写成整对 stage 全部免传；集群拓扑经验不当通用硬件建议。
13. 实验 75 只登记已固定两调度×两时长设计。候选逐队头推进，64 项全部 completed 才退出；独立 checker 字面重建前驱、核 earliest-start 与坐标全覆盖、区间载荷、32 B 完成后的版本标记。
14. 输出拒覆盖、attempted/已开始/已完成、失败留痕、不重跑、HTML 只读已有数组、verify 不调度都保留。哈希身份与算法正确性证据分开。
15. 六练习逐项详解：边界链式法则、warmup/半开寿命、两个气泡比例、2/6 token 的纯纸面分母、异步版本、事件报告证据。另有一个版本更新深读，总 7 个 details，没有额外机制运行。

## 5. 实际静态检查

正文复读按初稿 1–220、修订后 221–470、471–末行分段完成，新增首输入、M≥P、本地 step、均衡 1F1B 推导与深读措辞另核。最终检查在首节 SHA 上执行；PowerShell here-string 将 JS/Python 送 stdin，不写额外检查脚本或输出文件，不构建网站。

- gray-matter：ID/order 正确，3 个先修 ID/路径、4 个 related ID 找到。
- 正式内容加本候选共 193 个有 ID 节点，候选不重复；先修 DAG 无缺失/无环。正式 1212 文件此时已存在，按真实路径核，未声称本代理又审查了其 Lab74 结果。
- 117 个数学表达严格 KaTeX 通过，22 display、95 inline；MarkdownIt + `@mdit/plugin-katex` + 项目 `checkMathOutput` 实际转换同为 117 个 `.katex`。
- 1 H1、7 对 details、6 个精确的 `展开详解` summary；5 条正文站内链接均有实际目标，无异常控制字符。
- 2 个 Python 块全部 `ast.parse` 通过。仅编译语法树，没有导入 Torch、构造 schedule 或调用示例函数。
- 对 `pipeline_input` 使用 `ast.literal_eval`，6 个顶层输入字段逐一与固定 design.json 相同，含嵌套两 case/耗时/载荷。5 条纯文字本地队列与冻结 independent_queue_oracle 字面相同。这是字符串/字面值比较，没有推进任何时钟或形成事件时刻。
- 五份研究文件与两份原件最终 SHA 如上。采用的公式显示已按含义分行；没有执行数值公式或通过模拟预填输出。

## 6. 实验与验证尚未完成

本文写作阶段实际 **0 条时间线生成、0 次调度模拟、0 个计算事件执行、0 次模型 F/B、0 次 autograd、0 次优化器、0 次通信/GPU/计时、0 次随机数/有限差分/故障注入**。33、24、9、在途峰值与指定载荷属于已审纸面关系；非均衡总时长没有预填。

root 已将实现路径指定为 `labs/75-pipeline-schedules/`，本轮按此称实验 75，但没有查看或编写任何该 Lab 的实现/结果。后续若执行，由 root 独立记录真实范围；不能将其倒填成本候选作者已运行。

没有验证源码接口实际运行、点对点协议、梯度等价、AMP/DP/TP 组合、共享参数、BN/dropout/RNG、checkpoint、异步版本轨迹、interleaving、任意 stage/microbatch 数或真实性能。paper/framework 对应范围有限，不把所有并行系统行为登记为已核。

没有构建、浏览器、移动端宽度/截图、搜索、书签、前后篇或 HTML 交互验收；数学实际 Markdown 转换不是整站 UI 验收。没有全站外链在线遍历、正式接入或发布。候选还需 root 阅读与独立技术审查，后续修订应更新身份与受影响检查。
