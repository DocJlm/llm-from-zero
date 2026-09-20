# 1213流水线并行：实际阅读台账

2026-09-21。进行中。root负责本轮原始资料阅读，服务同步fill-drain/1F1B、异步权重版本的区别。TS-G最多两调度×两种假设阶段耗时，尚未设计最终fixture、未执行调度模拟，更没有模型、通信或GPU测试。

## 排重和来源选择

完整读training-systems-course-planning.md；另读curriculum-training-systems的1211–1215与TS-A至H范围。宽搜JSONL首次输出截断仅作定位，后续有界提取language-batch11j、14a、23b-mirrors、29b匹配记录的path/status/read_scope及PP相关knowledge/caveats：这些Datawhale记录已有教学内容阅读，明确没有把外链GPipe/PipeDream/Megatron原论文算已读。没有检出三篇原文的完整台账或同名缓存。Llama参考文献条目/其他流程图不算这三篇论文阅读，不扩去读那些无关原文。

官方arXiv入口核GPipe1811.06965v5（2019-07-25）、PipeDream1806.03377v1（2018-06-08）、后续Megatron2104.04473v5（2021-08-23）。三个PDF已下载、按页提取文本并110dpi渲染；身份见acquisition.json。下载/提取/渲染本身不计已读。pypdf提示旋转文字缺失，Poppler提示Symbol/ArialUnicode字体回退，采用图表需逐页视觉核查。

root先探测项目venv，pypdf不存在；改用现有bundled Python/pypdf与Poppler，没有安装新包。已读PDF技能，仅研究读取，不运行PDF创建/编辑标记。所有缓存放.references，不提交。

## GPipe arXiv v5：11页全部实际读完

PDF539195B，SHA697f257e85667829053707594800447f3a75482226ddb6eb24374905c5af6d44。实际全文逐页TXT与11张PNG均读完，包括图1–3、表1–5、脚注与参考文献。arXiv网页题名是Efficient Training…，该v5 PDF页内题名却是Easy Scaling with Micro-Batch Pipeline Parallelism；记录版本差别，不改写为同一标题字节。

| 物理页 | 实际观察及采用边界 |
|---|---|
| 1 | 摘要、引入和全部页内文字；容量/质量示例不是本书实测，模型可表达为有序层序列的条件需要保留 |
| 2 | 图1两图/caption、同步mini-batch介绍和实验任务；每个mini-batch末累积更新，不能把microbatch当独立step；图中容量与性能相关不构成单因素因果保证 |
| 3 | 图2三图全部标签与更新时点，接口与算法全文；图中后向microbatch顺序与依赖明确。BN训练用microbatch统计，故单有同步更新不保证任意跨batch算子与未切批相同 |
| 4 | 表1所有列、§2.3和§3全文；重计算边界存储与内部重算项不同，bubble分母M+K-1。M≥4K可忽略是作者实验观察，非数学零空泡。表标NVIDIA GPU而对应正文称TPUv2；Transformer首列282.2M与11.7G也不能简单按caption12B/param重构，保留矛盾、不拿该表替代资源估算 |
| 5 | §3续、表2/3全数值与caption、图像任务全文；表2允许为容量调batch，不能说只改K/M控制变量。P100无NVLink实验通信表现有具体设备条件，不能普遍断言PP永不受通信限制 |
| 6 | 表4全部数据、迁移条件、NMT数据与模型全文/脚注；预训练迁移和from-scratch基线来源有差别。T(24,8192,16)在后一个分区句中变为32heads，不替作者猜配置；不采用矛盾参数复现实验 |
| 7 | 图3全部曲线/legend和ΔBLEU轴、深宽对比、训练稳定性、表5与batch段；深度收益和更大batch收益都是该任务结果，不是PP调度本身导致质量提升 |
| 8 | 大batch段、SPMD/旧PipeDream比较、单层容量限制和脚注全文；他方法评价是作者观点，PipeDream权重陈旧与版本合同须再读其原文，不能靠GPipe转述代写 |
| 9 | BN续、结语和参考1–16全文；一致训练表述仍需限定随机性/跨样本运算/数值条件，不写无条件bitwise等价 |
| 10 | 参考17–37全文；没有把链接论文和Lingvo源码计为已读 |
| 11 | 参考38–49全文；确认PDF到此结束，没有把“补充材料”文字误作该PDF附录已经读完 |

原文多次指向补充材料，arXiv PDF没有附在末尾。已打开官方NeurIPS2019入口、点击Paper/Supplemental：主论文为另一10页版本，工具显示p1至p4的一部分，没有全文读该版本；网页摘要出现TensorPipe名称，不把其当代码/API另一个项目展开。Supplemental链接是ZIP，web工具无法解析，改下载官方ZIP只读目录，实际内容阅读待下条记录。正文技术优先绑定明确已读v5，后续补充注明会议版身份。

