# 1211：FSDP2 CPU offload 与 checkpoint 的限定一手阅读

日期：2026-09-20。范围：PyTorch 2.8 固定提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7` 中 CPUOffloadPolicy、必要的参数/梯度搬运与状态字典转换；对应 2.8 文档中的同步 DCP save/load、Module state_dict/load_state_dict。此记录是静态源码阅读，**没有导入 PyTorch、调用任何模型/通信/数值/训练/benchmark 或运行网页示例**。只做官方文件抓取、文字读取、标准库 HTML 解析和字节哈希。没有 Git 操作。

## 排重、固定身份与实际范围

先全文读本项目 `AGENTS.md`，再检索 `research/reading/*.md` 的 `CPUOffloadPolicy/FSDP2/fully_shard/distributed.checkpoint/StateDictOptions`。检得并全文阅读 `training-systems-course-planning.md`；其中相关内容是官网入口/片段级记录，不能继承成这些接口或源码的完整阅读。本轮没有新读 Datawhale/DeepSpeed/FSDP1 实现，也没有将其他代理的教程/ZeRO 阅读算作自己的全文阅读。第一次宽泛 checkpoint 搜索截断，仅作定位；后续有界读取才计入本表。

六个源码文件的快照根为 `.references/training-systems-sharding/offload-checkpoint/`；下表路径均相对于该根。SHA256 为下载字节的哈希，行号来自本地保留空行的原文件，**不是网页搜索工具压缩空行后的行号**。这六个文件已达获准源码预算；没有扩读其导入的整套 distributed 实现。

| 固定官方源码 | 字节 / 总行数 | SHA256 | 本轮实际逐行范围与完整单元 |
| --- | --- | --- | --- |
| [torch/distributed/fsdp/_fully_shard/_fsdp_api.py](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_api.py) | 3347 / 75 | `649484198fd0dba028f25a9f732b59bd7570aaf24082c8d70f056dea3caf89dc` | 1–75 全文件，含 MixedPrecisionPolicy、OffloadPolicy、CPUOffloadPolicy 三个完整类 |
| [_fsdp_param.py](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py) | 41522 / 896 | `12e459491589b623158627846f837175eae353e685f691875b5eb6b7884896e1` | 147–436、539–628、650–862、867–896。完整读状态枚举/ParamModuleInfo/ExtensionsData；FSDPParam 仅选定完整方法：构造、初始化分片及后向重分片元数据、dtype/extension 初始化、三种状态切换、共享位置替换、DTensor 包装、存储分配/释放、all_gather_inputs、梯度/local tensor 属性、mesh 属性/状态断言、reset_sharded_param；末尾四个存储/赋值辅助函数。未称整类或整文件全文 |
| [_fsdp_collectives.py](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_collectives.py) | 26800 / 661 | `3bf079219682d1a9439b81754af65e87f69157ec69f20f065e5565519f7093d9` | 164–272、375–570：完整 foreach_all_gather、_get_param_all_gather_inputs（含嵌套筛选函数）、foreach_reduce。另 273、371–374 只作边界定位，不据此声明读完 copy-out |
| [_fsdp_param_group.py](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py) | 35452 / 769 | `2798a87b2631091df738afaff6dfcead38ce0cc421585b4331ecaaefb4e784f5` | 243–261、484–510、545–561、614–635、695–740：完整 lazy_init、finalize_backward、_wait_for_post_backward、三种组状态切换、state_dict hooks、CPU 参数位置校验、共享参数/模块信息收集；相邻空行/注释与 563、638 装饰器只定位 |
| [torch/distributed/checkpoint/state_dict.py](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py) | 56348 / 1498 | `73fec3c203647ff1721a83eb522a9fbc24cd16633b2d883ae24fa3236c7e4ef8` | 1–1378 连续完整读取：类型/选项、FQN/共享映射、模型/optimizer get/set、全量/CPU 转换路由与所含辅助函数。1381–1383 仅看下一接口边界；1384–1498 两个 monkey-patch helper 未读。已有方法内 FSDP1 分支一起读到，但没有追入 FSDP1 实现或据其推断 FSDP2 |
| [torch/distributed/_state_dict_utils.py](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/_state_dict_utils.py) | 29277 / 819 | `5e767c12b298618349245bf6be89ba2d696df8c6f90ad145651cdd23eb9458c1` | 1–31、74–333、525–819：完整 identity、递归遍历、gather/CPU offload、广播/本地分配、嵌套状态字典展开/重建。32–73 的 legacy ShardedTensor gather 及 334–524 的 copy/CPU staging/similarity helper 未读 |

对应页面是 2.8 版本目录、2026-09-20 抓取快照，不能把可移动网页目录冒称上面的不可变 Git commit。下载完整 HTML 只是保存快照；实际阅读限于下面选择的完整 API 条目。`extract-pages.py` 用 Python 标准库 HTMLParser 提取既有 HTML，没有导入 torch；selected 文本保留示例文字，只读不运行。

| 官方页面与缓存 | 字节 / SHA256 | 实际阅读 |
| --- | --- | --- |
| [Distributed Checkpoint 2.8](https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html)，`pages/distributed.checkpoint-2.8.html` | 299008 / `4fa6245e994b1748771e21ceeadb91aa0878d0878dd2f1a98cac9ca36b8fd31e` | HTML 1577–1587 的简介；save 条目 1602–1686，load 条目 1755–1842 全部说明、参数、警告、代码文本。对应 selected.txt 的 1–124 行完整读取；未全文读 storage/planner/async 等整页 |
| [Module 2.8](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html)，`pages/torch.nn.Module-2.8.html` | 237446 / `24f428faa4cb6eb86e6a484d3ed02932f14c9fb0eafca4b609c681ffa7baa9fc` | state_dict 条目 HTML 2757–2810、load_state_dict 条目 2045–2098 全部说明与示例。对应 selected.txt 1–69 行完整读取；未读其它 Module API/底层实现 |

两个提取文本 SHA256 分别为 `a118f37f51efcdfb6628e9d1edcb64407ef44bdc105b1f7d55af776e11fe2177`、`13992ab925c2578a36cd8795a845418f3ad0a77e0258e0ce432a9e2cedec522e`；解析脚本 SHA256 `185603a8ac47ec2165e79c7acc8715906fcd74957b50675917194db4960c50a5`。网页中部分文字仍使用旧 `save_state_dict/load_state_dict` 名称，load 例子也展示旧调用；本记录据当前条目的合同区分 `dcp.save/load` 和 module 的 `load_state_dict`，不照抄旧示例为新实验。

## CPU offload：放在哪里、什么时候搬

1. **训练状态在 CPU，并不是只把 checkpoint 文件放 CPU。** CPUOffloadPolicy 的完整合同明确：分片参数、分片梯度、optimizer states 放 CPU，optimizer step 在 CPU；参数在 all-gather 前 H2D，梯度在 backward 中 D2H。计算所需的 all-gather 后参数仍在计算设备上，释放时间跟 `reshard_after_forward` 有关。因此不能将它写成“GPU 上始终没有参数”，也不能仅据此承诺更快。[策略定义 58–75](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_api.py#L58-L75)

2. **分片还带有全局布局。** `_init_sharded_param` 根据 placement 和 rank 取本地块，对必要尾块预填充，再转 CPU/按策略 pin；最终注册的是 `nn.Parameter(DTensor)`，其 local tensor 是实际 CPU 分片。非零维度分片在此版要求能整除；不是任意矩阵都可按任意维度不等长分片。这里的“CPU 分片”不意味着丢掉 mesh/placements/global shape。已 materialize 参数进入 fully_shard 之前怎样迁移由主函数负责，本子范围不把内部 device 断言改写成用户必须始终先在 CPU 建模的规则。[初始化 258–393](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py#L258-L393)

3. **H2D 先准备本地块，再进入网络通信。** SHARDED 路径的 `all_gather_inputs` 对本地参数数据执行到计算 device 的 `non_blocking=True` 复制，再按 `param_dtype` 转换；extension 分支也先搬本地 tensor。`foreach_all_gather` 在 copy-in stream 准备输入，all-gather stream 等它后才调用集合通信。这里的 host/device 搬运和 ranks 之间的 all-gather 是两段不同的流量，不能在资源账中混成一项。SHARDED_POST_FORWARD 的缩小 mesh 分支另有路径，不能机械假定所有 gather 都从 CPU 重搬。[参数输入 676–755](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py#L676-L755)、[集合入口 164–270](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_collectives.py#L164-L270)

4. **D2H 是否异步取决于是否已有梯度要累加。** `foreach_reduce` 先执行设备归约/必要的 HSDP all-reduce，按 `orig_dtype` 转换归约结果，再取各参数的本地梯度。CPU offload 分支只有 `pin_memory=True` 且当前 `sharded_param.grad is None` 才设 non_blocking；若已存在 CPU 分片梯度，后续 CPU 加法要等复制完成，因此此处选阻塞复制。新梯度再包为 DTensor，已有梯度则加到其 local tensor。不能沿用 FSDP1 的某条泛化说法断言 FSDP2 CPU offload 完全不能累积梯度。[完整归约方法 375–568，尤其 508–547](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_collectives.py#L375-L568)

5. **pinning 有内存成本，也不是取消等待。** 策略默认 pin 分片参数和梯度；代码为允许异步的梯度复制记录 event，`finalize_backward` 对该 event 调用 `synchronize()`，以便 CPU optimizer 使用完成的数据。策略未声称所有 optimizer states 都 pin，也未保证任何负载都能把所有复制隐藏。当前记录只说明这些直接调用与公共合同，没有独立审计 HSDP、自定义归约 hook、编译/量化 extension 下所有 stream 组合的正确性。[finalize 484–510](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py#L484-L510)

6. **从 meta/加载状态恢复后仍要满足 CPU 位置。** `reset_sharded_param` 会重新取 module 当前 Parameter 引用，必要时重填充与 pin；`lazy_init` 调用重置及 CPU offload 校验，若分片参数不在 CPU 则报错，错误提示给出 CPU state dict 或 `to_empty(device="cpu")`。这支持说明“加载目标位置是合同的一部分”，但不是任意 assign/meta/tied 组合都已验证。[reset 820–861](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py#L820-L861)、[校验 695–709](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py#L695-L709)

## checkpoint：对象表示、磁盘写入、恢复安装是三步

FSDP2 注册的 state_dict pre-save/pre-load hooks 会先回到 SHARDED 状态；参数本来是 DTensor，所以直接取字典不是自动得到单个普通全量 Tensor。组 `_to_sharded` 调每个参数的 `to_sharded`，后者换回分片 Parameter 并释放 unsharded 存储。这是状态表示的转换，不是文件已写好。[hooks 614–635](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py#L614-L635)、[参数转换 539–542](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py#L539-L542)

`get_state_dict(model, optimizers)` 返回两个字典，把 optimizer 内部 parameter IDs 转为模型层级中的 canonical FQN。默认 `StateDictOptions(full_state_dict=False, cpu_offload=False)` 保留分布式张量；不等同于 rank0 独有的完整权重文件。这里只处理传入模型与优化器的状态，不能把返回两字典自动称为完整训练恢复点；数据位置、调度器、RNG、步号等仍由应用的 checkpoint 合同负责。[get API 1111–1199](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L1111-L1199)

| 需求 | 2.8 的实际接口边界 |
| --- | --- |
| 保留分片表示 | 默认 get_model_state_dict/get_state_dict；必要时只设 `cpu_offload=True` 把返回状态搬 CPU，但不因此消除 DTensor 分片布局 |
| 导出普通全量张量 | `full_state_dict=True`：对 DTensor 的所有 placements 重新分布为 Replicate，转 local 普通 tensor；该步骤是集合通信 |
| 只让 rank0 持有最终全量 CPU 字典 | 分布式初始化情况下同时设 `full_state_dict=True, cpu_offload=True`；非 rank0 最终返回空字典，但它们仍要参与前面的 gather，不可只 rank0 调用 |
| 从每 rank 都持有的全量模型字典恢复 | `set_model_state_dict`，`full_state_dict=True, broadcast_from_rank0=False`；按目标 DTensor 的 mesh/placements 分配，不是把普通全量 Tensor 生塞到任意分片对象 |
| 由 rank0 提供全量模型并广播恢复 | `set_model_state_dict` 配合 `full_state_dict=True, broadcast_from_rank0=True`，rank0 提供全量，其他参与 rank 接收；该选项只支持 DTensor，不支持 legacy ShardedTensor。不要不加检查地替换为组合 set_state_dict，见后述边界 |
| 加载分片状态 | 先建立目标模型/分片布局及已分配的目标状态，再由 DCP 读取目标所需分片，最后由对应模型/优化器加载接口处理名称与后处理 |

表的 get/full/CPU 路由见 [state_dict.py 92–137、454–469](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L92-L137)，实际 gather 见 [_state_dict_utils.py 206–331](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/_state_dict_utils.py#L206-L331)。目标布局恢复见 [state_dict.py 536–602](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L536-L602) 与 [_state_dict_utils.py 530–719](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/_state_dict_utils.py#L530-L719)。这里的 `StateDictOptions.cpu_offload` 控制状态导出/恢复位置，**不是**开启训练 CPUOffloadPolicy 的同义开关。

`_gather_state_dict` 先把 CPU DTensor 搬到 mesh 的设备类型，再 redistribute，最后才按 ranks_only 筛选并搬 CPU。所以 rank0 最终 CPU 字典不等于从未临时聚集 GPU 全量，也不证明 checkpoint 时峰值一定小。多维 mesh 全部 Replicate 的行为也说明不能把“保存普通全量”误说成只消去 DP 分片、仍保留 TP 分片。

同步 DCP 的独立边界：save 让各 rank 写自己的 DTensor 本地片；load 根据目标状态布局读所需片，支持加载时改变拓扑，但要求目标 tensor 先分配、参与 rank 的 key 一致。普通字典装载后仍需 root module 的 load_state_dict 后处理；Stateful 对象由 DCP 调其 state_dict/load_state_dict。跨 PyTorch 版本的已保存状态不承诺兼容。这些是[2.8 save/load 文档](https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html)的合同，**本轮没有读取 planner、磁盘 writer/reader 或恢复重分片算法实现，也没有验证实际多 rank 保存/恢复**。

`set_state_dict` 要求 canonical FQN、分片值为 DTensor/ShardedTensor、optimizer 字典不用 parameter IDs；set optimizer 只能在 backward 前或 optimizer step 后调用，不能冒充任意半个累积窗口的恢复。另一个容易漏掉的源码事实是 `_init_optim_state`：若 optimizer 还没有状态且参数没有梯度，helper 会放零梯度、临时将 lr 置零、调用 `step(closure=None)`、恢复 lr 并清梯度。因此 **get_optimizer_state_dict/get_state_dict 不是所有条件下绝无副作用的观测 API**。这是静态读到的行为，本轮绝未为验证它而调用 optimizer。[初始化 605–644](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L605-L644)、[调用 774–835](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L774-L835)、[set 合同 1274–1378](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L1274-L1378)

**组合入口的静态疑点必须保留。** `set_state_dict` 在 1373 行用 `optim_only=not model_state_dict` 构造 info；若某 rank 传入空模型字典，就会令 `handle_model=False`，而 `_load_model_state_dict` 的 542–543 行因此提前返回。因此不能只读 broadcast 选项说明，就给出“rank0 全量、其余 rank 的 model_state_dict 均为 `{}`，所有 rank 调组合 set_state_dict”的可靠配方。本轮未执行该组合，也没有故障注入来证明某种最终报错/卡住方式；表中明确用独立 `set_model_state_dict` 说明全量模型入口，optimizer 独立接口及组合调用的对象顺序/非空模板需要匹配具体程序再验证。此边界不扩成审计整个 DCP 产品。

## tied 参数：数值、名字与对象身份分开

FSDP2 的 `_get_param_module_infos` 在其处理的模块树中保留重复的 module/parameter 路径，用同一个 Parameter 对象建立共享位置列表；`_setattr_on_modules` 将同一个新 Parameter 写回主位置和这些共享位置。因此“一个参数有两个名字”不是“两个独立参数各分一份”。本证据限于这组受管理参数/模块的收集和替换，不扩成任意跨 fully_shard 边界共享、量化 wrapper 或自定义 setattr 都已审过。[收集 712–740](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py#L712-L740)、[替换 591–598](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py#L591-L598)

checkpoint 的 `_verify_options` 建 FQN→Parameter 与 Parameter→FQN 集合，并记录 shared_params_mapping；optimizer 的 split/unflatten 依据实际保存的参数组选择共享参数所使用的名字。这处理名称映射，不能推出任意一份只有相等数值的字典会替你重建模型代码中的 tying 关系。[映射 272–399](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L272-L399)、[optimizer 共享名称处理 711–771、838–929](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L711-L771)

教材/未来实验应先从模型定义恢复期望的参数共享关系与分片边界，再加载对应状态，分别检查数值、逻辑形状/placements、共享 Parameter 身份及 optimizer 对唯一参数的引用。`Module.state_dict` 返回浅层引用；只取字典不是冻结不可变快照。`load_state_dict(assign=True)` 可替换参数，官方要求通常在加载后建立 optimizer（开启 swap_module_params_on_conversion 是文档例外）；FSDP 的 post-load reset 也不构成本次已证明所有 tied/assign/meta 组合的理由。[Module 2.8 合同](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html#torch.nn.Module.load_state_dict)

## 交接与未完成边界

本子范围足以支持 1211 中 CPU 驻留/搬运、pinning 条件、DTensor 与全量状态字典的区别、两种全量恢复入口、DCP 分片加载的外部合同及 tied 身份提醒。研究只交付此笔记和上述快照；主代理负责 ZeRO、FSDP2 教程/fully_shard 主函数、教材/实验设计及整体验收。

没有新增训练/通信/峰值显存/吞吐成绩，没有任何实际 checkpoint 文件或 tied 参数恢复结果。未读边界还包括：DCP planner 与存储格式/异步保存、故障一致性与部分文件写入恢复、DTensor distribute/redistribute 的底层通信实现、任意共享权重跨组组合、CPU optimizer 的逐算子实现与性能、FSDP1/DeepSpeed。对应方法中读到一个辅助调用不等于已通读它所在文件；任何后续需要这些细节的声明都须另有获准的一手证据。
