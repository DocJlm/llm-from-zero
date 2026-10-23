# Lab147训练、生成恢复与完整便携流程

2026-10-24，父73e0658c3fe8decdcaabba0548b55864ee987158，上一goal turn为progress，Goal active。当前labs/147-state-budget采用data-v2/bytes147-v2、runtime-source-v2、train/generate/score/recovery各v2。正式323内容+7导航未改；本批实现CPU全流程与必要小检查，完整三seed学习、RL和多GPU按完整设计保留，不能把局部实验等同整书完成。

## 实现范围与批量口径

增加checkpoint、training/train、sampling、generation/generate、scoring/evaluate、resources/estimate、scoring/recovery检查。训练按完整short/trace/auto三元组取样；batch_questions=2为2题6样本，默认32题为96模式样本，DDP设计相应2/4/8卡为16/8/4题和48/24/12样本。损失仍先每样本目标均值、再样本平均；时间尺度、norm等参数使用单独无weight-decay组。

训练checkpoint含模型、两个AdamW参数组及状态、配置/源/运行时/数据/词表身份、完整总计划、步数/问题与样本游标、Python/NumPy/Torch/CUDA RNG和累计验证历史。恢复必须匹配相同预算与设置。当前常数LR3e-4、AdamW(.9,.95)、eps1e-8、weight_decay主组.01、clip1，源码/环境身份固定；CPU只执行FP32，CUDA/bf16入口未在GPU执行。

生成只禁PAD/BOS/USER/ASSISTANT输出角色，没有强制协议、强制正确答案或按答案选模式。auto第一个模式标记是真实输出；split预算只有强制short或第一个结构SHORT可降到32，其他160。保存请求顺序、已完成样本、当前前缀/未消费的最后词元、卷积/SSM/KV、解析器和独立CPU采样RNG。完整模型cache仍batch1/eval/无autocast。显式stop-after边界验收，不承诺任意断电前最后词元自动保存。

## 真实短训练与恢复

最终v2全6与先2再4的完整payload SHA均b1c72da06b8262683770a4552156c9398ede8a97e1af96b5e22f512bf30c7cc4；模型SHA3b1690abfe10441b7fd07422090630a7655e512f66c5477c419ce84dee14bfb6。模型/优化器/全部RNG/计划/游标/验证历史精确，六步metrics同字节。Torch容器SHA不同，不把容器差异误作状态不同。

每步2题6模式样本，累计12题呈现/36样本；只在第3/6步检查前2验证题的6模式样本，验证目标CE5.4024863/5.2417164。不是全验证集学习曲线，也未比较三seed或模型控制的学习能力；最长连续6更新。

v1连续与恢复本已一致，随后补查发现校验允许清空Adam状态、负exp_avg_sq、删除验证历史。checkpoint-boundary-before.json保存三个实际接受观察，旧13运行模块完整保留。v2要求非专家等始终使用参数在step>0拥有状态、方差非负、验证记录不漏已发生检查点；可能从未激活的专家允许未建状态。重跑后v1/v2训练日志和模型同字节/同身份，变化是恢复校验，不伪造训练修复收益。

## 真实生成与独立评分

最终相同160上限、6题×3模式共18请求，1818实际输出词元（short638/trace637/auto543），4407处理位置；0正确、0可解析，12 expected_think_open、6 missing_structural_choice。三模式长度终止3/3/2，其余EOS终止。问题来自同一世界；世界bootstrap虽输出1000次重采样区间，单世界不能建立泛化置信度。

163词元暂停时完成首请求160词元，第二请求生成3词元。暂停+续跑完整生成payload SHA均d172782b798b4b68b26fe7ac1b60eedae2f17d68230ae3ea99208d7715640fbd，samples.json同字节；工作轨迹的request/token-index/prefill/处理位置也精确。时间读数分别保留，不比较它们是否相等。

split预算short32/trace160另实际生成1377词元（184/621/572），仍0/18正确和0/18解析，auto六次均未产生合法选择。当前每轮共享一条采样随机流，预算变化影响后续请求随机消耗，因此不是请求级相同随机数的纯预算因果对照；正式实验若要这种对照，设计要求预先按请求ID独立种子并重新登记源码。旧v1的12词元上限/216输出也保留，它不足以容纳长证书，不能作为trace能力比较。

