# 1206：两条路径、一次更新的重计算机制设计

2026-09-20。**仅设计，等待root审阅与Lab68路径授权；当前模型/训练/数值程序执行量为0。** root已认可两路最小方案方向，本文件补齐固定输入、观察和失败边界。没有导入Torch，不写实现或章节，不改Lab67及任何旧资料、源码、README或Git。

## 1. 要让读者看见什么

同一小解码器读同一批符号，普通路径把一部分中间值留给反向；checkpoint路径保留进入一段计算所需的信息，反向需要时重新进入这段计算。先核这次更新的输出、损失、梯度和更新结果，再观察外层保存槽与别名。这里不回答显存到底省多少、速度慢多少、训练效果是否改善。

实际只做两路：普通路径、显式non-reentrant checkpoint路径。每路最多一次AdamW更新；不增加无hook第三路、不比较reentrant、不关闭early_stop重跑、不另加随机或副作用故障分支。随机与副作用用符号例解释，不能把这次没有Dropout的通过当成验证了随机重放。

## 2. 排重、来源与实际读取范围

本轮全文阅读以下六份既有笔记/台账/建议；这代表读了协作研究，**不代表自己重新通读两篇原论文或整份上游代码**：

| `research/reading/`下的文件 | SHA256 |
| --- | --- |
| `training-systems-precision-recompute-notes.md` | `1a641d73fc194b98a492eaff05a939240ec64925d5d57f1542ecc8c7033381b6` |
| `training-systems-precision-recompute-reading.md` | `c5a2cc6660475f507b5c1a566ff8f3cf8b280c4ac7cd2f3598d99f9e06a93f54` |
| `training-systems-precision-recompute-teaching-design.md` | `36e6cd5f3c01b04618f55199a63b39274fed78b8a04d5952c05d753fcab7118a` |
| `training-systems-amp-checkpoint-notes.md` | `361838c42e207cea9fd72e07e275d72b9bb11b62c02d63cdbae6d42156f194bd` |
| `training-systems-amp-checkpoint-reading.md` | `67eb098b2bfed7f56c64682eac48792c4b5c962164139e67e32b7ed60538ee70` |
| `training-systems-amp-checkpoint-teaching-design.md` | `bb8d313bafb43dc3e15fe8c22542c80a2d9fcf0f61360c7b50b96d9a60cbf188` |

实际先rg `labs` 中checkpoint/recompute和`torch.utils.checkpoint/use_reentrant/saved_tensors_hooks`等采用符号。命中大量训练状态检查点，与activation checkpoint用途不同；采用符号只找到Lab66的saved_tensors observer，未找到既有activation checkpoint实验。此结论限这次文件/符号搜索，不声称任何可能别名文件都不存在。

全文读Lab32 README，并局部读`check_examples.py`约101–140行中的不等microbatch与更新检查、`training_upgrade.py`383–413行完整更新循环；没有执行它们。Lab32已经验证sum/整次真实目标数的累积、短末批和完整更新后保存，不重做这些。其44,608参数模型/200步CPU结果也不搬进本实验；本次选择更小且在1201—1204已用的Lab28定义。Lab28源在紧前一任务已全文读271行，本轮继承该范围与SHA，不再冒记新全文。

固定PyTorch 2.8 commit仍是`ba56102387ef21a3b04b357e5b183d48f0afefc7`。本轮必要局部回读：

- `.references/training-systems-amp-checkpoint/torch/utils/checkpoint.py`343–501、738–766、777–839、1060–1175、1480–1586：公共接口、early_stop、输入保存、内外层hooks、RNG/context恢复。固定文件SHA `255ec2eccfa184eb3e13ef4791955d1f6f010d8ef1f59e7a8eccb9da26161314`。
- `.references/training-systems-memory/source/torch/autograd/graph.py`239–328：saved_tensors_hooks说明与实现，含“只有最内层hooks生效”和detach包装。固定文件SHA `ee04db40dc182b9e9f225dda52a14bf92ccdbcef8021137cb4409aec3d70d405`。
- `curriculum-training-systems.md`1206和TS-C相关范围。原论文等层链式`k+n/k`费用模型用于课文解释，不变成CPU或GPU峰值预测。

第一次多文件合并输出被截断，随后按文件完整重读六份笔记；一次搜索误带HTML导致输出过长，后续只取确切raw代码段，没有把HTML搜索行算全文。未下载新资料，未运行旧实验或上游函数。

