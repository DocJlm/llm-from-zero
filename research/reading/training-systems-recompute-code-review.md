# Lab68 独立静态代码审查

2026-09-20。**静态通过：未发现阻塞这份固定两路实验首次执行的问题。** 这不是运行通过；8类运行检查尚待首次真实执行。没有导入Torch、实验模块或Lab28，没有执行模型、数值程序、保存/读回Tensor、额外前反向或故障注入。

## 实际阅读与核查

完整读 `labs/68-activation-recompute/` 四文件：README 84行、config 19行、mechanism.py 192行、run_lab.py 365行；后者分1–180、181–365两段，输出未截断。对照已完整读的18,337字节设计及此前独立设计审查，复用本代理已核PyTorch2.8 nonreentrant/外层saved-tensors合同，没有再次通读全部AMP源码。

实际只执行标准库读取/hash/JSON/AST：两个Python文件AST解析通过；run_lab内CONFIG_SHA、DESIGN_SHA、DECODER_SHA三常量与实际文件一致。AST定点检查final_checks没有直接forward/embed/backward/step调用；这只是辅助，下面的结论还依据完整控制流人工阅读，不将符号不存在当完整语义证明。

## 关键实现判断

### 初态与仅有的两次更新

`mechanism.py:28–68`递归detach+clone初态和证据，包含model、非持久buffer、梯度None身份、optimizer、训练模式和CPU RNG。第二路创建新模型/optimizer后load公共初值；非持久buffer另核相同，最后才恢复CPU RNG。没有从普通路更新后的模型继续训练。`run_lab.py:135–144`保存与比较恢复初态，普通路也走相同恢复检查。

配置固定两路、每路[2,4]的8个目标。`run_arm:147–165`只有一次原forward/loss、一次loss.backward、一次optimizer.step；`main:325–330`按固定arms遍历两次。没有更新后测loss，没有验证前向、重新抽样、autograd.grad或有限差分。

`final_checks:212–286`只比较已保存的Tensor/元信息与本次自己的文件，不再次调用模型。compare_tree在no_grad内核对dtype/device/shape、有限性、同容差及逐位相等计数；检查覆盖两路全部29个参数梯度、一更新后参数/optimizer和RNG/buffer。step标量另核恰为1。来源、配置与输入身份及固定分母核查不会改变训练目标。

因此程序结构支持预定**总2次更新、16个目标呈现**的合同；实际attempted/completed及重算入口仍必须由首次结果确认，不能提前写为已完成次数。

### checkpoint边界与早停

`mechanism.py:153–192`按原模型embed→两Block→final_norm/head→language_loss执行；普通路和checkpoint路共享同一个region函数。没有在循环里生成捕获可变block的延迟lambda，也没有detach边界输入；Embedding参数梯度仍在对照里。

`checkpoint(region, boundary_input, use_reentrant=False, preserve_rng_state=True, determinism_check="default", debug=False)`和原forward外层`set_checkpoint_early_stop(True)`符合固定2.8接口。region闭包读取model和用于记录的阶段，事件值不参与tensor计算；未访问_saved属性触发额外重算。

入口/正常返回分别记录。预算检查允许重算尾部返回缺失，最多3次region进入、6次Block进入，不把它们当完整FLOPs或时间。检查还要求本固定模型的checkpoint backward确实进入region一次；这是一项待实际验证的机制条件，不能由静态审查宣称已观察到。

### F时点、弱引用与别名

`OuterSavedObserver.pack:95–101`返回detach包装，日志只存标量元信息和weakref；unpack返回相同packed并记录元信息，没有原地修改或clone观察数据。真正持有packed的是图保存槽。observer对象可能因绑定hook继续存在，但自身不强持这些packed tensor。

`forward_and_loss:185–192`在外层hook上下文退出后构造同一命名集合并调用F观察；`run_arm:149–152`待其返回后才clone logits/loss。F中的live、named及storage临时强引用在观察调用/前向辅助函数返回后离开，不被放进报告。两路的命名集合均含参数、buffer、ids/targets、boundary_input/block_output/logits/loss，没有一边额外保留内部层列表。

