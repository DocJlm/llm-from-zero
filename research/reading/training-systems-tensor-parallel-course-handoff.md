# 1212 原创课程候选交接

日期：2026-09-21。作者代理 `/root/sharding_chapter` → root。

## 可接收文件

本轮仅修改下列三份获准文件，未修改正式 docs、labs、已冻结研究、上游缓存或 Git 状态。没有网站构建或发布操作。

| 文件 | 字节 | SHA256 |
| --- | ---: | --- |
| `research/reading/training-systems-tensor-parallel-course-candidate.md` | 46942 | `2efb5120bc10a16b01b48891277b28d510f47e9ab94b648943807c8ec74492ba` |
| `research/reading/training-systems-tensor-parallel-course-author-check.md` | 12474 | `a6d2725f2e95c17c2e9782cb5f583fb82bedbfcf55ce44fb28e41ef1621dcba8` |
| 本 handoff | 不自嵌身份 | 最终字节与 SHA 由交接消息提供，避免自引用 |

候选标题《一层太宽，怎样拆开算同一个结果》，ID `course-tensor-sequence-context-parallel`，order 1212；拟正式目标 `docs/zh-cn/course/12-training-systems/tensor-sequence-context-parallel.md`。完整候选 841 行，不是章节提纲。状态为等待 root/独立审查，不能把本次交接登记成正式验收通过。

## 正文完成范围

从同一个两层 MLP 的 A 列切片/B 行切片讲起，解释部分和、非线性、bias 和完整反向；用单一逻辑 loss 区分复制视图与重复目标。补 PyTorch `weight[out,in]` 物理轴、f/g 深入、初值与全局坐标，以及原论文通信说法的采用范围。

SP 沿同一 TP 轴改变 token 激活归属，逐步写出 AG/RS 前后向与复制 bias 梯度 SUM。CP 从全局因果位置讲本地 Q、远端 K/V，推到 softmax、dQ 和相同 key 坐标的 partial dK/dV 合并；保持 AG/RS 依赖语义与底层 ring 实现边界。

给出 EP=PP=1、TP=CP=DP=2 的完整八 rank 坐标/组表，说明 DP、CP、TP、DP+CP 组目的与 SP 不新增设备轴。资源部分区分状态、主 FLOPs、理想载荷、实测时间和历史强/弱扩展，不作新硬件性能保证。

两份固定输入、目标、解析式、参照/候选分工、保存与失败约定全部进入正文；另有 9 项排错、6 道逐项详解练习与 1 个深入框。不是把所有已读材料逐项搬入课程。

## 静态检查

最终候选身份上实际检查：

- frontmatter、3 个先修/路径、4 个相关 ID、5 条正文站内链接均有效；加入候选后的 192 节点先修 DAG 无环/无缺失，候选 ID 不重复。
- 180 个公式（35 display、145 inline）严格 KaTeX 通过；MarkdownIt + 实际项目数学插件转换同为 180 个公式。
- 1 H1、7 对 details、6 个练习答案 summary，无异常控制字符。
- 2 个 Python 块 AST 通过；10 组字面输入数组与冻结 design.json 相同，只有字面数据对照，没有执行公式、片段或模型。
- notes/design.md/design.json/reading/handoff 五份冻结研究 SHA 未变；准确值和个人原件选读范围写入 author-check。

1211 先修在任务开始时尚为候选；最终静态检查时其正式路径已由 root 创建，当前按实际文件核对。不能据此说 1211 已公开发布，本代理没有验收该页。

## 严格保留的未完成边界

两份实验仍只有设计：计划 5 F + 5 B（2 次参照 autograd、3 次候选解析），本轮实际全部为 0；0 次优化器更新、随机数、有限差分、真实通信、GPU 或性能运行。正文无 Lab 74 通过结果、误差数字或训练日志。小量 bias 向量是冻结设计已有的纸面预期，不是 fixture 输出。

没有验证 LayerNorm/dropout/RNG、任意 shape/mask、混合精度、真实 TP/SP/CP、TP+CP 联合、DP+CP 权重梯度后端、TE ring、多卡或分布式容错。对固定 `core_v0.15.0` 的采用不代表当前最新依赖兼容性。

没有构建网站或浏览器/移动端验收，没有点击搜索、书签、前后篇或公开链接；公式拆行完成不等于手机测试完成。没有批量在线核验所有外链。

## 建议接续

请 root 与独立审查重点核对逻辑复制目标的 f/g 解释、SP 复制参数梯度、CP partial dK/dV 的坐标、DP+CP 参数组与实验能力边界。审阅无误后再接入正式目录、重建导航并完成页面验收。若改候选，更新正文身份和相关静态检查；实验实现/执行另立真实结果记录，不修改冻结研究去倒填历史状态。

本轮读原论文研究台账和本人选读原件的范围分别记录，没有将本次写作冒称重新亲自通读原论文 15 页。作者已逐段复读完整候选，可按上述 SHA 接收当前三文件快照并进行私有进度备份。