## 3. 固定工作负载

| 项目 | 事前固定条件 |
| --- | --- |
| 旧定义 | `labs/28-transformer-block/decoder.py`，SHA `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`；只导定义，不执行run/main、不改旧源 |
| 软件/设备 | Python3.12，Torch2.8.0+cpu，eager，CPU float64；初始化前默认dtype固定float32，再沿旧构造转float64 |
| 模型 | vocab7/context8/width8/heads2/hidden32/layers2/eps1e-5，非绑定head；1936个参数值、29个参数对象；无Dropout、无BatchNorm |
| 初始化 | seed20261206，线程1、确定性算法；共享同一份独立初值，不做seed筛选 |
| 两行符号序列 | `[0,1,3,4,6]`、`[0,2,3,4,6]`；是既有教学输入，不是新盲测 |
| 输入与目标 | 原行去末项/去首项，CPU long连续clone，均`[2,4]`；8个有效目标，无PAD/ignore位置 |
| 目标 | 旧language_loss的8目标平均交叉熵；不改变标签、分母或可见范围 |
| 优化器 | AdamW lr0.001，betas(0.9,0.95)，eps1e-8，weight_decay0；foreach/fused/amsgrad/capturable均False，无裁剪、scheduler、AMP或累积 |
| checkpoint边界 | 两个Transformer Block合为一个区域；Embedding在区域前，final norm、输出head、loss在区域后 |

包装函数只循环调用原`model.blocks`中的两个模块，不重写Attention/FFN；普通路径也调用同一个包装函数。不要在循环里创建捕获可变`block`的延迟lambda，否则反向可能重算到错误模块。这里一次包住两个Block，避免该歧义。

计算顺序固定为：`boundary_input = model.embed(ids)` → `block_output = region(boundary_input)`或其checkpoint调用 → `logits = model.head(model.final_norm(block_output))` → `loss = language_loss(logits, targets)`。两路都在同一观察时点持有boundary_input、block_output、logits、loss这些命名引用；不会让一边额外留层内Tensor列表。

boundary_input保持原autograd联系，不能detach掉Embedding到Block的梯度。输入ids是整数，本实验不对token编号求导；比较全部29个参数梯度，包括Embedding，足以检查是否意外截断了这条路径。

## 4. 每条路径怎样走完

1. 固定源/配置身份，建立公共初值与初始化后CPU RNG的独立Tensor快照。快照Tensor必须detach+clone，容器递归复制；不能保留会随普通路径更新的浅state_dict。
2. 普通路径沿公共初值开始，optimizer状态为空，train模式、梯度None。checkpoint路径可以在普通路径之后建立，但须load同一初值，核buffer/optimizer初态，最后恢复同一CPU RNG。构造对象消耗的随机数不改变两路起点。
3. 两路都只在**本次原始前向及loss构图**外包一对自有saved_tensors_hooks。checkpoint调用采用下一节固定接口，原forward结束后离开外层hook上下文。
4. 固定观察点F为：loss已产生、外层上下文已退出、尚未backward，也尚未clone logits/loss用于报告。先完成第6节的槽/存储观察，释放观察临时引用；再保存detach+clone的logits/loss数值。之后的证据副本不混入F的指定集合。
5. 本路只调用一次`loss.backward()`。保存所有参数梯度的raw Tensor副本；记录CPU RNG和原模型buffer。checkpoint的内部重算属于这次反向，不另算一次用户目标/optimizer更新，但要单列其实际进入记录。
6. 梯度完整后，只调用一次optimizer.step。保存更新后的模型和optimizer状态，与另一路比较；不再跑更新后loss，不称损失下降或质量改善。最后可清梯度和删除命名引用，清理不是第二次训练。

本设计不读外部pickle、不做中断续训。未来实现可把本次自己生成的初态与两路证据保存为raw Tensor文件，供只读比较；不为序列化另跑模型或设计多代恢复框架。

## 5. PyTorch 2.8接口的精确选择

采用`checkpoint(region, boundary_input, use_reentrant=False, preserve_rng_state=True, determinism_check="default", debug=False)`；boundary_input用位置参数，`context_fn`不传，保持默认两个空上下文。用`set_checkpoint_early_stop(True)`只包原forward的checkpoint调用，退出后再做loss/backward。这里显式固定True而不是依赖可能被其他代码改过的全局值；**不把early_stop作为本版checkpoint的关键字参数**。

