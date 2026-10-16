# Lab106 B：播放、缓冲与打断事件合同 v1

2026-10-16，执行前规格。作者输入为playback-events-inputs-v1.json。当前没有实现或运行结果。先保存规格/输入SHA，再实现playback_events.py与playback_events_probe.py；不得按运行输出回改冻结预期，修订另立版本。A1/A2原件不变。

## 研究问题与边界

同一份有效声音内容已经能逐块生成，为什么仍可能首块迟到、中途断流、缺尾部或在打断后继续播旧话？本实验只回放作者给定的事件和样本区间，不调用模型、编解码器、浏览器、声卡、网络、sleep或真实时钟。不输出虚假语音、听感分数或硬件延迟。

参考Moshi v2与固定推理/服务代码，采用的是生成、对齐、PCM边界和播放器状态必须分开的原则。W3C Web Audio 2021-06-17推荐标准的六个选定时钟/延迟/调度条目已读，具体来源见research/reading/multimodal-speech-generation-playback-primary-v1.md。本实验的20ms输出量子与不可撤回区间是**作者设备模型**，不是浏览器实现承诺；不把规范的stop调用解释成已经发出的声音可被撤回。

## 两份数据，不同用途

每个scenario含config、events、reference和expected。计算模块的simulate入口只接收含config/events的dict；reference与expected留给对照程序，不能用于提前知道总长度、补造缺块或直接产生结果。reference是作者预先设计的内容范围/生产时段，用于核算覆盖和对照，绝非实测日志。

所有时间归一到同一作者时轴，以毫秒表示；request到播放的差才可相减。样本区间为左闭右开[start_sample,end_sample)，采样率固定24000，每毫秒24个样本。generation为0…3的非bool整数，seq为0…31；event_id为非空、全局唯一字符串。每代request恰好一次。不同代的seq都从0计，但(generation,seq)才是完整身份。

config固定sample_rate=24000、quantum_ms=20，即每个设备量子480采样点。horizon_ms是20…2000之间20的整数倍。capacity_samples是480…48000之间480的整数倍；prefill_samples为480的正整数倍且不大于capacity。此处限制服务于有限教学输入，不是任何声卡或网络能力上限。

events不要求输入已排序，执行顺序为(at_ms,优先级,输入下标)。时间为非bool整数，0≤at_ms≤horizon_ms。同一时刻先记上一段设备播放到此刻的量，再处理cancel、request、pcm、close，最后若此刻为20ms边界且小于horizon，决定下一设备量子。输入数组中同一时刻同一种事件保持原序，尤其容量边界不能依赖字典随机顺序。

## 事件与结构校验

- request：generation、at_ms、event_id。代号从0递增；处理新request前上一代须已完成、取消或协议失败。尚活跃时擅自启动新代，则新代记failed_protocol、旧代继续，不隐式取消旧代或悄悄覆盖。
- pcm：generation、seq、start_sample、end_sample、sample_rate、payload_tag及三个时刻model_ready_ms/packet_arrival_ms/at_ms。三个时刻前两者可同时为null，表示没有生产/传输资料；若提供，须request≤model_ready≤packet_arrival≤at。payload_tag是作者内容标记，不冒充音频SHA。
- PCM起终点为非bool整数、0…48000，均为24的倍数，end>start；单块不能超过48000样本。类型、数值范围或单位违反属于结构错误。seq0必须从样本0开始；若相邻seq都已收到，前块end必须等于后块start，不同已接受块不能重叠。这些通过基础类型检查后发现的区间关系错误属于运行协议错误，不靠静默裁切修补。
- close：generation、chunk_count、total_samples。计数为0…32，total为0…48000的24倍数；count=0当且仅当total=0。它表示生产方声明内容边界，不证明接收齐全或已经播完。收到后与已接受seq/样本范围核对；缺失的块仍可迟到，越界或矛盾的再次close记协议错误。同代仍活跃时的相同close记duplicate_close，保留首次close时刻，不计入PCM duplicate_events。
- cancel：generation。处理时将该代标为cancelled并清空其应用队列；在播放的设备量子不撤回。对已经终止的同代再次cancel仅记录无效控制，不把结束状态改回活跃。

CLI的正式主材料先做结构/类型校验，再创建结果目录；B14故意构造的无效副本只调用不写文件的校验入口，不能因此覆盖产物。事件中的重复冲突、相邻区间不一致等运行协议问题则保留在轨迹里，将对应代标为failed_protocol、清应用队列，保留当前已交给设备的量子；不伪装成正常完成。request之前的pcm/close/cancel、未request代、重复request或不递增代号属于无效输入。