`observe_forward_end:108–150`先在同一时点收集仍活着的packed，再按(device,data_ptr,nbytes)对非空storage分组，并与此时命名对象做别名匹配。历史槽、live/dead、逻辑载荷、去重容量分列。nbytes=0单列管理槽，不用零地址宣称共享；numel=0但底层storage非空的情况仍按容量分组，不被误删为零。

`observation_check:172–209`用记录的同点元信息重组这些集合，检查分组/计数/别名一致性；没有用已死亡槽历史地址跨时刻追踪，也没有规定必须节省某个比例。它验证记录自洽，不能独立证明元信息涵盖整个进程。README已明确外层hook被checkpoint内部hook遮盖，不将这份集合当全部激活、实际释放量或峰值，因此采用范围合适。

### 异常、完成数和保存

每路record/evidence在模型计算前挂进driver的共享report/tensors；pack/事件/F记录持续直接写入共享记录。forward、loss、backward、optimizer调用都有attempted/completed；其它操作以current.stage定位，不能把它读成每一次clone都有独立完成计数。

`run_arm`在F之后保存原输出证据，再backward，再保存梯度状态，最后step。若backward失败，此前完整的输出/F/事件仍可由finally保存；若step完整返回但随后clone或保存失败，optimizer completed已经记为1，不回写成没执行。`main:339–343`明确step中途失败的部分更新状态未知，已采纳设计审查的限定。README也没有再声称逐位置boundary_input梯度已实测。

`save_evidence:100–115`每个命名文件仅尝试一次、以xb拒覆盖，先登记保存尝试再写；失败文件不会在finally被静默重试。已完成文件记录字节/SHA，最终检查只对本次新建目录里的这些文件核SHA后weights_only读回。输出目录必须不存在；没有读任意用户报告动态执行源码的入口，旧decoder导入先核固定SHA，旧main不会被调用。

保存边界仍有限：forward/after_backward/after_update数值以整组证据赋值；如果一组clone中途异常，不能保证该组内部先完成的每一个临时副本都已挂进driver。这里能保证的是此前完整证据组及已写入的共享标记，不能扩称“所有中间数组必保留”。强杀、断电、磁盘不可写等也没有额外保证，README已保留限制。当前没有执行任何失败注入去验证这些分支。

## 无需扩大本轮范围

不要求新增第三路、retain_grad探针、随机seed、early_stop=False、性能计时或故障组合。无Dropout/无状态buffer变化的固定案例不证明随机mask、多设备、AMP或compile行为。外层hooks对普通路径也有影响，本实验的结论只针对这两条带相同外层观察机制的路径，现README已足够收窄。

下一步是由root按既定一次执行预算真实运行并审结果；若失败，先保留记录和已发生调用，不以改seed、容差或追加确认运行来消除失败。本静态审查不预填数值、槽数、去重字节或任何通过数量。

## 审查身份

| 文件 | bytes | SHA-256 |
|---|---:|---|
| README.md | 7242 | `4cdd4ebc20195d87f4923a8b80be51a940a4180f47f8a9d44b2894c1f141ebe1` |
| config.json | 1249 | `748b33b2fc312a6023c1f227478cfb8e1ef8bc5e3abd97ae005f402946822447` |
| mechanism.py | 8747 | `f2e2b3025a2ba69a83d43bdb0359ca4afa7e38f9ece2cd7d6b65b0b480a8387a` |
| run_lab.py | 20971 | `9e6327a6729c0a32567497c7f1c9588ea10ad49a7f0840e06e00080cfdf5ac80` |

设计SHA `ddc3fecd4fa09b46027e860b35938402f71d63db6fab0a65d97e8f5c46262b1a`；旧decoder SHA `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。本报告只新增当前授权路径，未改四源、设计、旧冻结包或Git。
