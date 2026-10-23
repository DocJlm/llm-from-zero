# Hy3训练与服务采用边界：直接进入Lab148实现

2026-10-24，父9b22f0ee228f4edae9f57e93523a895a0d442840，Goal active。上一轮完成采用骨干/分词合同及私有推送，本轮为实质进展。补齐当前候选需要的训练指南/补丁、RL批量与损失单位、工具消息往返采用路径；更新两候选和完整Lab148设计。正式仍327内容+7导航，Lab148尚无实现或训练结果，docs/labs不变。

## 实际阅读

24条逐文件范围见hunyuan-hy3-integration-files-v1.jsonl。新增完整通读preview训练中文/英文、正式微调英文、RL英文四指南；中文正式微调/RL已经在前批读过。中英与preview/formal差异映射保留，不给重复论文或Datawhale阅读信用。两大训练补丁、LLaMA-Factory入口、固定RL脚本和小型tool ID工具全文；verl模型/执行器、损失、vLLM消息预处理及拒绝采样按采用函数/范围读。转换工具只读开头155/110行，未采用其完整转换/磁盘I/O流程，也没有把剩余框架全部列作前置任务。

verl固定220e9039902c6db56860e2afd659803dc34ec005，vLLM继承1a1540480dd202a14067cac3eb5c2449f6fd38ef，Hy3继承b20268970234437e73665fdce202e574eda598f5。25条取得记录中24成功，旧megatron_actor.py路径404保留；随后按固定tree定位engine_workers/BaseEngine/Megatron引擎。新缓存24文件全为原始源码/树，未下载权重、数据集或依赖。Context7返回通用main文档仅用于定位，关键口径用固定源码核实。

## 改变解释的证据

固定RL示例配置128提示、每题16采样、mini128；ray trainer创建UID后重复提示，并在_update_actor将mini乘n，得到2048轨迹mini。actor默认epoch1；worker按DP切分mini，BaseEngine每mini一次optimizer_step。故示例计划每轮一次actor更新，不能把128直接理解为128回答或将microbatch数当更新数。这是静态路径+纯函数检查，不是128H20运行。PP/CP/EP也不能不分进程组简单相乘。

例子std归一化关闭，但实际loss_agg_mode为seq-mean-token-mean；固定DrGRPO文档要求另一种固定常数归一化等设置。关闭一个std开关不等于整个DrGRPO目标。组优势函数使用样本std，singleton采用mean0/std1；空有效序列的聚合分母会非有限，需要调用者明确拒绝。IcePop双界0.5_4.0置零区间外值，单上界4执行clamp；权重detach。本轮没有核指标函数正确性。

vLLM消息预处理将合法对象JSON字符串解析为对象，坏JSON/非对象回退空对象并告警，坏call条目/type拒绝，空tool_calls移除。所读同步/异步路径按输入顺序累积conversation，tool_call_id复制但未重排；Hy3两模板不序列化响应ID。实际同输入实验交换ID而不交换内容，渲染文本SHA不变；交换顺序则保留输入顺序。这只覆盖选定预处理+真实tokenizer，不是HTTP服务、全部客户端或关联安全性审计。

两训练补丁机制不同：LLaMA-Factory手工融合专家、重命名及补载buffer；ms-swift依赖所称5.8.1转换机制。前者小模板仍预览标记，后者只将EOS动态化但BOS/user/assistant仍预览拼写。未运行完整第三方框架，不宣称其所有版本都失败；补丁注释7GB内存也不能取代包含pending/fused/model/optimizer的峰值测量。原指南默认慢思考、路径train与finetune、宽泛bias警告等差异保留。

采用的vLLM随机拒绝函数与kernel显示标准路径p/q接受、首拒停止、全接受加bonus；draft_probs缺省对应确定性onehot草稿，不能当任意未知q。恢复kernel取正部差；GPU、FLy/synthetic分支和完整调度KV生命周期没有执行或全审，本书不以此宣称服务加速/分布质量。

## 有限CPU检查

contracts-v2：62项、24次autograd求导，0神经模型加载/前向、0优化更新。抽取8个固定纯函数，去注册decorator/延后annotation，原计算体不改；配置/异常容器为本批适配，IS metrics回调为空，DP仅单CPU进程分片平均。实际已有Torch2.9.1+cpu、Transformers4.57.3、tokenizers0.22.1，无安装。

检查包含交错组优势/单例、四种loss聚合×DP1/2/4及独立梯度、零分母反例、IcePop与TIS边界/错误阈值、正负优势非对称与dualclip、工具规范化/拒绝/空调用及两个真实模板的ID/顺序对照。不是完整PPO、Megatron或vLLM运行，没有新的学习质量或性能结果。

v1检查脚本缺一个字典闭括号，在任何导入/CPU运行前SyntaxError；原脚本保存check-contracts.failed-v1.py，日志/status保留，v2修复后通过。另一次PowerShell内嵌Python引号解析失败、未写文件，改为prepare-checks.py；宽输出有截断处按采用范围补读，没有把grep命中或下载算通读。

## 设计与接续

候选补入batch单位、实际归一化、IcePop和工具规范化；设计明确题数/模式样本/microbatch/参数更新不同字段，不等长目标梯度对照、坏参数显式状态与ID关联。两候选各8节6题、设计8节，7公式严格KaTeX、12本地链接通过。

2248旧缓存、65历史Mamba源、Lab145/146/147的72/99/105文件、14本地张量、十二旧候选锁及136最新正式源不变，新八文件候选锁。无GPU/上游权重/依赖/生成API/新代理/费用/browser/preview。旧B音频与旧1503–1514审阅授权不扩用。

当前采用证据足以支撑这些候选和原创设计，直接下一落实Lab148的512世界/独立解释器/字节协议、四主层单MTP及恢复/独立评分/包外验收，再正式集成。未审的GPU内核、完整框架和未采用转换流程不扩大成前置产品审计；正文若增加新结论，再核对应证据。HY2缺口、Hy4、混元多模态、其余家族/Datawhale/整书验收和公开范围保持。持续私有备份，Goal active，未公开或complete。
