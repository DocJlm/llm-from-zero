# Lab66实现：首次执行前的独立静态审查

2026-09-20。最终结论：在本次固定配置和最终设计的范围内，未见剩余阻止首次执行的静态问题。发现的一处“异常时丢失当步已采集数值”问题已由root在首次执行前修复；本代理复核了修订区域。没有运行任何Python脚本、导入torch/作者模块、静态import、训练、数值比较或故障实验；本结论不是运行通过。

## 实际读取与身份

| 文件 | 读取范围 | SHA256 |
| --- | --- | --- |
| `labs/66-training-execution/observe.py`原实现 | 1—326行全文，17,004字节 | `f5e1da139bbbd7bef6acc2d1b8d8383277c08e2d794ede208bd32c52946e68a8` |
| 同文件执行前修订 | 206—254行修订区域复读；当前文件327行、17,058字节 | `6c9b0c33622c2bb553bbcd698e10fef2878d4be279c5924544567723f85cfec8` |
| `labs/66-training-execution/config.json` | 15行全文，916字节；修订后身份不变 | `05982c764ce18372de8c3d3ea786b689ccfb563e1aaf3c125deed93b13d13098` |
| `labs/66-training-execution/README.md` | 32行初稿全文，2,798字节；修订后身份不变 | `485bc0db1ddd2c85a768416c3ed9a8b955d51e0e237647804b2a35c068f2d437` |
| `research/reading/training-systems-execution-design.md` | 继承上一项静态审查的最终52行全文范围；本轮只核身份 | `475096cfe0a8af051304229f0bdaba8f739208e280cccfa69ad9ab8977a0ff7d` |

本轮没有再次通读Lab28源码；继承[独立设计审查](training-systems-execution-independent-design-review.md)中271行全文与1936/29参数对象手算。官方PyTorch证据继承memory代理的有范围交接，不冒称本代理新全文读取。该代理补正了先前消息的精确范围：`graph.py`的saved_tensors_hooks完整类到319行（包括exit的pop），不是仅到318行；最终来源记录由`training-systems-memory-*`交付负责。

## 唯一需修问题及闭合

原版`observe.py:218`已经构造当步loss/logits的`row`，`:225`进一步收集了`before_step`梯度与状态，直到`:232`才把row加入report。若反向、有限性检查、step或后续检查点在此之前抛错，`:246`的finally会保存分支report，但当步已收集的数值仍只在局部row里，随失败退出丢失。阶段元信息和调用计数虽有保留，不等于完整保留了已完成记录。

root的执行前修订在当前`:218`—`:219`构造`complete=False`的row并立即加入report，随后原位填入before/after_step；`:237`只在drop_outputs检查点完成后将当步标为complete。原step后的延迟append已移除。当前`:240`—`:247`仍在finally保存分支，因此中途失败时已填的当步字段会进入保存对象。当前`:319`—`:323`的外层异常/最终保存路径继续记录错误与成本。

这一修复没有增加forward、backward、step、输入或分支，也没有通过故障注入验证。它解决的是内存中已采集row的可达与序列化问题，不承诺磁盘写入失败、强杀进程或机器掉电时仍能完整保存。

## 对最终设计的逐项核对

以下行号为当前修订版；218行前未变，原版后半段通常对应当前行号减1。