- non-reentrant会记录原forward的autograd图，用内部holder管理若干saved tensors；它不是no_grad或截断反传。[公共接口](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L343-L501)
- early_stop在重建够所需张量后可以提前退出region；内部异常由checkpoint接住。函数尾部未必再执行，不能用“进入两次”断言两遍完整前向。开关只需在原forward中有效，本设计不增加False对照。[开关合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L738-L765)
- preserve=True保存CPU及一种推断设备类型的相关RNG；本例只有CPU张量、无运行期随机操作，不会初始化或执行GPU。两路RNG字节仍记录比较，但这种无Dropout结果不证明随机函数在所有设备重放正确。[保存/恢复](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1498-L1569)
- 不使用Python random、NumPy、自建generator、可变running buffer、数据相关控制流、参数原地修改或设备迁移；preserve_rng不负责回滚这些状态。观察日志可以追加纯Python标记，但标记值不能参与tensor计算或选择分支。
- 不启用autocast/compile/selective checkpoint或自定义context_fn。2.8会捕获并恢复所需autocast状态；自定义context_fn返回原forward与重算各自的上下文，不是统一的随机状态回滚器。本例不验证AMP、编译或多设备条件。
- default determinism_check主要核shape/dtype/device及保存结构，不逐值比较结果或梯度。所以仍需下面的两路数值核对，不能用“没有抛错”代替等价证据。

随机性采用不运行的符号反例：固定一次随机mask m时，`f(w,x;m)=m*w*x`对w的导数是m*x。若重建时用m'，可能变成m'*x；m与m'也可能巧合相同，不能说任意随机试验都必然不同。副作用用同样原则解释：buffer或闭包数值变了，就需要重新论证是不是原来的函数。不给这两个符号例另开seed或模型路径。

## 6. 外层保存槽能看见什么

这节不扩成第二套Lab66。只在两路各自的F时点各看一次外层saved packed集合；不做逐算子活跃量追踪、反向峰值、wrapper析构计时或设备分配器统计。

外层pack采用`packed = tensor.detach()`并返回packed，unpack返回同一个packed；不原地修改，不clone保存数据，不改变dtype/device。日志仅持标量元信息和`weakref.ref(packed)`，不持原tensor或packed强引用。真正保持packed活着的是原autograd保存槽。若实现选择容器作返回值，必须说明其持有关系，不悄悄换观察口径。

