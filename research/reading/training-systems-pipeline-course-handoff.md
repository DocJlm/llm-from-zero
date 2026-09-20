# 1213 原创课程候选交接

日期：2026-09-21。作者 `/root/sharding_chapter` → root。当前只完成候选与作者静态检查，等待 root 接收/独立审查；没有正式接入或验收声明。

## 文件身份

仅写三份获准文件；没有修改 docs、labs、冻结研究、上游缓存或 Git。

| 文件 | 字节 | SHA256 |
| --- | ---: | --- |
| `research/reading/training-systems-pipeline-course-candidate.md` | 45808 | `e8f381e4273a0c5687b03e4d0d7673b08b29c766677d5df01ad7b9cca1d6ece6` |
| `research/reading/training-systems-pipeline-course-author-check.md` | 12358 | `b6f825593a21f7d56db0cc92c946a823c23d1b63d3de147301f7ba188d1dc650` |
| 本 `course-handoff.md` | 不自嵌 | 最终字节/SHA 由交接消息提供 |

候选 709 行，标题《把不同层放到不同设备，为什么仍有空等》，ID `course-pipeline-parallel-training`，order 1213；拟正式路径 `docs/zh-cn/course/12-training-systems/pipeline-parallel-training.md`。

## 完成的正文

13 节完整正文，含 6 道逐项详解练习、1 个异步版本深读和 9 类排错。沿一批数据经过四段模型解释切层/切 microbatch、边界激活/梯度、链式法则、fill-drain/同步1F1B本地顺序和全窗口更新。

均衡例明确抽象 F=1、B=2、4 stage/8 microbatch、零通信的条件，推导 33/24/9 与两个比例分母；状态寿命采用 [Fstart,Bend)，队列推在途峰值，实际 cache/ref/pop、末段输出及 checkpoint 代价另外解释。非均衡只给逐段忙时/下界/统计式，不填最终时长。

有效 token 全局分母与 PyTorch scale_grads 对照，解释 schedule.step 不做 optimizer.step，各 stage 本地 step 共同组成一次模型更新；BN、dropout、浮点次序、共享 embedding/额外依赖保留等价边界。结构 Python 片段有明确前置与限制，不是实际多进程程序运行报告。

PipeDream 2018 v1 默认 stashing、非默认 vertical sync、跨段旧版本与延迟梯度分开；不混 SOSP 2019 或同步 flush。interleaving 的分块/通信取舍与原文实现条件、TP/PP 边界与重复载荷也已讲解，未扩大实验。

## 研究采用与真实检查

GPipe/Megatron 全文范围继承 root 台账；PipeDream v1 是本人此前已完成的 14 页全文阅读。本轮读取固定 PyTorch 2.8 源码采用段；author-check 列准确行段、文件身份、完整方法与边界尾段的区别，未声称整个源码库或现代通信实现全文已读。

最终候选静态检查全部通过：117 个公式（22 display、95 inline）严格 KaTeX 与项目 Markdown 插件实际渲染；3 先修/4 related、5 正文站内路径；193 节点先修 DAG 无缺失/环/重复候选 ID；1 H1、7 details、6 答案 summary；2 Python 块 AST；6 个固定输入字段及 5 条字面队列与冻结 JSON 相同。

任务初期正式 1212 不存在，期间 root 完成接入；最终已按实际正式路径核先修。没有据此声称本人全文审阅了 root 新增的 Lab74 结果。1206 的实际 slug 是 `activation-recompute`，已使用正确路径。

## 明确保留的执行边界

root 指定实验路径 `labs/75-pipeline-schedules/`，候选称其为实验 75，但本代理没有读写或执行该 Lab。正文仍是两调度×两耗时的固定设计，总预算 4 图/256 标签事件，实际本轮 0 图/0 事件执行、0 模型 F/B、0 优化器、0 通信/GPU/计时/随机数/故障注入。

事件队列只取队头、同时结束先释放、64 项 completed 才退出、独立字面 oracle 重建前驱、earliest-start、全坐标/区间检查、只读 verify 不调度、拒覆盖与失败留痕均在正文。均衡解析预期和纸面状态账不是运行成绩；没有给非均衡时间、真实显存或通信性能。

没有构建全站、浏览器/移动端/搜索/书签/导航/HTML 验收、外链批量在线核验、正式发布。没有运行接口示例或检验真实 loss/梯度等价、PP 通信、共享参数、AMP/DP/TP、RNG、异步或 interleaving 实现。

请独立审查优先核固定 1F1B 的阶段边界与 33 推导、loss/scale_grads 组合、同步与旧版本语义、状态释放及资源排除项。接入或实验结果更新由 root 后续处理，若修改正文须重新核身份与受影响检查，不能将后来的执行倒填进本作者记录。