| 要求 | 实现位置与静态判断 |
| --- | --- |
| 观测容器不持有额外Tensor/storage强引用 | `:62`—`:69`的tensor_info只返回shape/stride、数字、字符串和bool；局部storage不进入返回值。`:117`—`:134`的module/pack/unpack事件只保存这些元信息，pack返回detach对象，外部列表保存的是该返回对象的weakref。module hook闭包捕获name和observer，不捕获本次output。没有把输出Tensor追加到长期事件表 |
| 检查点与历史分开 | `:124`—`:129`按保存事件登记槽号；`:136`—`:147`仅在检查点临时解引用，每轮显式del tensor，返回值仍是元信息。`:72`—`:85`按device、storage基地址和容量对同一检查点去重。`:175`—`:180`分别保存known、packed与并集，没有把历史地址直接相加或称完整内存 |
| view/alias字节口径 | tensor_info读的是untyped_storage的data_ptr/nbytes，并另存storage_offset/逻辑numel；不是用各view的首元素地址当独立分配。逻辑载荷可以重复覆盖同一storage，唯一容量只在同一检查点统计；两个口径都有独立字段 |
| 完整前向+loss构图scope | `:210`—`:215`的上下文同时包住model(inputs)与language_loss，退出后才在`:222`反向。观察scope不包含backward中的全部临时张量，README已明确 |
| 数值快照不延长原张量持有 | `:88`—`:106`把Tensor转为dtype/shape及Python数值列表；row、initial_values和比较报告不保存Tensor副本。checkpoint返回的也是元信息；其函数局部parameter/value/buffer等随调用结束释放，不返回到下一阶段 |
| state观察没有副作用 | `:102`和`:160`使用state.get，不触发defaultdict下标插入。初次检查点在optimizer创建且zero_grad之后；第一次前向仍无state，第一步之后建立，第二次前向继续存在 |
| 初始化与清理 | `:184`固定默认FP32，随后调用固定Lab28的configure_cpu并按同一配置建模；构造器再转FP64。两臂都执行这条同seed路径。`:194`、`:207`、`:233`显式set_to_none=True；`:234`仍向检查点传logits/loss，`:235`删除后`:236`再记录drop_outputs |
| 4次调用预算 | 配置为两臂、每臂2步。main只调用一次control与一次observed；每次循环只有`:213`的一次model调用、`:222`的一次backward、`:228`的一次step。没有调用Lab28 run/main、其它probe、生成或额外验证forward。各操作前后分别递增attempted/completed；目标呈现只在model+loss完成后记8个，正常合计32 |
| 固定1936/29、first/steady状态与step字节 | `:202`—`:204`记录参数元素/对象数，`:262`—`:271`核手算载荷及首轮前向state=0、第二轮=29；指定AdamW路径下矩为FP64、step按默认FP32单列116字节。`:277`核每个已保存step值等于update；这些都是待运行检查，不在此预填passed |
| 真正检查了什么形状 | `:279`—`:282`只检查实际模块输出，如embedding、QKV融合投影、FFN up和model输出。没有把未设module hook的Q/K/V视图与scores宣称为hook实测；README保留源码推导边界 |
| 对照范围 | `:257`比较初始值；`:258`检查两步；`:259`比较完整updates数值结构，包含每步loss/logits、before_step参数/梯度/已有状态、after_step参数/梯度/状态及complete。Python字典/列表相等是本次已保存数值的精确相等，不是位模式、地址、内存生命周期或性能等价证明；`:286`和README明确限制结论 |
| 结果与成本保留 | `:41`以x模式写文件；`:295`拒绝已有输出路径，`:298`目录创建exist_ok=False，避免常规重复运行覆盖。run-start在运行前序列化零调用计数；分支finally保存完成/部分记录，外层manifest引用持续更新的costs并在finally保存execution。调用失败有attempted与completed区别；失败不会被改成完整通过 |
| 来源与执行条件 | 导入固定Lab28前`:48`核源SHA；`:53`—`:58`抑制该导入写bytecode，不调用原main。`:293`—`:294`限定Python3.12与torch2.8.0+cpu，manifest记录完整Python版本及三份实际源身份。模块开头非assert的优化模式guard在torch导入前；校验本身也使用require，未靠assert在-O下维持合同 |

配置中的固定值与设计一致。权重/梯度各15488、两矩30976、mask128、输入/目标各64均沿用上一轮独立手算；保留logits的2×4×7个FP64值加一个FP64 loss，共456字节，与`:273`检查的命名输出载荷一致。这个数不是所有输出或图内激活的总容量。

## 结论的实际边界

已审的是这三个固定文件、指定Lab28定义和最终设计之间的静态关系。没有验证实际loss、保存槽数量、weakref死亡时刻、实际29份state创建、对照数值相同或检查数全部通过；这些只能由root的一次固定运行及保存结果给出。

输出拒覆盖是本地单次运行合同，不是通用并发存储或抗恶意路径沙箱。异常保存覆盖正常Python异常路径里已经采集的元信息、当步数值和调用计数；若输出介质本身不可写、进程被强杀，仍可能无法保存。没有为这些范围外情形加故障扫描。

本轮仅新增本记录，未修改实现、config、README、设计、旧独立记录或Git。问题修复由root完成并已在运行前静态闭合；此审至此结束，不扩大实验或重复原套件。
