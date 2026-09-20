# Lab68 首次固定结果：独立只读审查

状态：完成；本次范围内未发现阻塞问题。日期：2026-09-20。

## 1. 本次实际做了什么

本次只审 `labs/68-activation-recompute/results/reference-v1/` 的五个文件。使用 Python 标准库读取原字节、计算 SHA-256，解析两个 JSON，并检查完成状态、八类检查、两路初始化摘要、执行计数、事件及 F 时点的槽位/别名元数据。另按报告的五项来源清单读取当前原文件字节，核对身份。

此前已经完整静态阅读设计和四个实现文件，范围见 `training-systems-recompute-code-review.md`；本次不将此前阅读重复计为新源码通读。没有导入 Torch 或实验模块，没有解码 `.pt`，没有执行作者 CLI、模型、反向传播、优化器、重放或新增故障注入。只有 JSON 元数据的独立重新分组和加总；没有重新计算任何模型张量。

因此，以下“32 个初始化张量相等”“29 个梯度相等”“118 个更新状态张量相等”等均指**读取到的作者运行比较结果**。本审查独立证实的是文件身份及报告内部记录的一致性，不能据此称自己再次验证了这些 `.pt` 中每个张量的数值。

## 2. 五文件身份

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `checkpoint.pt` | 203607 | `52a2b7eba2f07c2ccbe4a6f9c4df16e1bcf3faac70c09764bbca22bf86d9e110` |
| `initial.pt` | 34051 | `0c1f70d4d5461b2dcd27c548f9a4efd9d88df7a1c54a7cc6f510ef1ca5a7db54` |
| `ordinary.pt` | 203607 | `a0adb039fd7b8a50ec864c734d240c108b8c10b447ace78185452f8171cd15da` |
| `report.json` | 196263 | `699d1f7aa538d2f2b2b89a9fedf85614913110af24638f85f96abf22912c4418` |
| `run-start.json` | 3761 | `66df0582e0a74327279b9ab4fcc34a8a8e4384f769ac4a458c639491e3421ad9` |

报告中 `artifacts_excluding_report` 的四项与实际字节全部匹配；三个保存项均记录 attempted/completed 为 true、error 为 null，身份与上表一致。两个 JSON 的 schema、启动时间、config、sources、environment 和新建输出目录标记一致。启动记录是 preflight、零执行计数；最终报告是 complete、`complete=true`、`error=null`、`current.math_phase=no_model_calls`。

报告绑定的来源也均与当前字节匹配：

| 路径 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `labs/68-activation-recompute/config.json` | 1249 | `748b33b2fc312a6023c1f227478cfb8e1ef8bc5e3abd97ae005f402946822447` |
| `labs/68-activation-recompute/mechanism.py` | 8747 | `f2e2b3025a2ba69a83d43bdb0359ca4afa7e38f9ece2cd7d6b65b0b480a8387a` |
| `labs/68-activation-recompute/run_lab.py` | 20971 | `9e6327a6729c0a32567497c7f1c9588ea10ad49a7f0840e06e00080cfdf5ac80` |
| `labs/28-transformer-block/decoder.py` | 12945 | `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1` |
| `research/reading/training-systems-recompute-design.md` | 18337 | `ddc3fecd4fa09b46027e860b35938402f71d63db6fab0a65d97e8f5c46262b1a` |

本次没有操作 Git。源是否属于某个提交由根代理管理；此处结论以这些实际字节身份为准。README 不在运行的五项数值来源身份里，后续文档更新不应伪称更改了这次运行来源。

## 3. 预算、初始化与八类检查

两路的输入均为 `[[0,1,3,4],[0,2,3,4]]`，目标均为 `[[1,3,4,6],[2,3,4,6]]`，形状 `[2,4]`，每路 8 个有效目标。两路各记录 29 个参数对象、1936 个参数元素；各自对共同初始状态的比较均为 32/32 exact、最大绝对误差 0、无 mismatch。

配置为 CPU float64，初始化时默认 dtype 为 float32；报告环境为 Python 3.12.10、Torch 2.8.0+cpu、算子线程数 1。没有 AMP、随机前向算子或多设备路径。两路都完成一次原始前向、loss、反向、AdamW 更新，合计各 2 次、16 个目标；attempted 与 completed 均一致。它们是从同一初态出发的两条对照路径各更新一次，不是同一模型连续更新两次。

| 保存的检查名称 | 报告结果与本次读取范围 |
| --- | --- |
| `identity_initial_state_and_targets` | passed；共同模型、buffer、优化器、CPU RNG 与每路 8 目标 |
| `finite_budget_and_recompute_entries` | passed；2 次原始 F/loss/B/update；region 总进入 3 次、Block 总进入 6 次 |
| `forward_and_loss` | passed；2/2 exact，最大绝对误差 0，无 mismatch |
| `all_parameter_gradients` | passed；29/29 exact，最大绝对误差 0，无 mismatch |
| `one_update_parameters_and_optimizer` | passed；118/118 exact，最大绝对误差 0，无 mismatch；两路参数均有变化，Adam step 均为 1 |
| `cpu_rng_and_buffers` | passed；报告明确注明本 fixture 无随机前向算子，不验证 Dropout/设备 RNG 重放 |
| `outer_slots_same_point_aliases` | passed；ordinary/checkpoint 均 true；本次另从 JSON 重建分组与合计，见下一节 |
| `new_output_and_readable_evidence` | passed；作者保存后读回比较为 initial 32/32、ordinary 244/244、checkpoint 244/244 exact，误差均 0；本审查不重复解码 |

