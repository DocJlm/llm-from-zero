# Lab102 CPU机制审查：混合数据与偏好怎样反传

2026-10-16。上批607b06572a8618ec77236804784f805f7f84dd3c已完成真实处理器编码，本批不重跑36数据或312编码对照。新增training_math.py、check_tiny_model.py、tiny-spec-v1.json、训练采样计划与完整模型协议。正式1606仍未创建，网站230+7不变。

## 先固定规格，再执行本章真实输入

364d36在实现前保存tiny-spec-v1：3,483 B/SHA9be753727bb8cb5a9f4c28828f6acf85e28bc08e15e06affe21450257adafbaa，绑定model-inputs-v3报告和manifest。实际输入为T01-R1、G01-R3、G02-R4，all_assistant目标数6/22/13；偏好仅P01–P04四个train对。没有把P05开发例或P06待复核例用于优化。

先读Lab101已有tiny源码作为实现参考；新程序加载本章保存数组并核身份，不把旧Lab运行结果移作新测。环境/固定Transformers源码SHA与上批编码环境比对，保留来源和输入列表。真实ID作单射映射，109个ID落入256词表；原图patch、grid、三轴位置、labels区间都沿用已核输入。

随机Qwen2-VL共18,088参数，仅merger的LayerNorm和两层MLP共1,600参数可训练，其余冻结，embedding/head仍共享。seed20261016、FP32/eager、CPU单线程，无cache、无自由生成。这不是2B缩量化，也不是预训练小模型；ID重映后不能用其输出推断读图/中文能力。

364b6b启动session77735；67686c终态exit0，22项全部通过。0686a1逐项读取完整22条检查、真实参考分支分数、三种更新后margin及产物。没有重新运行完整矩阵来制造第二份通过结果。

## SFT真实数值和纯文本边界

模型loss5.573570251464844；手工shift后损失和228.51638793945312、分母41，相符。左右padding有效logit最大差1.1920928955078125e−7；solo/batch最大差2.9802322387695312e−8。merger梯度norm0.3385927379131317，冻结参数无grad。

只训练merger时，纯文本T01没有经过视觉分支；实际loss.requires_grad=false。用零值参数依赖建立可反传的零贡献后，全部merger梯度恰0。它的6个有效目标仍属于该混合目标的全局分母41。删掉它后改用35并非同一个目标；想真正学习文本格式，应另选语言层可训练条件。

将三个solo按各自目标数累积，与完整batch梯度最大差7.450580596923828e−9。两个**顺序CPU副本**分别处理纯文本6目标、视觉35目标，各反传2*S_local/41后平均，误差同为7.45e−9；纯文本副本梯度norm0。没有创建进程组或DDP通信。真实DDP的零值依赖应由被包装forward返回，不能只把本地补零动作当已验证分布式实现。

SGD lr0.01、momentum0.9，一步最大参数变化0.0016512174624949694；冻结参数逐值不变。保存step1模型/优化器/RNG/游标后，连续下一步与加载后重放得到同一loss5.572415828704834、梯度差0、参数差0，动量与随机数也逐值相同。保存tiny-step1.pt及sft-actual.npz供复查，文件是本项目随机实验产物，不是上游预训练权重。

## 偏好真的经过参考前向

参考为初始随机模型的冻结副本，与SFT更新分开；state摘要6a547aced2576831f7e65d80ba93b287061c0e6bcde1435256b0422b825d1f97。random-reference.pt为85,184 B/SHA94d4d66f1b1f7b165e853d4e8f0666c0ddc471d07ac15d5527805039113f7fda。八分支真实forward，保存完整logits、逐token logps、labels、IDs和权重；另核log_softmax/gather与负交叉熵和一致。

| 偏好 | chosen/rejected目标数 | chosen/rejected权重和 |
| --- | --- | --- |
| P01 | 6/6 | 14/14 |
| P02 | 5/5 | 9/9 |
| P03 | 9/6 | 9/6 |
| P04 | 7/6 | 7/6 |

P03/04完整回答权重1，未从文本diff伪造修订。参考logp无梯度；策略起点相同，三种评分的初始margin均0、pair loss约log2，但策略梯度并非0：sum/target_mean/weighted_mean梯度norm分别0.598646、0.108783、0.161281。它们优化的是不同归约，不能混叫同一DPO设置。

四pair全局平均与1pair/3pair两个顺序CPU副本加权后的平均梯度相比，最大误差分别约2.98e−8、3.73e−9、1.49e−8。各独立做一次SGD，核更新等式、冻结基座和参考权重不变。P-WEIGHT一步后P01 margin为−1.1920928955078125e−5，另三对为正；没有要求“每pair都改善”来筛掉真实结果，也不将随机分数变化称为事实能力提升。

作者给定[-2,-4]、权重[1,5]另测算术：sum−6、均值−3、加权均值−11/3，梯度[1/6,5/6]。它明确标authored arithmetic，与前段真实随机模型logp分开。零beta、非有限score、带梯度参考、零目标、零权重五种错误均明确拒绝。

## 训练协议与采用来源

REAL_MODEL_PROTOCOL.md写明B0、merger SFT、语言q/v LoRA、all-assistant对照、三种偏好条件、开发选择、test冻结、generation去答案、评分分栏、checkpoint恢复、DDP/FSDP和资源记录。training-plan-v1保存20×8=160次抽取，各训练记录6或7次，每窗实际last目标58–103、all目标74–120。FSDP另将同一多重集合排为四个真实视觉优先pair，避免有的rank跳过视觉子模块collective；该调度只有计划/算术核查，没有FSDP执行。

选读固定Qwen2-VL模型源码1176–1233、1361–1388及474–492，确认视觉仅在pixel_values非None时进入，loss由模型调用shift helper，q/v输出分别由query/KV头数决定。PyTorch2.9官方DDP页面只采用rank平均与no_sync段；FSDP只采用初始化顺序、冻结/共享/forward限制段，不记整页通读。Context7虽然请求v2.9.1，两个返回片段指向main，故不把它们当版本固定证据；最终约束引用2.9官方页面和本地真实检查。

PEFT0.18.0 release/tag只用于定位：GitHub annotated tag abefcce659b892b42271831504b66f3f2340b655解析到77daa8d3b7decf2b40238ab47e2c1bd0f26c7749。0d8693下载四份源码，758978实际选读config249–300、layer125–215/235–265、tuners_utils1644–1690、setup1–105。观察包括target完整名称/后缀匹配、A/B形状、alpha/r、B零初始化及依赖下界；未读整个文件，未安装/执行PEFT。官方版本化LoRA文档一次打开失败，改用固定源码，没有据摘要冒称兼容性通过。

从固定2B配置独立算术：q1536→1536、v1536→256，r8共28层LoRA1,089,536参数；额外FP32权重/梯度/Adam两矩17,432,576字节。SFT-M/L状态下界分别9,244,997,632与8,853,374,976字节，遗漏激活、logits、临时/加载峰值，不能写成某显卡必然可用。

## 下一步与限制

生成准备/评分辅助程序及作者反例仍待实现，应先于1606正式正文整合；不能拿teacher-forced tiny loss替代自由回答。预训练2B、PEFT注入、真实通信、GPU/性能与费用全部未运行；本批新增的是随机CPU模型forward/backward及本地检查点，不再沿用上批“无模型forward”的状态。无Datawhale新增唯一全文、独立审阅、网页修改或浏览器会话。整书Goal active，仍只推送私有备份。
