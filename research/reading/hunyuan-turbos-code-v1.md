# TurboS采用Mamba2构造：源码边界与CPU检查

2026-10-24，父9a3aea1725e5389f06c6740d3237b1ad0811694b，Goal active。正式仍323内容+7导航；本批没有创建Lab147或正式页面。三候选、八节完整设计与adoption-contract.md在research/hunyuan-turbos-code-v1。

## 复用先前研究与本批实际阅读

Mamba2 v1的52页全文/原图阅读已在2026-09-20完成，见selective-state-mamba2-primary.md；论文PDF本批重核SHA为6fe16414fa471a5ab150cddcba5840d3a94e347e96992c50c12c1fb8b919479f。selective-state-code-review.md固定v2.2.2、七全文与两部分代码；Lab51早已实现核心递推/矩阵/分块与恢复，明确不含完整卷积/门/norm。此次不计新论文全文，也不把Lab51通过数算成Lab147通过数。

本批固定官方当前提交e9594ce1c732d97440f0332fdc43170a2294dbfa，13网络源（head元数据+12文件），25缓存（再加12文本diff）；逐文件范围见hunyuan-turbos-code-files-v1.jsonl。完整Mamba2类按历史基底+全部差异+当前尾部映射，SSD minimal全文复读，Simple只核完整差异；其余限定接口、参考函数和安装元数据。大型SSD backward、CUDA/Triton核、TP/CP通信、generation采样循环及Mamba3未计读。当前README提到新研究，不自动扩入本轮实现。

## 当前和历史源码不能混写

历史完整块备用卷积使用不存在的dconv属性，本次实触发AttributeError。当前修复为d_conv并改裁剪方向；Simple也增加原seqlen裁剪。当前完整块在d_conv=1时仍产生[:0]空序列，本次CPU形状适配随后拒绝；原GPU环境没有运行，不能把适配器的具体异常栈当GPU栈。

当前完整step备用路径明确只支持ngroups=1；per-channel D形状在该分支不成立，两者本次实拒绝，而且拒绝前已修改卷积缓存。dt_limit只传整段scan，step没有应用；使用(.05,.05)并令dt_bias=2的构造得到step与遵守截断的CPU整段替代之间最大差0.0015991795808076859。这个差是路径合同检查，不是GPU性能或原生GPU前向实测。

cache默认dtype分别继承卷积/投影权重，BF16权重实分配BF16两缓存；显式dtype=FP32会同时改变两者。底层combined接口现有state_dtype，但完整类未透传。InferenceParams.reset保留张量，只重置位置等字段，调用_get_states_from_cache请求batch1仍返回先前batch2；正常全prefill覆盖两部分缓存，因此没有作每次生成必泄漏的泛化结论。Lab147需在任何修改前校验完整身份，并区分卷积与SSM精度。

## CPU执行究竟替代了什么

原函数/类体由AST从固定缓存选取，不加载整个包；Hub mixin为惰性空基类，TP/fused明确不可调用。整段scan替换为原创逐步CPU递推，Triton RMS替换为已读原rms_norm_ref；step在两可选内核都None时运行原Torch备用方法。19种重排、2种重复用显式Torch形状适配，未知模式拒绝。不能将这称为原生mamba-ssm完整CPU运行。

首轮导入发现未装einops；第二轮尝试已有Torch的functorch.einops，却因当前Python3.13不支持first-class dim而导入失败，均在模型计算前。v1/v2日志和源码原件保留，没有为此安装依赖。最终v3采用有界形状适配，原函数数值体不改。日志有一次requires_grad张量转标量的误差记录警告，检查仍通过，未把原日志抹去。

## 已核输出、梯度和缓存

48组SSD：FP64/FP32 × B/C组1/2/4 × 块长1/2/3/6 × 零/非零初态；组先展开为头，T12、batch2、H4/P3/N2。损失含全部输出和末状态，比较X/logA/B/C/初态全部梯度。FP64容差2e-11，FP32为3e-5；总最大输出/状态误差4.76837158e-07，最大输入梯度误差3.7252903e-08。六随机完整块分别检无norm、门后norm、门前norm、部分SSM+MLP、两组BC、per-channel D；参数数586/602/602/524/680/598，所有参数和输入梯度最大误差2.98023224e-08。

四种prefill长度1/2/4/8接单token解码与全step一致；最大输出误差3.5762786865234375e-7，缓存误差4.470348358154297e-8。两个分支复制卷积与SSM后互不污染，并与从头独立计算同后缀对照；没有磁盘缓存或训练恢复检查，后者属于Lab147待实现范围。原pure Torch selective_state_update_ref另外对组1/2/4通过。

简明SSD拒绝中间组不展开、不整除长度和错误初态轴。将log衰减设-inf实现重置时出现72个非有限输出、24个非有限末状态；独立递推仍有限。原因是局部摘要的前缀和相减出现inf-inf，不据此否定递推数学。原创实现将直接处理零衰减或分文档段，padding用恒等转移，不复用这个非法数值路径。

## 执行计数与设计变化

最终v3有108次autograd.grad调用、0优化更新、0语言模型训练。显式入口：minimal52尝试49完成、独立核心49、当前类forward33尝试32完成、独立整块7、原step71尝试69完成、历史forward1拒绝、独立state-update-ref3；另CPU scan替代11。当前类forward中的21次step委派另记，实际step共92尝试90完成，不能把嵌套调用再加成92个语言模型前向。首两轮导入失败没有数值前向。

设计确定隐藏/SSM内宽64（expand1）、H4/P16/N16/G1、卷积4、门后RMS、每头D、FP32 SSM与独立卷积dtype。3层B1两缓存共16896字节，不含注意力KV、权重/激活/分支副本。显式文档清两种状态、padding不变、先校验后产新缓存、统一dt_limit路径。三候选各8节6题，设计/采用清单各8节，6条显示公式与本地链接静态检查通过；首轮链接误把Lab51当独立页，现指向真实910课程，原稿/失败日志留存。

## 保留与直接下一

旧1919缓存、65历史源码、原论文PDF、Lab14572/Lab14699、最新正式90源锁及七候选锁逐项SHA保持。docs/labs无改动。0新论文全文信用、GPU、生成API、依赖安装、模型权重、代理、费用；旧B试听和1503–1514独立审阅不扩范围。无browser/preview启动。

下一直接实现Lab147原创数据/协议/混合模型、核心/完整梯度、文档与padding、缓存拒绝无副作用、训练和生成恢复、答案隔离、独立评分与便携包。随后TurboS/T1正式页与交互下载。HY2.0原始技术全文仍待取得；其他混元、多模态、家族、Datawhale、整书验收公开范围保持。持续私有备份，不公开半成品，不标complete。
