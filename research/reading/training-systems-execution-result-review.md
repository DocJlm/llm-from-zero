# Lab66首次固定结果：独立只读复核

2026-09-20。开始读取结果前固定范围：只读`labs/66-training-execution/results/reference-v1/`中的run-start、control、observed、checks、execution五份JSON，以及这些记录直接绑定的本地文件身份。只用标准库/文件工具解析、比较保存字段；不导入torch/模型/作者模块，不重跑CLI、前后向、训练或故障实验。本记录是唯一新增文件。

本轮预算为六组只读检查，不新增参数或样本：

1. 五份JSON与observe/config/decoder身份，run-start零调用记录和execution最终成本/完成状态的关系。
2. 39项保存检查的名称、通过状态和实际覆盖范围；不重新执行作者检查器。
3. 对照初值与两步已保存数值结构的对应/相等，检查loss、logits、参数、梯度和optimizer状态字段存在；不重新计算模型输出或所有梯度。
4. 两臂各阶段的参数/梯度/optimizer计数和载荷表，首步懒创建、清grad与第二步保留；只核保存字段与已手算常量关系。
5. 在观察臂第1步forward_and_loss、backward、zero_grad三个固定检查点，从已保存元信息独立重组known/packed/union的storage key、logical bytes和容量；其它阶段只读汇总，不把抽查称全字段审计。
6. 保存槽/module/unpack事件的update分布、检查点弱引用状态及对应scope；只报告已保存事实和推论边界。

以上范围在读取数值前落盘。随后执行一次只使用pathlib/json/hashlib/collections的本地只读脚本，完成这六组；未保存新的数值包，也未调用作者检查器。下面是实际读取结果，不把关系复核冒称独立重算全部模型数值。

## 最终结论与保存身份

六组只读关系核对未发现矛盾。五份保存JSON的状态、成本、对照结果和抽查的storage并集一致；可以作为此次固定CPU观察的正文证据。它们不支持完整进程/GPU峰值、速度、所有输入上的hook等价或模型能力改进结论。

| 保存文件 | 字节数 | SHA256 |
| --- | ---: | --- |
| `run-start.json` | 3037 | `8ccafc86aa7e6bbb13945e2f85a700db9caae6b43b39bacb18a4e1fadcec3881` |
| `control.json` | 2503484 | `577ba38a86387f6b48dab17cd5db61035f2f1215c19ef38dd0288b4360856096` |
| `observed.json` | 2780071 | `7df0fdbd0fb47bb87f3a879f68fe8ebf9800c5b955947d08ef66a99b8deedc3c` |
| `checks.json` | 3410 | `c7daccb6464c17da5b30e476006a6461519d5db09917bde4e73c2435c4ecfbe9` |
| `execution.json` | 3038 | `3d976ebd76781a1330fe1979942f4eebdb9ded9bfbc207ed23594149a4bf5096` |

表中全部文件位于`labs/66-training-execution/results/reference-v1/`。本轮解析了五份JSON，随后按预先范围提取字段、比较保存结构和抽查三处并集；没有把数百万字节的数组逐行人工重算。

`run-start.json`与`execution.json`除execution调用计数和complete外，其余字段相同；起始记录两臂各操作attempted/completed均0，最终complete=true且没有failure字段。最终每臂forward/backward/optimizer_step均attempted=completed=2，目标呈现16，合计4/4/4和32个目标呈现。两臂的实际内容仍来自同一批8个有效目标位置。

保存环境为Python **3.12.10**、PyTorch **2.8.0+cpu**、CPU、默认FP32、计算FP64、单线程。manifest中的三份源身份与当前实际文件字节全部相同：