## 队列与接收

应用队列存放已接受而尚未交给设备的有效样本，包括乱序块；设备当前量子单独计数，不计入capacity_samples。报告每次接收前后和每次提交后的应用样本数、可连续读取样本数，以及峰值；不能拿总积压冒充连续前缀。

接收顺序如下：

1. 若该代已取消、失败、完成或被后续代替代，丢弃pcm/close并记stale_event；不能复活旧代。过期控制与重复PCM分开计数。
2. 相同(generation,seq)此前已接受且start/end/payload_tag都相同，是duplicate，不再次入队。已播放过的键也保留去重记录。
3. 同键的内容标记或区间不同，记conflicting_duplicate并协议失败。检查冲突先于容量判断。
4. 对新键检查区间合法性。加入后若应用有效样本会超容量，拒绝本次块并记overflow/backpressure_required，保留已有数据。被拒绝的键不进入已接受集合，因此之后可重试。
5. 接受后保存完整键、区间与标记，更新可连续前缀。按seq与样本位置读取，不按网络到达顺序播放。

overflow是作者选择的显式拒收策略，不是无损背压实现。没有重试的缺块仍然失败；不能为了让实验完成而自动补静音或自动重传。payload_tag仅用于本例一致性判断；实际系统的内容校验须用真实数据。

## 设备量子与首播

每个20ms边界最多提交一个量子，在[t,t+20)占用设备。没有预先排入多量子的设备队列；取消后的最坏残留由这一个承诺区间限定。设备段用generation、源样本区间、wall_start和valid_end标记；占用结束为wall_start+20。

尚未首播时，需要从样本0开始的连续可用量达到prefill。若close已经给出完整有限边界且所有块已齐，可以在剩余总内容短于prefill时开始，以免短句永远等不满门槛。

首播之后，每量子取连续前缀最多480个样本。若不足480且无法确认已经到达close声明的最后样本，暂不消费这些零碎样本，本量子无有效输出；保留它们等下一块。若确认为已齐的最后尾部，可以提交不足480个有效样本，剩余位置是device_padding，必须单列，不能增加有效内容时长或监督样本数。

每个有效样本只播放一次。合法内容里即使是自然静音，也仍属于有效样本；本实验没有波形值，无法判定“听见了第一个非静音音节”。所以TTFA命名明确为first_valid_PCM_start−request，不称物理首个可闻声音的实测。

设备在量子中间收到cancel时，记录已经播出的部分、还会继续播出的旧代有效样本，以及清除的应用样本。cancel与量子边界同刻时，控制事件先于下一次提交，旧代不会再得到新量子。新代必须从自己的样本0与独立prefill重新开始。

## 结束与指标

close之外，还须全部seq与[0,total_samples)连续覆盖、全部有效样本实际播完，才是complete。非空代完成时刻为max(close到达时刻,最后有效样本结束时刻)。空代为complete_empty，TTFA/RTF均null。cancelled/failed_protocol/incomplete_at_horizon不混入完成数。

保存实际设备段，不把“已经提交”直接累加为“已经播出”。在任意事件时间切片，已播数量取设备有效区间与已过去时间的交集。首次有效样本开始、最后有效样本结束、设备占用结束、协议完成时刻是四个不同字段。

缺数据期间的原始starvation区间先保留，再按后续证据分类：

- 同代随后恢复有效播放：closed_stall，时长为两段有效内容间的空档。
- 最后没有恢复，但close证明内容已完整播完：terminal_wait，不算内容中间卡顿。
- 取消前未恢复：wait_before_cancel，单列，不改写成完整播放。
- 观察截止仍缺块/缺结束确认：open_starvation，不能按完整样本的卡顿率总结。

首播前的prefill等待、自然静音的有效样本、尾部device_padding均不记作closed_stall。报告零输出场景不能用TTFA=0或RTF=0冒充快响应。

只有reference明确给出同一时轴上的串行生产区间，才算作者compute_RTF=sum(区间长度)/(计划有效样本数/24)。另列producer_wall_RTF=(最后生产结束−request)/内容时长、all_PCM_ready_ratio=(最后PCM就绪−request)/内容时长。最后一个是就绪时段比，不偷换成算力实测。发生缺失/取消时，计划、已接受和已播放分母分别报告，不以较短产出美化速度。

## 十五组核对

B01核P01的时钟/单位与0.25生产比、0.875就绪比；B02—B13依次执行下表P01—P12；B14核24个类型/范围拒绝例；B15核八位置索引向量的重叠裁切/加权。expected中的区间与数字是冻结前手算，不是运行输出。

