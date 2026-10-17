# Lab107 D资料采用与设计接收范围

2026-10-17，父提交1658371d45567d544e1758a1c255b288346425a9；9887f4确认工作区洁净。上一轮C3首轮与第5节作者审校是实际进展，本批不重跑。Memory registry精确关键词无命中，不据记忆补项目状态。

## 资料与实际阅读

5a2253采集四件小型官方资料，共805761B，保存在忽略的.references/multimodal-video/d-resources-v1，身份见multimodal-video-d-resources-v1.json。下载完整HTML/源文件只计采集；manifest的not_read保持原状态，下列才是实际选读范围。

| 资料 | 实际阅读位置与证据 | 采用观察及边界 |
|---|---|---|
| PyTorch2.9 DDP文档 | web turn780view0的71—74、117—124、298—315；后续turn781view0定点。大输出有中段截断，不称全文 | DDP同步梯度、不替用户切输入，默认梯度平均；no_sync要含forward；用于作者全窗有效数推导，不执行通信 |
| PyTorch2.9 fully_shard文档 | turn781view1的77—103完整用户合同 | 参数临时all-gather、分片状态、先子层后根、优化器在分片后创建、完整module调用触发hook；未审计所有FSDP实现或DCP恢复代码 |
| Transformers4.57.3 Qwen3-VL文档 | turn781view2的293—329、375—399采用字段 | num_frames/fps互斥、视频形状/metadata、cache位置与可见位置；仍以固定实际源码和C2证据约束操作，不把文档全部示例当已验证 |
| 固定loss_utils.py | 7573ff读25—75，技术采用28—68两完整函数，共41行 | fixed_cross_entropy无num_items时mean；ForCausalLMLoss上转float32，pad后移一位；D外部sum不再次传移位labels |
| 固定modeling_qwen3_vl.py | d12778读1245—1382，其中1271—1373完整条件头/forward；9d6610读389—473，涵盖Q/V投影与text attention，MLP末尾 | forward的loss调用未传全窗有效数；Q输出16×128、V输出8×128；只据实际配置推导低秩尺寸，不假定Trainer自动处理所有跨卡分母 |
| 固定2B模型卡/配置/metadata | 542cf3读完整config；5f2747重新读模型卡全文及视频配置；7c53a1读generation、d12778读safetensors元数据 | 权重4255140312B/指定LFS SHA为上游声明，未本地下载校验；历史“4.57.0未发布”不当当前结论，宣传图未查看 |
| 既有VideoMAE代码 | 42ee5a复读pretrain178—278、finetune173—267，均在原阅读范围 | pretrain保持16帧结构，分类采用同encoder+均值+新头，避免norm/fc_norm迁移含混；不新增全文计数 |

Qwen源码相对原1—338/564—1244范围新增389—473、1245—1382共223行阅读，仍非完整文件；prepare_inputs_for_generation只看到开头，不据此宣称完整生成适配已审阅。loss_utils只有41行技术采用，不称整个损失模块已读。没有新增论文/Datawhale全文，Qwen报告仍20/42页已读、22页未读。

## D方案与材料

31e319只执行标准库设计生成器，产生d-materials-v1.json与d-plan-v1.json。120来源组按80/20/20划分；480短源含16帧声明状态，720平衡观察视图含实际选择索引与独立可见性标签，6长源给出完整嵌入关系。没有生成新RGB、视频、权重或模型答案，所有实际SHA/产物槽为空、作业not_started。

D01—D12共114作业，单位分别是预检、请求、批调用和训练作业。TimeSformer从零、VideoMAE预训练/迁移/随机对照、Qwen完整推理/低秩微调，均有固定模型配置、材料、分母、优化器、更新数、选择规则与产物要求。CPU/GPU1/2/4保留不同路线；DDP与FSDP2、批量与独立副本不混用。完整适配、真实前向/训练/恢复仍为未来执行，不把方案写成已跑通程序。