## GPipe NeurIPS 2019 补充：6页全部实际读完

官方 Supplemental ZIP 251745B，SHA `0db6b4cdf659596517422ccdb76fdb27b039e1f858618413cfb3c256a0ee9a2c`；唯一条目 `supple.pdf` 259303B，SHA `22f4a08d43521f47c0e73374bc640ccaec4a8f863537ea67e8ed91be3a8ce56e`。全部6页TXT与PNG均实际读完，包含代码、图1–3、表1–2、脚注及参考1–16。这不把会议主论文另一个10页版本补算为已读。

| 物理页 | 实际观察及采用边界 |
|---|---|
| 1 | 图像训练、迁移超参数与表1全部行；迁移搜索使用20%训练留出，再独立五次运行，不能把不同训练协议的数字当纯调度效果。说明梯度范数一致性的测试，需要继续核具体断言 |
| 2 | 图1完整代码逐行读；先导入 `layers` 模块后又赋值 `layers=[]`，随后调用 `layers.Conv2DLayer`；定义 `_verify_consistent_training` 却调用 `_verify_timestep_counts`，不能照抄成可运行示例。核心断言是一个梯度范数与0.269997的差在1e-6内，并非逐坐标梯度或更新相同。未执行该上游代码 |
| 3 | 1/2/4/8分区35epoch与基线五次均值/标准差；在1.6个标准差内不等于严格等价检验。图2数据分布全部坐标、NMT Adafactor及warmup、裁剪、验证集选checkpoint和BLEU条件均读；正文的350M与补充375M基线不能混成唯一配置 |
| 4 | 温度采样按语言数据占比的1/T次方重归一化，T=5；64k SPM与字符覆盖。表2固定优化器的大batch比较、表达能力讨论与脚注完整读，不推广为大batch始终更好或大模型无过拟合 |
| 5 | 深宽比较与图3完整读；图横轴是training steps，纵轴training loss，不能把更少步数写成更短墙钟时间。图后文字引用图3右边低资源语言，与本页训练曲线不对应，保留版本交叉引用问题；参考1–8完整读 |
| 6 | 参考9–16全部读完，确认材料结束；引用的深宽理论和Lingvo源码没有因此算作已通读 |

## Megatron 2021 v5：13页全部实际读完

PDF1035739B，SHA `7d78344f7fd322c901ad14046eeeaa9fd798416ad35190ffc6a6ecca0f7f79b0`，arXiv `2104.04473v5`（2021-08-23）。root按1–3、4–6、7–9、10–13四组读每页全部TXT并实际看对应PNG，全部13页完成，含图1–18、表1–2、FLOPs附录与参考1–47。未将原文所引PipeDream-2BW、TeraPipe、DeepSpeed等算为此次已读。

| 物理页 | 实际观察及采用边界 |
|---|---|
| 1 | 摘要/引言/图1与脚注全文；1T表述是完成训练迭代、测得吞吐，不能等同训练到收敛。TP跨节点代价、PP flush由同步更新语义引出，288年单V100数字为文中估算 |
| 2 | 引言余文、贡献与§2.1/2.2；论文目标是保持严格优化器更新语义的PTD组合，三个月为估计训练时间。没有自动搜索整个组合空间，启发式来自指定硬件 |
| 3 | 图2–4全部stage/颜色/microbatch/flush线、默认调度正文；图3的B耗时为F两倍是示意假设。图4上方是带flush的1F1B，不能与PipeDream v1无flush默认调度合并 |
| 4 | bubble全部公式、warmup/1F1B/cooldown与interleaving全文；默认GPipe与同步1F1B理想bubble相同，后者最多保留p个在途microbatch，而GPipe最多m个。论文bubble ratio以理想计算时间为分母，(p−1)/m不等于总时间空闲占比。v分块在均衡假设下bubble缩小v倍、边界通信增加v倍；本文实现要求m为p整数倍，不当所有未来实现硬约束 |
| 5 | 图5/6、全部符号与§3.2/3.3；n=p*t*d，m=B/(b*d)。通信量以元素数bs*h陈述，换字节需精度；近邻PP与每层TP all-reduce频率不同，不能直接拿元素数推秒。图6继续用了相对理想时间的ratio，caption说fraction不改变其分母 |
| 6 | 图7/8、微批大小公式与重计算全文；图7实测算子吞吐与图8估计throughput分开。b′在前页定义B/b、本页式1前改为B/d，课程统一重新定义避免混用。checkpoint数不影响吞吐的原文绝对句只属简化模型，不能覆盖重放调度/内核实际成本 |
| 7 | 图9、通信/计算优化、Selene设备网络与模型参数式2；scatter/gather减少TP副本重复跨节点发送，接收侧NVLink AG补全，仍有本地通信。bs*h/t是每对应rank链路量，不能写成整对stage聚合只传此数。h在数据布局中含head相关约定，不凭四维简写推shape通用实现 |
| 8 | 表1全部配置、式3/4、图10、ZeRO比较与§5.3开头；FLOPs含Transformer重计算，约8TP/(nX)与常用无重算6ND口径不同。34/84天是估算，1T450Btoken是假设；表1弱扩展随模型/batch/GPU一起变，不当固定模型线性加速 |
| 9 | 表2全部行与星注、图11–13全部曲线及文本；ZeRO对照不含TP，530B星行改GPU和global batch，不能说完全同条件。interleaved配合scatter/gather，小batch收益与大batch通信代价并存；图11用模型随PP增大，是弱扩展 |
| 10 | 图14–16与§5.4/5.5全部；容量允许时DP/PP/TP取舍和微批最佳值取决于模型与设备。正文将TP通信称all-to-all但所示算法是all-reduce，不据此教学为专家all-to-all原语；GPT3大规模配置是转述，未另读其训练证据 |
| 11 | 图17/18、重算/通信/融合/网络/保存实测及相关工作开头；重算小batch更慢却允许大batch提高吞吐，两对照条件不同。892GB/s/12.9TB/s为集群effective bisection，不是单链路标称带宽。13.8TBcheckpoint与1TB/s加载不能说明普通文件系统速度 |
| 12 | 相关工作、讨论、致谢及全部FLOPs附录；每层前向24Bsh²+4Bs²h，F+B+一次F重算乘4，logit层仅F+B为6BshV；不是所有模块都加一次重算。52% vs36%同时改变硬件/系统/配置，不能当纯调度消融 |
| 13 | 参考1–47所有条目、题名与入口均读；PDF到此结束，无遗漏附录。不追所有引用为本次任务 |