| 场景 | 作者事件与政策 | 手算预期 |
|---|---|---|
| P01 快生产但到达不匀 | 四块各80ms，PCM在40/240/260/280ms就绪，prefill80，容量320ms | 首播40；内容段[40,120)、[240,480)；closed_stall[120,240)共120；完成480；播放7680样本；峰值应用4800样本 |
| P02 增大预缓冲 | P01原事件，只改prefill160ms | 首播240，连续到560；closed_stall0；完成560；峰值6720样本。不能称更早首音 |
| P03 乱序/重复 | seq1在40、相同副本60、seq0在80、seq2在100 | 首播80，按0/1/2连续到320；重复1；峰值5280，完整5760样本 |
| P04 溢出/显式重试 | 容量80ms，t0同批到两块；seq1在80重试 | 初次seq1拒收1次；首播0且连续到160；重试才使3840样本完整；峰值1920 |
| P05 量子中途打断 | 旧代40起播，110取消并request新代；新块140就绪 | 旧代取消前已播1680、取消后再播240、共1920；清应用1920；旧代最后有效时刻120。新代140—220，TTFA30；旧pcm/close迟到3次丢弃 |
| P06 边界同刻打断 | 旧代40起播，在100边界取消并提交新代块 | 旧代共1440、取消后0；清应用2400。新代100—180、TTFA0；旧close过期1。0仅此有输出算例的作者时差 |
| P07 首播前取消 | request0，cancel60，块与close120迟到 | 无有效输出，TTFA null、残留0、过期2，状态cancelled |
| P08 缺中间块 | seq0在40、seq2在60，close80宣告三块；观察到300 | 只播0于40—120；open_starvation120—300共180；缺seq1；未完成，已播1920/计划5760；峰值3360 |
| P09 不满量子的最后尾块 | 80ms块40到，10ms尾块及close100到 | 首播40，最后10ms在120—130；完成130；有效2160，设备补齐240；设备占用至140，不能称内容100ms |
| P10 空结束 | request0及close0，count/total都0 | complete_empty，无首播、无卡顿、零有效样本；TTFA/RTF null |
| P11 close晚于最后内容 | 一块80ms在40到，close200到 | 内容40—120，完整确认200；120—200归terminal_wait80，closed_stall0 |
| P12 同键冲突 | 乱序seq1在20收到，40同键不同tag；后续0/close迟到 | failed_protocol at40；未首播，清应用1920，过期2；不把两份冲突块选一份拼起来 |

B14的24个拒绝例固定为：根对象非dict；horizon bool；horizon>2000；horizon非20倍数；容量非480倍数；prefill>容量；prefill=0；sample_rate非24000；events非list；重复event_id；未知kind；at_ms bool；负时间；超horizon时间；generation bool；重复request；seq bool；seq负数；负start；end≤start；区间非24倍数；PCM sample_rate不一致；提供的三个时刻逆序；close count0但total>0。每项一次调用、保存异常类型/消息；不是所有协议失败都抛入口异常。

另有两个同组变体，合计12个主场景与2个变体：B08在P07之外检查P07_wait（先播40—120，在缺块等待中于150取消，wait_before_cancel为30ms、残留0；随后块/close各丢弃一次）；B10在P09之外检查P09_short（只有10ms完整短句及close在40到，低于80ms prefill仍应在40—50播出，设备补齐240样本）。它们验证已经开始后的等待截断，以及已知短句解除预缓冲门槛。

B15：参考[0,1,2,3,4,5,6,7]，块区间[0,6)与[4,8)。直接拼接长度10且重复4/5；按归属裁切得原8位置。重叠两处用左权重[.75,.25]与右[.25,.75]，和为1，重建仍为原向量；若两边权重都为1，则重叠值为[8,10]。这些是索引标记算术，不是重叠策略必然改善听感的证明。

## 产物与验收

仅使用标准库与有理数/整数时钟，不读墙钟作模拟输入。对照程序保存输入原字节、逐事件前后队列/状态/原因、每个设备量子的归属和有效/补齐样本、每代指标/覆盖、B01—B15全部观察/预期/失败、24拒绝记录、环境和源/产物SHA。如同A1/A2，完整运行写仓库内尚不存在的新目录，拒绝覆盖或写到外部。

probe必须独立根据冻结手算核对，并检查样本守恒、无跨代拼接、去重/溢出未悄悄增加有效数、容量峰值、样本时间映射。原始starvation与分类结果均保留，不能仅存“passed”。首运行前核research/speech-generation-playback-spec-acceptance-v1.json；runtime结果另存，输入actual_results保持null。