“exact”是作者比较器报告的张量相等计数，不是说两个 `.pt` 序列化文件的字节相同：两份 `.pt` 的 SHA 本来就不同。报告没有失败项或遗留错误；它也没有为没有运行的路径提供结论。

## 4. 重算事件：计数不是完整 FLOPs

ordinary 的原始前向依次记录：region_enter → Block 0 enter/return → Block 1 enter/return → region_return。checkpoint 原始前向同样完整返回；其反向阶段追加：region_enter → Block 0 enter/return → Block 1 enter，然后事件结束。

因此，checkpoint 的反向确实进入了第二个 Block，但没有记录它的正常返回，也没有 region_return；这与已静态核对的 non-reentrant early-stop 合同一致。不能把 6 次 Block 进入当作 6 次完整 Block 计算，更不能据此直接得到“多算了多少 FLOPs”或运行时间倍率。此次输出支持观察早停的函数路径，没有测试任意含副作用、随机状态或设备迁移的函数。

## 5. F 时点槽位与别名的独立元数据核对

本次对报告 JSON 里的每个 reachable slot 按 `(device, storage_data_ptr, storage_nbytes)` 重组非空 storage，重建 `also_named_by`，与保存的 `storage_groups` 完全一致。另检查历史槽号分区、同一槽在历史/F 中的元数据对应、载荷乘法与合计。只是重算记录在 JSON 中的整数，没有访问张量或分配器。

| F 时点指标 | ordinary | checkpoint |
| --- | ---: | ---: |
| 历史外层 pack 槽数 | 63 | 15 |
| F 时点可达槽数 | 63 | 15 |
| 已失效槽数 | 0 | 0 |
| 历史/可达逻辑载荷（B） | 34568 | 3304 |
| 非空 storage 组数 | 60 | 13 |
| 同一时点去重 storage 字节（B） | 33096 | 2856 |
| 空 storage 槽数 | 0 | 1 |

注意 `empty_storage_slots=[2]` 表示**槽号 2 是空槽**，不是有两个空槽。该项形状 `[0]`、float32、numel/载荷/storage_nbytes 均 0，data_ptr 为 0；它未被合并成一个普通的非空 storage 组，也未为总字节数贡献数据。

具体可核对的别名例子：

- ordinary 的槽 `[12,14]` 共用 512 B，`[37,39]` 共用 512 B，`[59,60]` 共用 448 B。重复计入载荷的这三项合计 1472 B，`34568−1472=33096`。
- checkpoint 的 `[11,12]` 共用 448 B，`3304−448=2856`。15 个槽扣除 1 个空槽及这一对中的一次重复，得到 13 个非空组。
- 两路槽 0 均与 `ids` 共用 storage，槽 3 均与 `boundary_input` 共用 512 B。ordinary 槽 53/checkpoint 槽 5 分别与各自的 `block_output` 共用 512 B。若干槽还与模型已有参数、targets 共用 storage。
- pack 阶段分组为 ordinary：embedding 2、blocks 50、final_norm_and_head 7、loss 4；checkpoint：2、2、7、4。unpack 历史分别有 63/15 条，阶段均为 backward。

这些既有对象别名说明：storage 合计不是“checkpoint 独占新申请的内存”，两路合计之差也不能解释为已释放的 CPU/GPU 内存。外层 hooks 会受到内部 checkpoint hooks 的覆盖；F 是指定的前向结束观测点，不是整个进程或训练期间的峰值。数值支持本实验狭义的“外层保存对象与 F 时点可达 storage 集合变小”，没有 GPU 峰值、分配器缓存、总常驻内存、工作区或速度结论。

## 6. 审查结论与保留边界

本次五文件身份和报告内部记录一致，固定八类检查全部通过，未发现需要修改数值源码或重新执行的事项。可以在 README/正文中采用这次实际观测，但必须保留 CPU 小模型、两路各一步、外层 hooks/F 时点的条件。

根代理告知的进程退出 0、约 3.35 秒是本次运行工具记录，本审查没有复测；它不是受控训练 benchmark。没有验证含 Dropout 的广泛 RNG 保持、GPU/多设备、任意输入边界梯度、所有 checkpoint 变体或失败恢复。此前静态审查指出的失败路径边界仍在：中间证据组完整赋值之前发生异常，不保证每个中间张量都已保存；此次成功运行不能替代失败注入证据。无需为这次成功结果扩大测试范围。