scoring是标准库独立回放，先校输出身份/长度/模式/实际缓存几何与解析，再用不导入生成器的oracle复算并核冻结答案；坏格式不丢弃。short证书不适用，auto证书分母为实际选trace者，另报非法选择、缺失拒答与已知题误拒答。18个全正确受控夹具不是模型成绩；另测错答案、正确答案假证书、坏auto三种负例及9种元数据/来源拒绝。

## 损坏拒绝与真实读取隔离

29种训练、25种生成变异包括重算payload校验值后的源/运行时/数据/设置/游标、Adam布局/形状/负方差/步数、RNG、缺历史、cache owner/doc/SSM/卷积、解析器与已完成记录变异。全部拒绝。它证明这些显式检查，不把可重算的SHA当不可伪造认证。

实际审计子进程先主动open受保护文件确认拒绝1次，再运行真实train（1更新+验证）和generate（3请求12词元），执行期受保护读取0。训练封锁answers/worlds/public-problems，生成封锁answers/worlds/train/validation；独立evaluate才读取答案。审计依据是执行路径的open事件，不是只检查import字符串，也不是通用恶意代码沙箱。

## 资源、计时和边界

标准库资源核与五模型参数数量/12词元cache19968字节一致，分别列参数/梯度/Adam、SSM、卷积、KV、注意力分数与状态历史形状；峰值内存、优化器标量步数、临时副本等未当精确实测。三状态层缓存16896字节、attention每历史词元256字节的固定配置账不推广成闭源模型几何。

timings.json是真实模型调用和CPU采样分量，计数与处理位置逐项核对；没有包括分词、加载、全部传输/解析/文件写入，不能称端到端TTFT或生产解码吞吐。部分诊断并发运行，耗时不能用作受控速度比较。完整设计另规定token-ready端点、预热、设备同步和重复；本批无GPU、NCCL、模型API或云费用。

## 便携与执行计数

完整CPU流程包lab147-state-budget-v2.zip有106成员（105本地Lab文件+内嵌PACKAGE-MANIFEST），1169808字节，SHA 53d3d6d6bcfad27c78ffb9a9bcd539a1ee3ae91ba8407f68024f2a606828c06c。不含.pt、依赖、虚拟环境、上游模型/权重或凭据；14个本地短检查点有单独SHA清单，包内用同源/数据/计划重建。

包外11命令（10成功+1预期覆盖拒绝），13文件同字节；2步训练完整payload精确。包外真实生成与本地2步模型参考内容相同，仅实际训练容器SHA字段可不同且各自核真实文件；之后独立评分完成。所有样本/参数/RNG实际执行，没有用复制结果代替运行。临时目录留存，未递归清理。

全批包含保留v1、v2、隔离、便携：5301根前向尝试/完成（训练36+生成5265），27次backward和27次分散优化更新，最长连续6；0额外autograd.grad、0GPU/API。构造/校验模型不计为前向，29+25坏checkpoint均在数值前向前拒绝。详细执行清单见execution-summary.json。

## 保留与直接下一

105非张量Lab文件有SHA；旧核心42文件不变，仅README、training-design、SOURCES和requirements更新，四原件保存。NumPy2.3.5早已安装，本次补齐依赖声明，没有安装软件。旧1944缓存/65历史Mamba源、72Lab145/99Lab146/90正式源及九候选锁保持。README/三候选各8节6题，完整设计8节，6严格式/本地链接通过；候选遗留experiment-design.md相对路径在本批被严格检查发现并改指真实Lab设计，旧稿/失败日志保留。

正式323+7不变。下一将models/hunyuan-turbos、models/hunyuan-t1、papers/hunyuan-turbos与labs/state-budget四候选接正式入口、交互、下载和本地验收；这些目标路径尚未创建，不能预计页数。HY2.0原始技术全文、其余混元/多模态/家族/Datawhale和整书公开范围保持。0新增上游阅读信用/下载/代理；旧B试听与旧审阅范围不扩。无browser/preview，持续私有备份，未公开/complete。