**遮盖边界：** saved_tensors_hooks只应用最内层一对。checkpoint内部有自己的原forward保存hook和重算hook，故外层无法逐项看到区域内部的holder、重算临时张量或完整反向保存。外层能见到的是在其生效时由autograd保存的Tensor，包括区域外操作以及checkpoint输入保存器交给它的边界/管理tensor。少了外层槽，不等于程序中没有内部对象，更不等于省掉了所有参数或全部激活。[外层hook合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/graph.py#L239-L320)、[checkpoint内层hooks](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1060-L1173)

分开保存下列记录，不能把第1项当第3项：

| 记录 | 定义与限度 |
| --- | --- |
| pack历史槽数/载荷和 | 本次原forward期间外层pack每次登记一槽；载荷为numel×element_size，相加会重复共享存储，不表示F时仍全部活着 |
| 每槽元信息 | 顺序、shape、dtype、device、stride、storage_offset、逻辑载荷、当时storage字节；不保存Tensor值或强引用来帮助观察 |
| F时可达槽及载荷 | 临时解引用还活着的packed弱引用；死亡项明确记dead，只对仍可达项算载荷和 |
| F时去重storage容量 | 在这个同一时点，按(device, storage.data_ptr, storage.nbytes)去重；非空存储只算一次，并记录关联槽号。采样完立刻释放临时引用 |
| 与指定持有对象的别名 | 同时读参数、buffer、输入/目标及boundary_input/block_output/logits/loss的storage身份；只附“也由哪些命名对象持有”，不扩大成全程序内存总账 |

零元素管理tensor保留槽号、shape、0载荷；如storage容量为0，不把不同空对象共同的零地址当共享数据证据，去重字节贡献为0。旧地址不用于判断死亡项，地址也不跨路径或跨时刻当同一分配身份。packed包装对象死亡不证明所有storage别名死亡。

F的去重数仅表示“本观察器仍可访问的外层packed对象所涉及存储”。其中可能有已由model持有的权重/buffer或更大底层存储的view，不全是额外保留激活。报告两路实际差额和代表性别名即可，不把差额称实际释放量，不称RSS、allocated、reserved或GPU峰值。checkpoint重算时的工作空间本次不观察；没有时间测量，也不能用槽数推速度。

观察预期是checkpoint边界会改变外层槽集合，但不预填任何实测数量、字节或比例，也不以“必须小于某比例”作通过条件。若差额不明显，先解释外部引用和观察口径，不增加路径或调整模型追求漂亮结果。

## 7. 调用预算与不超过8类检查

固定预算：两路共**2次用户原forward、2次loss、2次backward、2次optimizer.step，16个有效目标呈现**。没有验证forward、重采样、FD或autograd.grad探针。

另记region与两Block的进入/正常返回事件，分清原forward和backward期间的重算。正常路径region原forward进入一次；checkpoint原forward进入一次，一次backward最多另外进入该region一次。原forward两路合计4个Block调用，重算最多再进入2个Block，故Block进入上限6；early_stop可能使某些尾部返回标记缺失，不能把这些入口数当完整算子工作量、FLOPs或时间。若出现额外进入，先保留并报告，不靠截断记录伪装符合预算。

标记只追加阶段名和整数，不改Tensor数值、不读控制返回值；实现不得通过访问grad_fn的_saved属性主动触发额外unpack/重算。只保留正常backward实际触发的重算日志。

计划检查限8类，每类依据已有一次更新证据，不为检查再跑模型：

1. 源/config/软件身份、共同初态、输入/标签、8目标分母及命名引用范围。
2. 实际attempted/completed、2次更新上限、region/Block的原forward与重算进入/返回记录；记录early_stop，而非预填必须完整执行两遍。
3. 原forward的全部logits和平均loss：CPU float64，`rtol=1e-10, atol=1e-12`；另报告是否bitwise相等，不以它代替容差。
4. 29个参数对象的全部梯度：None身份、shape/dtype、有限性、逐值与相同容差；包括未用Embedding行的零梯度，不能只挑一层或非零项。
5. 一步后全部参数及AdamW状态：同容差；整数/布尔/配置、step计数、buffer精确一致。至少有参数实际变化，但不能由此宣称目标改善。
6. 同一构造后恢复点与反向/更新后的CPU RNG一致、buffer未被区域改变。这个无随机模块案例不覆盖随机mask或多设备。
7. 槽/存储记录结构和F时同点别名去重：历史与可达分开、空槽不误认共享、逻辑载荷与容量分别记；不要求固定比例下降。
8. 全新输出目录、已有原始Tensor/JSON文件可读、来源与成功文件SHA、异常时实际完成量。只检查本次自己的证据，不读外部训练文件。

比较失败不能改容差、输入、seed、精度或多跑一次“确认”。若确有实现错误，先交root审核，保留首次失败及已完成成本，再决定是否需要新版本执行；本设计没有默认重放预算。

## 8. 保存、失败与写作边界

后续实现保持简单：固定配置/来源身份，一份公共初态，两路各一份数值与观察记录，简短检查/执行报告。报告逐阶段记开始/完成：初始化、原forward、F观察、backward、step、保存；原forward/loss/backward/step均有attempted/completed。标记和已完成数组直接进入driver持有的共享记录，不能藏在函数局部直到全成功才一次返回。

例如backward失败时仍应保留已保存的原forward输出、F观察与实际重算标记；step完成后保存失败，不能把“没有最终文件”写成“没有更新”。保留成功文件和异常类型/消息/traceback，不自动重试这次更新。不保证进程强杀、断电或磁盘完全不可写时仍保留全部数组。

数值副本的clone/落盘与观察F有明确先后；不得把为了报告创建的副本偷偷算作模型激活，或在某一路先复制、另一路后复制。设备/软件标识放维护结果，读者正文不写用户机器配置。当前无性能、内存峰值或训练质量结果可用。

1206正文建议沿以下顺序展开：先指出反向需要的中间量；画两Block边界并解释为什么参数不能中途更新；比较两条同目标路径的实际输出/梯度；看外层槽与边界input，但指出内部hooks遮盖；读重算进入/返回日志理解early_stop；再用16层链推边界数+当前段费用，用符号mask和可变状态解释正确性条件。累积沿704/Lab32引用原有效分母，不复制其新一轮实验。

本文件是提交root审阅的具体设计。未创建Lab68、命令入口、源码、训练结果、trace或新冻结工具；后续须获分配后实施。
