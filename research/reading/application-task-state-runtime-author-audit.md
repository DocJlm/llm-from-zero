# Lab94实现作者审查：验证标签与实际行为分开

2026-10-06。当前逐项对照冻结CONTRACT审查六模块，作者检查不等于独立复核。

- 初始Inputs把16层原答限制误用于18层的冻结Schema，564132在正式worker前发现；b709c2改为只对已核SHA的Schema使用64层上限，原答仍16层，冻结输入未改。
- development-v1真实52场景0完整通过：Windowsvenv启动器PID与真正解释器PID不同。保留989产物/六模块初始字节。129e4c三探针支持直接base解释器+进程内venv环境；不用放宽PID校验。
- development-v2复测N01/C04/C05/E01通过，W01失败：25f1e0见读取read-A.json瞬时PermissionError，父未发许可，两worker后来被自己的超时收集器终止。保留216产物与六模块当时源。只对FileNotFoundError/PermissionError在原截止内重读同一屏障，不吞身份/内容错误、不延长预算；development-v3的W01及五组附加检查通过，139产物。
- 审查check_checkpoint发现其已验证旧快照对应前缀，随后只标记replay_tail，但实际使用的仍是load全日志重建状态。结果可能正确，标签却不足以证明合同所说“从旧快照重放尾部”。保留正在运行的reference-v1结果后，必须添加纯尾部reducer并以其状态继续，同时明确前置完整权威审计仍存在；不能声称有性能提升或跳过全日志校验。
- D01验证的是应用已接受请求重提时本地复用，不能单独证明Backend.save的同ID同参分支。新增独立工具合同检查：receipted两次同参只一张卡/回执且回执相同，第三次异参冲突不改变它；opaque两次调用两张卡但零持久回执、lookup明确无能力。它们不混入52场景计数，不作为模型调用。

本文件继续记录后续实际检查，不根据预期写通过。63个冻结输入保持原SHA。

## 后续实际结果与采用范围

8337f6的reference-v1完成52/52和10组附加检查，1249产物，182.524s；保存六模块当时源与原报告后才补尾部恢复。1941b0保存快照；runtime现从已核checkpoint.state开始用纯reducer处理尾部，把重建结果与完整权威审计相等后用于后续控制。trace明确列出真正reduce的seq，没有SQL写入/工具调用。checks补直接去重/异参拒绝、opaque两次效果及无查询能力，并断言C08/K04真实处理2/3/4三个事件。

c72cb8的reference-v2完整52/52及14组通过，1251产物，191.234s。486a0e逐文件核五次报告全部清单，无遗漏/新增漂移，当前六模块SHA与v2记录一致，63冻结输入原SHA不变。90独立session，实际退出码73共35、2共25（含并发过期写者）、0共30（含终态重开）。这里是作者本地程序实验，墙钟不是模型性能。

486a0e实际阅读v2的N01/N02/N03/S02/I03卡片；按四种唯一answer字节去重核其余已交付卡，逐例再核owner/task绑定。27条符合允许资料，S02一条结论不受计划文本支持，24条未交付当前任务终态（含V04历史终态因新版本被拒）。这些计数不是模型正确率。5f7dd6保存完整逐例semantic-review与lab-validation，原运行报告保留当时的pending_author标记，用后续单独记录表明复核完成，不追改历史报告。

采用记录为research/application-task-state-lab-validation.json，正式report为labs/94-task-state/results/reference-v2/report.json（201077B，SHA256 6b69059a0d0d49c953dd17729b7b854958654ad562db64ffc572e470f024032c）。尚未独立复核、未写1512正文、未做新网站构建/浏览器；默认模型请求0，CPU至多GPU18组仍为设计。
