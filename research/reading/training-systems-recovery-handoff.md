# 1215 恢复与资源综合：限定研究交接

2026-09-21，研究封版，尚未写教材候选、未实现 TS-H、未做新恢复实验。仅修改 `research/reading/training-systems-recovery-*` 与 `.references/training-systems-recovery/`；未改 Lab74/1214/其它已冻结包、docs、Lab、公共清单或 Git。

## 交付与身份

| 文件（research/reading/ 下） | 字节 | SHA256 |
| --- | --- | --- |
| `training-systems-recovery-reading.md` | 7821 | `57adda162526023ae673f754bd291742e1c178d58a24e62f91792c20d89c3713` |
| `training-systems-recovery-notes.md` | 13174 | `3c4f733881efd0557fd5ca2537db6964bff0416bb061209ea8ee06dec8377446` |
| `training-systems-recovery-design.md` | 10390 | `398626ad98c92670dff61ca07aeb7404ccb8024625f59b6434640c68f450d272` |
| `training-systems-recovery-design.json` | 4796 | `3a92ca31a1bc0a2b0521b761e5d1426003fdba860840b25bf08f7f113b8e8f80` |
| `training-systems-recovery-sources.json` | 12669 | `ed4d7a52f005c026b3e1b3b6426173e5a10a09ed8a3ad17329ab3856aeb7105f` |

acquisition 保留最初获取状态及最终补充，不把“当时未读”改成“当时已读”。freeze 列全部七份研究产物、缓存与十二项继承依赖；freeze 不自包含自己的 SHA，最终身份另在交接消息给出。上游缓存不提交。

## 真实完成范围

固定 PyTorch 2.8 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`。官方教程采用既有 1211 选定的 tutorials commit `b5637fab3b5a7a0d5687ca8c865b9045428e03f0`，同步 DCP 367 行和 async DCP 289 行全文（含代码）已读，一幅截图已实际查看。十个源文件只读 reading 明列范围；2.8 API 只完整读实际采用条目及一个后续部分条目，未通读整页/整个库。

继承源包括 1211 offload/checkpoint 笔记与 Labs66–74 九份维护结果记录；本轮全文回读这些记录，但没有重新读取其全部原论文/实现，未反序列化 `.pt`、复跑模型、verifier 或数值报告。课程 1215/TS-H 范围已读。Lab75/76 仍列待接收依赖，不预填结果；父任务随后提供新的研究/实现不自动改变这份封版范围。

## 供正文采用的关键边界

1. 全参与 process_group 保存计划与分片写入，coordinator 最后 finish 元数据；不能仅 rank0 调 DCP，也不能凭目录/数据文件出现就宣布成功。
2. 2.8 async_save 只有一个最终 Future。staging 与最终写入是两层完成边界，默认 BlockingAsyncStager 同步复制；自定义 stager 的同步责任按具体合同。缓存复用/销毁组前等最后 Future.result，不把 done 当成功。
3. 两份历史教程示例漏循环后最后等待；pinned 示例还漏接新 Future。同步教程的 app.model/后段 model 层级需要对齐。只是源码衔接观察，没有声称运行失败。
4. default overwrite 实际 True；完整目录身份/拒覆盖是应用应定义的策略。局部元数据完成协议不是本轮验证的任意后端原子事务。
5. model/optimizer 与 scheduler/scaler/RNG/数据游标/累积状态分别由应用覆盖。默认 load 严格性只检查请求的 key，不会发现根本没请求的必要状态。
6. world size 改变可按新布局读取同一逻辑形状，不等于网络结构任意改变、数据/RNG 自动映射、跨版本保证或 bitwise 轨迹保证。特殊 mutable 状态的 staging 别名边界也不能扩成“所有对象自动冻结”。

TS-H 只给同一目标/工作量下三份假设配置和公式，没有求值结果。父任务指出 C 反向完整参数梯度暂存后，最终设计明确 `W_C=2bG` 覆盖完整组梯度与独立 RS 输入副本，RS 输出写已计入的梯度分片；额外 gathered 参数 `bG` 单列，不漏算或重用同一额度。没有增加配置、求值或实验。两个约束允许出现无可行方案，不为凑答案改输入。

## 实际检查与停止点

已用标准库对 14 条原始来源记录逐一核字节/SHA；十个缓存 Python 文件 AST 解析通过，没有 import/exec 其实现。新 design/sources JSON 可解析，配置数为三，结果栏保持 null。freeze 在落盘后逐项重核身份；仅做文件/JSON/AST检查，不求资源公式值。

新增模型/训练/模拟/通信/FD/故障/多进程/Torch import/资源数值汇总执行/恢复调用均为 **0**。未读 PROCESS executor、全 planner/Reader/存储后端、任意布局与跨版本迁移，没有性能或灾难恢复保证。下一步由 root 接收后决定教材写作及是否另行分配具体实现；本研究到此停写。