- `observe.py`：17,058字节，`6c9b0c33622c2bb553bbcd698e10fef2878d4be279c5924544567723f85cfec8`。
- `config.json`：916字节，`05982c764ce18372de8c3d3ea786b689ccfb563e1aaf3c125deed93b13d13098`。
- `labs/28-transformer-block/decoder.py`：12,945字节，`446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。

这些身份只核文件，不导入源码。实现和原模型的全文静态阅读范围分别见[实现审查](training-systems-execution-code-review.md)、[设计审查](training-systems-execution-independent-design-review.md)，本轮没有重复执行。

## 39项检查和数值对照实际覆盖了什么

`checks.json#/checks`有39个不同名称，39个passed=true，顶层all_passed=true。分组为3项初值/两步/数值轨迹检查、每臂16项参数/初始状态/两步状态检查，以及观察臂4项模块形状/保存wrapper检查。本轮读取了全部名称与状态，但没有重新调用inspect_results把作者检查器跑一次。

独立比较`control.json`与`observed.json`的`initial_values`及完整`updates`保存结构，均相等。两个updates均complete=true。每步包含：loss、[2,4,7] logits、before_step的29个参数/29份梯度和已有optimizer状态，以及after_step的参数/梯度/optimizer状态。第一步before_step的optimizer为空，第二步有29项；两步after_step都为29项，每项包含step、exp_avg、exp_avg_sq。29个step均保存为torch.float32，第1/2步值分别全为1.0/2.0。

这里的“精确相等”指JSON解码后的对应数值、dtype/shape与结构相等，与作者比较口径一致。它不是整个JSON文件字节相同，也不是包括有符号零等细节的浮点位模式证明；更不是重新计算每个logit或梯度后与独立数学oracle比较。

两次保存loss分别为：

| 保存位置 | loss | 实际时点 |
| --- | ---: | --- |
| `updates/0/loss` | 1.9008813935712774 | 第1次更新前，对固定批次前向 |
| `updates/1/loss` | 1.8572724442506896 | 第2次更新前，即同批经过1次参数更新后的前向 |

没有第2次更新之后再做一次forward来测最终loss。正文可以讲“再次处理同一批时loss变化”，不能写成已测得两次更新后的最终loss，不能据此讲留出质量、泛化或训练收敛。

## 阶段载荷：首步创建，后续保留

两臂每臂11个检查点，共22条阶段快照：initialized一次，以及每步forward_and_loss、backward、optimizer_step、zero_grad、drop_outputs五次。下表读取观察臂保存汇总；同阶段control的known载荷相同。单位均为字节，不是KB或整个进程内存。

| 步/阶段 | Adam state项 | 梯度 | 两矩 | step标量 | 显式持有logits+loss | known唯一storage | packed可达wrapper | known与packed并集 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 初始化 | 0 | 0 | 0 | 0 | 0 | 15744 | 0 | 15744 |
| 1 / forward_and_loss | 0 | 0 | 0 | 0 | 456 | 16200 | 63 | 35792 |
| 1 / backward | 0 | 15488 | 0 | 0 | 456 | 31688 | 0 | 31688 |
| 1 / optimizer_step | 29 | 15488 | 30976 | 116 | 456 | 62780 | 0 | 62780 |
| 1 / zero_grad | 29 | 0 | 30976 | 116 | 456 | 47292 | 0 | 47292 |
| 1 / drop_outputs | 29 | 0 | 30976 | 116 | 0 | 46836 | 0 | 46836 |
| 2 / forward_and_loss | 29 | 0 | 30976 | 116 | 456 | 47292 | 63 | 66884 |
| 2 / backward | 29 | 15488 | 30976 | 116 | 456 | 62780 | 0 | 62780 |
| 2 / optimizer_step | 29 | 15488 | 30976 | 116 | 456 | 62780 | 0 | 62780 |
| 2 / zero_grad | 29 | 0 | 30976 | 116 | 456 | 47292 | 0 | 47292 |
| 2 / drop_outputs | 29 | 0 | 30976 | 116 | 0 | 46836 | 0 | 46836 |

对应JSON定位为`observed.json#/phase_snapshots`，按表中的update和phase查找；每行字段来自`optimizer_state_entries`、`category_logical_bytes`、`known_owned_storages`、`packed_wrappers_reachable`与`known_plus_packed_storages`。

基础known集合为权重15488、mask缓冲128、输入64、目标64，总15744。前向显式命名输出是56个FP64 logits及1个FP64 loss，合456。第一步之后两个FP64矩30976与29个FP32 step共116，合计31092；清grad保留这两类状态，第二轮前向继续持有。第二轮forward的观察并集66884相对首轮35792增加31092，与保留状态账一致。

