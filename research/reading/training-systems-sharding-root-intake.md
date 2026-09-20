# 1211研究root接收与固定设计复核

2026-09-21。root完整读取notes.md、design.md、design.json、handoff、reading、offload-checkpoint-notes及acquisition；没有把接收代理笔记称作自己再次全文读ZeRO24页/FSDP2全部原源码。原始实际阅读归属、逐页/行范围和未读边界继承已freeze台账。

标准库只读核freeze的8产物、69缓存、6继承依赖，83项字节/SHA全部一致。freeze自身SHA cf323ce440c4aa4c7eae2fcf4ffcb36f448a83760086df2496d88266f9fec061。缓存仍不提交；9个研究产物按真实“研究完成、实验未实施”备份。

root纸面检查固定设计：E6+W4+b3=13唯一值；每rank两条E路径6+6加W4/b3为19条贡献，总38。dim0布局rank0有效4+2+2=8，rank1为2+2+1=5；各8个通信槽，总3个padding。root E/b共12全量槽、child W4槽，三个AG为root前向、child前向与反向；两个RS分别child/root。E两个名称同一对象、同组管理，禁止以数值相同代替身份。

三次AG/两次平均RS只是同进程列表语义；没有神经网络CE或新的token分母主张。候选13坐标+独立参照13坐标更新，共26sqrt；13梯度+39个p/m/v为52对。step2与给定moment是手定起点，不表示已训练两步；一次同布局保存/读取后没有下一更新，不等于轨迹恢复实验。

逻辑载荷纸面复核：基线rank0为8参数槽+16统计槽=24槽，rank1为8+10=18槽；root/child全量同时在时另16槽。child RS时root12槽仍在，另输入4/输出2槽；root RS时保留child梯度2槽、root输入12/输出6槽，共额外20槽，所以最大44/38槽即352/304B，与设计一致。所有数字限定该理想buffer事件模型，真实FSDP copy-in/out、stream持有期、激活、对象头等均排除；没有将其称真实显存峰值或设备上界。

设计没有发现需要扩运行范围的阻塞。实现需保持独立canonical全量梯度/Adam路径，不共享候选owner寻址、打包或更新helper；AG/RS逐槽核来源/目标，padding不更新，moment仅有效坐标。进度在操作前共享持有attempt与正在做的组，失败留下已完成数组而非仅空摘要。来源只绑稳定已有合同，避免review/self循环哈希。root未执行fixture算术代码/更新/sqrt/通信；正式运行仍须完成代码独立审查与提前私有push。

原研究作者已被分配静态Lab73，不能称他对原研究的复查为独立设计审查；root本记录不参与原研究撰写。1211独立章节作者只写course-candidate/author-check/handoff，不改已freeze来源或预填结果。
