# 1215：存下权重以后，为什么还不一定能接着训练

2026-09-21。这是教材研究笔记，不是执行教程或新的恢复成绩。采用 PyTorch 2.8 固定提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7`；实际阅读界限见同前缀 reading，身份见 sources。CPU offload/get/set/tied 的说明继承 1211 固定笔记，其原始源码未在本轮重新通读。

## 1. 先分清要恢复到哪一层

假设中文学习助手已做完第 100 次有效更新。文件里有模型权重，足够重新回答问题；但若 Adam 的动量丢失，第 101 步已经不是原计划的优化过程。若动量也齐全、数据却从第一题重读，仍不能说训练从同一个位置接上了。若 world size 改变，即使模型和全局目标一致，rank 上的样本组合、RNG 消耗和浮点加法顺序也可能不同。

建议正文分别使用三个结论：①权重可用于推理；②所定义的逻辑训练状态完整、可以继续该目标；③给定软件/布局/输入/随机性条件下，恢复后的某个有限轨迹与参照相符。第三项必须真做轨迹比较，不能从一次文件往返推出。Lab73 只支持固定状态往返与共享对象检查；Lab67 支持其固定、无新增随机条件的 S3→S5 比较。它们都不是任意分布式任务的恢复证明。

## 2. 哪些状态归应用负责

| 项目 | 保存和恢复时应明确的问题 |
| --- | --- |
| 模型及非参数 buffers | 名称、全局形状、dtype、布局、模型版本；tied 名称对应同一对象的关系先由模型定义建立，再核身份 |
| optimizer | 动量/二阶矩、step、参数组、超参数、FQN 对应；不要只加载模型权重却声称继续原 Adam |
| scheduler | 已经推进到哪次有效更新，step 的调用顺序；不能恢复后无意再推进一次 |
| scaler | 启用时的 scale/growth 等状态、跳过 optimizer 更新的历史如何计数；不用 AMP 时明确不适用，不填伪造状态 |
| RNG | 应用实际使用的 Python/CPU/CUDA/自建 generator 等状态，按 owner 保存；不同 rank 的状态不是一份 rank0 RNG 的复制 |
| 数据 | 数据/词表/预处理版本、样本顺序、epoch、已提交游标、分片方式；prefetch 取出的样本与已经用于更新的样本要区分 |
| 累积窗口 | 若非更新边界，未更新梯度、已处理 microbatch、全局有效目标分母、同步状态都需合同；本轮首选更新边界，不设计半轮新实验 |
| 运行协议 | 有效更新号、保存边界、world size/mesh/group、精度/算法配置、可用产物身份、已完成成本和失败位置 |

`Stateful` 只是让 DCP 调对象的 `state_dict` 和 `load_state_dict`；它不会替应用发现上述全部状态。教程 AppState 仅包装 model 与 optimizer，因此不足以自动保存 scheduler、scaler、RNG、数据游标。默认 load 严格检查的是**请求读取的 key**是否存在；应用根本没有请求的数据游标不会因此被判缺失。[Stateful](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/stateful.py#L7-L39)、[load planner](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/default_planner.py#L453-L498)

推荐定义一个明确的更新边界：本轮 backward/归约完成，是否发生 optimizer 更新已有记录；scheduler/scaler 按应用约定更新；已消费数据位置已提交；不再需要保留的梯度已清理。此时逻辑状态能共同指向同一个更新号，再开始创建快照。这里是本书建议的合同，不是 DCP 自动替应用加上的事务。

从未创建 optimizer 状态的对象取 get_state_dict 也不一定是无副作用观测：1211 已读的 `_init_optim_state` 在特定条件下会临时零学习率 step。因此本研究仅读已有记录，不调用该 API 来“看看内存”。

## 3. 全 rank 参与，不等于只有 rank0 写文件

SPMD 保存要求所用 process_group 的参与者共同调用，提供匹配的逻辑 key。每个 rank 建本地计划；coordinator 汇集/协调全局计划；各 rank 写各自数据；写入结果收集后 coordinator 才 finish 元数据。group-relative coordinator 与全局 rank 不是随便互换的编号。HYBRID_SHARD 只选一个完整 shard group 保存的文档例外，仍要求选中组内成员参与，不能简化成 rank0 独自保存所有分片。[save 合同和流程](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict_saver.py#L76-L182)、[协调实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict_saver.py#L308-L379)

成功保存不等于目录已创建，也不等于看见几个 `.distcp` 文件。采用的本地 FileSystemWriter 收到全部写入结果后，把完整元数据写入 `.metadata.tmp`，按 sync_files 条件同步，再改名为 `.metadata`；StorageWriter 合同把完成元数据放在最后。原教程截图中普通 `ls` 没展示隐藏元数据，不能拿图中八个文件充当完成检查。[writer.finish](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/filesystem.py#L729-L758)

这个局部协议不是本轮已验证的“任意文件系统原子事务”。没有审磁盘断电/远程对象存储一致性；不能仅凭文件存在宣布永远可恢复。当前 2.8 FileSystemWriter 的 `overwrite` 实际默认是 True，不应照附近旧提示文字写成默认禁止覆盖。本书未来例子应使用新的 checkpoint ID 或显式拒覆盖，并保留上一份已确认完成的保存点。[构造默认值](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/filesystem.py#L912-L976)

`_DistWrapper` 会汇集被捕获的 Python 异常并在参与者间传播；这不承诺进程被强杀、通信永久中断时总能顺利返回，也不授权本轮增加故障套件。

## 4. 异步保存有两个完成边界，2.8 没有两份 Future

训练中的参数还会改变，磁盘写入却可能很慢。因此先把要保存的状态复制到不会被后续训练改坏的缓冲区（staging），再让后台保存使用这份状态。需要回答两个问题：原训练状态什么时候可以继续改？保存缓冲区什么时候可以复用或释放？

固定 2.8 `async_save` 返回**一个 `concurrent.futures.Future`**，代表最终 save 返回的 Metadata 或异常，不是后来版本的双 Future 响应对象。采用的默认 THREAD 路径先 stage，再启动后台 save；默认 FileSystemWriter 继承 BlockingAsyncStager，同步复制完成才交给后台。对于这些受支持状态，调用返回后原训练 tensor 可以继续更新，但后台仍在读取 staged 缓冲区，不能提前复用该缓冲区。[async_save](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict_saver.py#L186-L294)、[线程执行器](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/_async_thread_executor.py#L1-L39)

自定义 AsyncStager 若声明 `should_synchronize_after_execute=True`，async_save 在返回之前调 synchronize_staging；若为 False，又真的做了异步 staging，应用必须在原状态被不安全修改前显式完成所需同步。不能因为名字里有 async 就推断复制全已完成，也不能把该属性 False 本身解释成复制尚未完成：默认 BlockingAsyncStager 为 False 正是因为已经阻塞复制完了。[完整 staging 合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/staging.py#L1-L115)

保留 Future，在复用缓存、退出/销毁通信组或声明 checkpoint 成功前，对最后一份保存调用 `future.result()` 并处理异常。`done()` 只说明结束，也可能因失败结束；只等待上一轮而漏掉循环后的最后一轮仍不完整。已读教程的第一段有这个尾部缺口；第二段 pinned 缓存示例还没把 `async_save(...)` 的返回值赋回 checkpoint_future，已有 `if` 因而不限制下一次复用。教材应改正控制流后再写示例，不能把示例原样当通过的实验。[教程第一段](https://github.com/pytorch/tutorials/blob/b5637fab3b5a7a0d5687ca8c865b9045428e03f0/recipes_source/distributed_async_checkpoint_recipe.rst#L126-L139)、[第二段](https://github.com/pytorch/tutorials/blob/b5637fab3b5a7a0d5687ca8c865b9045428e03f0/recipes_source/distributed_async_checkpoint_recipe.rst#L255-L268)

staging 的隔离也要限定数据类型。本轮源码看到普通 Tensor 创建 CPU 目标后复制；`_create_cpu_state_dict` 的零维 DTensor 分支直接返回原对象，递归 helper 对 BytesIO 也直接返回原引用。不能扩写成“任何自定义可变对象都会自动深拷贝并冻结”。本书示例应限制为已明确支持的状态结构；若采用这些特殊对象，需另行确认独立快照合同，本轮不为此执行新故障实验。此处是对源码分支的静态观察，未声称已复现某个污染结果。[CPU 状态创建](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/_state_dict_utils.py#L385-L480)、[递归 BytesIO 分支](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/_state_dict_utils.py#L74-L203)

checkpoint staging 的 CPU 缓冲区、训练 CPUOffloadPolicy、把最终文件放到本地磁盘是三件事。节点 CPU 内存要按该节点的 rank/缓冲区数量求和，不可把 world size 一律当本节点 GPU 数。缓存 pinned 状态可以延长这份 CPU 占用；后台保存也并非自动免费或永不阻塞下一次保存。

## 5. world size 能变，训练语义仍要重新核

load 先有目标模型/目标分片布局/已分配存储，再按元数据为目标块产生读取请求，最后安装到 model/optimizer。DefaultLoadPlanner 对请求 tensor 的全局 shape 与保存元数据作比较，不一致会报错；支持按目标分片读取，不表示可以任意改变词表或网络尺寸。它也不承诺所有 DTensor placements、TP/EP 自定义布局、跨 PyTorch 版本都兼容。[load](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict_loader.py#L53-L245)、[读取计划](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/default_planner.py#L453-L504)

rank 数变了以后应重新固定：全局有效 batch/分母是否仍相同，样本全局顺序怎样再分给 ranks，局部 RNG 采用何种新策略，参数共享/optimizer 名称映射是否保持。可以设计继续同一个目标；不能直接承诺 bitwise 轨迹等于原拓扑。rank 专有 RNG/游标需要应用设计唯一名称或专门表示及恢复映射，不能把所有 rank 同 key、不同普通值交给去重保存后就假定各自值都保留。

教程保存路径是 `app` 包装下的 model/optim，后段非 FSDP 推理例却请求顶层 model；默认名称层级并不会凭空去掉 app。教学若连贯地从前段保存接后段加载，必须保留同一层级或明确转换。本轮没有运行这两段或追入格式转换工具，不把这一静态衔接问题称为实际失败日志。

## 6. 把恢复成本放回资源账

资源选择至少同时写四种量：每设备持有状态/临时集合的字节；参与通信组的逻辑载荷；端到端墙钟秒；设备数乘占用时间得到的设备秒。前两项不是后两项。没有带宽、延迟和重叠证据，不能从字节直接除出实际训练时间；CPU 对象/固定事件账也不是 GPU 峰值。

同一个全局工作量下，增加设备可能缩短墙钟，却增加设备秒。若保存、验证、编译、预热、输入等待都排除在计时之外，就不能把那个区间命名成完整作业成本。失败后已经做过的工作仍计入实际成本；重用已存结果、只补缺的诊断区间可以减少重复，但新采事件必须和历史正常计时分开。

Lab67 是具体例子：首跑完整 30 更新/360 目标后，trace 文件缺失导致最终检查失败；正常计时和中间状态仍在。补采另做 4 更新/48 目标，累计 34/408，另有 0 模型的导出探针。它没有把原 20 次正常计时重做，也没有把失败成本抹掉。Lab72 的跨平台失败部分与成功部分同样分别保留，不把累计步数说成单个模型连续完成的训练轨迹。

TS-H 的新设计只给三个明确假设配置、同一目标/工作量、计量公式与恢复清单；不把 Labs66–74 的不同模型、dtype、计时区间拼成一张实测系统排名。Lab75/76 仍待接收。达到目标质量要回到 1112；正确性比较通过和一次可恢复保存都不能代替质量评估。