不要把66884称为“第二轮训练峰值”。这只是已选检查点、已选对象集合的容量；中间临时张量、所有激活、分配器、Python对象及保存Python列表等均不是完整覆盖。

## 三个检查点的独立去重抽查

按预定范围，只对观察臂第1步forward_and_loss、backward、zero_grad三个检查点，从原始known_owned_tensors和packed_wrappers_reachable的元信息重新组成(device, storage基地址, storage_bytes)集合，并计算逻辑载荷、唯一容量和owner分组。9个集合重组结果（3检查点×known/packed/union）全部与各自保存汇总一致；没有把其它检查点也描述成逐owner独立重建。

| 第1步检查点/集合 | 元信息行数 | 逻辑载荷和 | 唯一storage容量 | 唯一storage组数 |
| --- | ---: | ---: | ---: | ---: |
| forward / known | 35 | 16200 | 16200 | 35 |
| forward / packed | 63 | 34568 | 33096 | 60 |
| forward / union | 98 | 50768 | 35792 | 74 |
| backward / known及union | 64 | 31688 | 31688 | 64 |
| backward / packed | 0 | 0 | 0 | 0 |
| zero_grad / known及union | 122 | 47292 | 47292 | 122 |
| zero_grad / packed | 0 | 0 | 0 | 0 |

首轮forward的known与packed在唯一storage口径重叠16200+33096−35792=**13504字节**。所以不能把16200和33096相加当成独立占用，更不能把63个保存槽当63份纯激活新分配。packed内部有3组包含多owner；合并known后有24组含多owner。逻辑载荷可能重复覆盖同一底层storage，view涉及的容量也可能大于其自身逻辑范围，两列不能互相替代。

control没有saved/module/unpack事件字段，其packed集合为空意味着没有装这个观察器，不代表普通autograd没有保存反向所需信息。

## 弱引用scope和可用于正文的事实

`observed.json#/saved_events`合计126个事件、槽号连续0—125，两个update各63；module_events每步23，unpack_events每步63。所有11个观察检查点中，“仍能解引用的槽”和“已失效的槽”互斥，其合并恰好覆盖截至该update登记的全部槽。

第一轮前向结束，63个packed wrapper可由弱引用访问；反向后这63个弱引用均不能再取到其包装对象。第二轮前向新增63个可访问wrapper，第一轮的63个仍为dead；第二轮反向后126个历史wrapper均为dead。本次每步unpack次数恰为63，不能据此推广官方接口保证“一槽永远只unpack一次”。

正文可以确定地使用以下事实：

- 这次固定小模型中，第一次step才建立29份Adam参数状态，下一次前向还持有它们；step不是每个标量参数一个。
- 显式清grad使known梯度载荷从15488变为0，但Adam矩和step保留；此时logits/loss仍有456字节命名载荷，drop_outputs阶段才不再把它们计入known集合。
- 保存槽数、逻辑载荷与底层storage容量是不同账目；首轮forward的13504字节交集提供了实际别名例子。
- 在本输入与这两步计算中，hook和对照的已保存数值轨迹相等，观察有清楚的数值适用范围。

不能推广的结论包括：weakref失效即storage已释放；packed可达为0即所有激活为0；控制臂packed为0即autograd不保存；本次最高表格数即全程峰值；hook没有任何内存/时间影响；CPU对象账可以预测GPU峰值或吞吐；两个训练批次loss能证明学习助手能力提高。这些限制与已保存manifest/README的scope一致。

## 执行与审查边界

本轮六组工作只读已有约5.29MB JSON和直接绑定源文件字节。新的模型forward、backward、optimizer.step、采样、torch导入、作者CLI和故障注入均为0；没有生成第二套模型报告或重写原结果。

本记录没有证明任意环境可重现、其它输入都相等或任意失败路径可恢复；此前失败保留修复仍只有静态审查，本次成功路径没有触发它。当前结果已足够支持这次教学观察，不建议为审计继续扩大实验。
