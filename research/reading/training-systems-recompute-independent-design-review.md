# 1206 重计算有限设计：独立审读

2026-09-20。结论：**没有阻塞实施的设计问题，可以按既定两路预算继续。** 本次只读设计和必要定义，没有导入Torch、执行模型/数值程序、读取新实现内容或增加实验路径。原作者正在静态实现，本报告不把设计认可当作实现或执行验收。

## 实际审读范围

全文读 `research/reading/training-systems-recompute-design.md`，包括全部八节、固定工作量、8类检查和失败合同。为核接口实际对应，读旧 `labs/28-transformer-block/decoder.py` 82–205行：FFN、Block、TinyDecoder、embed/forward_hidden/forward、批次、loss、参数预算以及run开头。没有运行run，未将此范围登记为本次完整通读271行。

定点回读固定PyTorch2.8 `torch/autograd/graph.py` 239–328行，核外层pack返回detach、unpack合同、最内层hook优先和禁止原地修改。nonreentrant公共接口、early_stop、输入保存器、RNG及内部hook依据本代理已经读完的AMP/checkpoint研究包；本次不再把这些代码全文读一遍，也不增加研究覆盖声明。仅用文件字节hash确认身份。

文件定位发现新的 `labs/68-activation-recompute/mechanism.py` 与 `config.json` 已存在，但本次没有打开它们；不对仍在写的实现作结论。

## 逐项判断

| 关注点 | 结论与理由 |
|---|---|
| 两路工作量 | 正常/重计算各一次原forward、一次loss、一次backward、一次AdamW.step，总计两次更新尝试与16次有效目标呈现。每路的loss分母仍为8，不能在两路比较时把分母变成16。设计对此一致。|
| 共同初值 | 初值与RNG采用独立detach+clone，第二路构造后load并恢复RNG，避免浅state_dict被第一路更新污染。检查模型buffer及空optimizer初态也已列明；不将固定无Dropout输入冒充新盲测。|
| 边界与输入 | `embed(ids)`在checkpoint区域之前，两个Block在区域内，final_norm/head/loss在外。旧模型的embed含token和位置Embedding相加，与其原forward一致。boundary_input不断图；整数ids无需且不能按普通浮点叶输入求梯度。全参数梯度含Embedding，能发现典型detach断图。|
| nonreentrant与早停 | 显式use_reentrant=False；2.8采用set_checkpoint_early_stop(True)上下文而非把early_stop当用户函数关键字。只包原forward即可保存设置。进入/返回日志只作观测，提前退出后尾部返回可能缺失，不等于整段完整重做一次。日志值不参与tensor计算，且禁止_saved读取触发额外unpack，边界明确。|
| 外层hooks遮盖 | 公共saved_tensors_hooks只采用最内层一对；checkpoint内部hook接管区域内保存。外层可见边界输入保存器和区域外保存，不可据外层槽减少推断内部无对象。两路都使用同一种观察hook，未强加第三条无hook运行。|
| F时点与clone | F在原forward/loss结束、hook上下文退出、backward与报告clone之前；两路持有同一组命名tensor。报告副本之后产生，不纳入F指定集合。初值快照等仍可能占进程内存，设计没有将F集合冒称RSS或全程序峰值，所以并不矛盾。|
| 别名去重 | 活的packed对象在同一F时点按device/data_ptr/nbytes分组，既有逻辑载荷和实际storage容量，又标与命名对象的别名。历史槽与可达槽分开，地址不跨时间/路径追踪；空storage的0地址不作为共享证据，0元素但非空底层storage也没有被一概当作0容量。|
| 保存与失败 | driver持续持有已完成阶段和数值副本，backward失败可保留既有logits/loss、F记录与事件；step完成而保存失败时仍记录step已完成。断电、强杀、磁盘不可写不保证全部落盘，合同没有虚构这种保证。|

## 两条写作/实现范围提醒

**1. 不将Embedding参数梯度对照写成“已逐位置测过输入梯度”。**

当前设计没有给非叶boundary_input调用retain_grad，也不另做autograd.grad。参数梯度通过能够检查Embedding路径未被整体切断，却不是每个batch/位置的boundary_input梯度被独立保存比较；Embedding梯度本来含对重复token/位置的汇总。现设计仅声称查典型断图是成立的。建议正文继续用“全部参数梯度（包含Embedding）一致”，不扩大成“所有输入梯度逐项实测一致”。无需增加新探针或运行。

**2. step抛错时，attempted/completed应保留不确定的部分更新状态。**

设计已经正确区分“step完成、随后保存失败”。另一个实际实现边界是：optimizer.step在内部中途抛错时，attempted可为1、completed为0，这并不证明任何参数都没改过。报告应保留异常发生阶段和已有对象/证据，不把completed=0翻译成“零参数更新、可直接重试”。这只是失败解释规则，不要求故障注入或增加检查组合。

以上均为防止后续表述超过证据的限定，不阻塞目前一次两路方案，也不要求改容差、种子、数据、输入或预算。

## 检查数量与未测边界

本次实际执行量：0 Torch导入，0 forward/backward/step，0数值运行，0故障注入。只读文件并用标准库计算身份。没有重新执行旧Lab32或新的Lab68，没有把“预计最多6个Block入口”当作已测结果。

该设计不证明Dropout、多设备RNG、自定义generator、AMP、compile、可变buffer、副作用重放或真实显存/性能；设计已经把这些留在原理和限制说明中。后续验收只需按现有一次执行证据检查合同，不为本次设计审读另增实验。

## 读取身份

固定PyTorch提交：`ba56102387ef21a3b04b357e5b183d48f0afefc7`。

- 被审设计：18,337 bytes，SHA `ddc3fecd4fa09b46027e860b35938402f71d63db6fab0a65d97e8f5c46262b1a`。
- Lab28 decoder：`446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`，与设计声明一致。
- graph.py：`ee04db40dc182b9e9f225dda52a14bf92ccdbcef8021137cb4409aec3d70d405`，与设计声明一致。
- checkpoint.py：`255ec2eccfa184eb3e13ef4791955d1f6f010d8ef1f59e7a8eccb9da26161314`，与已冻结研究/设计一致。

本报告独占新增路径；未修改设计、1205候选、旧研究包、源码、docs/labs或Git。