## PyTorch 2.8现代调度：采用源码范围

固定commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`，获取 `torch/distributed/pipelining/schedules.py` 与 `stage.py` 原字节；不导入/运行。官方2.8文档只浏览工具已展开的介绍、静态shape、stage和拆分例子部分，不记整页已读；文档此版说明API仍为alpha，不把今日latest行为倒灌进固定源码。

| 原件 | root实际读取范围 | 采用边界 |
|---|---|---|
| schedules.py | 190–365、445–871 | 前段含无关format尾部，只完整采用_PipelineSchedule构造、loss/check_inputs；PipelineScheduleSingle完整构造/step/IR说明；forward-only也读但不采用；ScheduleGPipe完整类601–723；Schedule1F1B的_step_microbatches730–868完整，后续IR未读。其余并行/交错/零气泡调度均未读 |
| stage.py | 503–587、663–850 | clear_runtime_states、recv映射、forward no_sync、scale_grads完整；forward_one_chunk 676–742与backward_one_chunk744–848完整。663开始为前函数尾部，不称完整backward_maybe_with_nosync；DDP/FSDP组合回调和底层通信未审读 |

本版本GPipe的前向、后向microbatch都按编号升序，不同论文时序图可以采用其它合法后向顺序；教材/模拟会明确选择，不能仅凭GPipe名称混图。1F1B源码warmup为min(M,P-stage)，接着1B1F，再排剩余B；这与warmup P-stage-1后先F再B的计算顺序描述可对应，计数名称不能截句相比。发送/接收融合与wait仍有额外约束，教学模拟只覆盖计算依赖，不假装完整通信时间线。

PipelineScheduleSingle此版要求M≥P。schedule.step清理runtime状态、拆输入、执行所有microbatch并返回输出；它不调用optimizer.step，训练者仍要管理参数梯度清零和更新。stage.clear_runtime_states清除接收叶子梯度不能代替optimizer.zero_grad。默认scale_grads=True，在所有后向后把参数梯度除M；microbatch loss为mean时只有等权对象/正确分母才得到期望目标。若每批loss已按全局有效token归一化，应防止又除M；DP是否平均继续按1210全局目标核算。

forward把输出和输入按microbatch存fwd_cache；backward开始pop条目后仍由局部变量/autograd持有，不能说pop瞬间设备显存就释放。last_backward标识DP同步边界，不代表优化器更新。last stage还保留输出供合并，非view输出尝试detach，进一步说明“一个在途激活槽”只是教学寿命抽象而非全部真实存储。

## 当前边界

PipeDream v1由指定代理单独逐页读完，完整记录在 `training-systems-pipeline-pipedream-reading.md`；root已完整接收该20905B笔记，不代记原文亲读。四份原件（GPipe v5、会议补充、PipeDream v1、Megatron2021 v5）的实际正文记录已经分别明确。没有读取Lingvo、Megatron pipeline schedules或原文外链全部代码；PyTorch只读上表范围。当前0模型/数值机制/调度仿真/通信执行，实验设计另行限定。