0ecf5a审校修正D06反事实说明：倒放使部分源的卡片首次入框与灯首次亮出现在同一帧，不能全部写成“之后”；32源重算为B27/C5。此修订发生在任何D模型/媒体执行之前，材料原事件表未改。另明确冻结基础参数不能no_grad整个语言前向，以及D11用逐帧释放RGB模拟在线可见性，不外推真实摄像机/压缩解码延迟。

46ed86首次设计检查25组通过，保存video-d-plan-validation-v1.json。检查480源时间/状态、720观察标签与来源组、两相位三类分布、反事实27/5、长源范围、114作业依赖/单位、训练全局batch和更新数、低秩1605632参数/112矩阵、权重元数据、KV条件预算及VideoMAE掩码/目标数。它只检查声明材料及算术，没有验证未来像素渲染、模型精度、显存、训练收敛、DDP或FSDP。

## 第8节与六练习

独立候选multimodal-video-experiments-candidate-v1.md包括8.1—8.12，以及六题完整可展开解答：精确采样/覆盖，音画共同时钟，视频位置/缓存预算，掩码目标/方差，评测分母/时间区间，跨rank累积/恢复。正文解释核心计算，不用D方案链接替代教学；暂未与前七节合并。

练习输入exercise-inputs-v1.json在计算前落盘，9c14fb先打印SHAade28bc60e42e2728e7a369653eba6728d3c213bc428ede2a5727417cac9f921，再执行标准库核对；六题全部通过。E01只核旧A11项身份并读取既有结果，不重跑timeline处理器；E02—E06用Fraction与作者条件计算，不导入模型/优化器。actual_results=null原件保持，实际算术结果另存video-exercise-arithmetic-v1.json。

静态/作者阅读、原结果保护与私有提交接收另见本批acceptance。第6/7/8都仍是独立候选，主候选前五节保持；六练习不是全章验收。下一步整合八节、完整语义审校、交互与正式1611，之后继续原整书范围。无新子代理、无云GPU费用、无站点公开，Goal active。


## 作者复读与最终设计检查

D_SPEC正文由e63a60、834acd、64dbb2按全部行段读完；第8节/六题由e8bd06、3ebb28全文读完。1b26b8纠正VideoMAE验证原片数为80（20组×4），并明确圆形灯像素中心判定及原片预训练的source_id排序。d-materials/d-plan原始登记不变，首次25项receipt保留，不把它当修订后正文身份。

增加原片分组计数/几何边界后，df5ecf首次v2调用在参数校验阶段因局部re变量遮蔽正则模块而exit1，未开始材料核算或写v2。失败源码和原错误完整保存video-d-plan-validator-failure-v1.json；只改正则模块别名后，4a04f5终态exit0，最终v2共27项通过并绑定最终D_SPEC与核对器身份。不是媒体/训练或依赖故障，不修改材料/预期迎合结果。

daae11第8节严格静态首次通过：12主小节、6完整折叠答案、51公式9显示、2表、1代码围栏、4来源，零warning；候选24520B/SHA3cc434a9b9ac04a6c8b3325b26d557840fc58d634be1850028a4db61f490bb7e。未做网页或全章验收。D完整实验设计属于本书交付，114个完整模型作业不属于默认全部实跑要求；后续制作继续整合与验证书稿，不因没有云GPU而停下。


最终补充：fca3d2明确slot状态限定、einops/timm依赖固定和FSDP的mesh/reshard/dtype/offload政策，设计v3仍27项通过；v1/v2保留。8.9另解释进程rank与矩阵秩不是同一概念，9bd3ab静态v2通过，当前候选24723B/SHA01237214a3ae0147a7404d18ee9e820854e04ee208085439aeda380a654ac9cd。六题与其算术输入/结果未改，不重复运行；设计原JSON也保持31e319生成身份。以上修订均为发布前作者审校，非独立代理审查。
