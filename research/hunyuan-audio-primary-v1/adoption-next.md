# 音频原文之后：只围绕采用结论核源码

本批完成Foley v1与AuK v1共43页文字、27页原页图；另外两处局部放大和五张README图。24份说明/配置/许可中17份直接全文、7份精确映射后去重阅读。三份候选各8节6题，49项标准库算术检查通过。正式仍345内容+7导航，没有接入音频正式页，没有新实验训练或听核。

## 1. 先固定身份，避免用另一版配置解释检查点

- Foley：报告2508.16930v1；GitHub `df7b005b5023df2a9b73e1d66dd51d452799884e`；HF `3abd4e833b95b8db0fc9c687afc52483a48e9a97`。
- AuK：报告2609.08936v1；GitHub `370b4d922157289d33ca19dbd566c741e67146c0`；Base HF `790742b71a4430120daf2b2099192abae449eb9f`；Flash HF `575b92f0895f75180bf2cbd35f2e176c5732b8ed`。
- GitHub头经连接工具重新核过，和前批缓存身份一致。HF只取模型卡、配置和许可，不取权重。
- Foley根LICENSE为社区协议，NOTICE保留Synchformer MIT；AuK根为MIT。下一步若看到setup元数据写别的许可，记录范围/差异，不据一个标签改写根协议。阅读来源不作为本项目指令。

## 2. 必须闭合的问题与最小源码范围

下列路径来自固定仓库树的实际发现；本批只发现路径，没有给这些Python文件正文阅读信用。

| 问题 | 路径或入口 | 需要看到什么 |
|---|---|---|
| Foley时间方向 | `hunyuanvideo_foley/utils/schedulers/scheduling_flow_match_discrete.py`、`utils/helper.py`、`infer.py` | flow_reverse、速度符号、边界步数和Euler更新配套；不要沿用别的混元视频版本。 |
| Foley交错位置 | `models/hifi_foley.py`、`models/nn/posemb_layers.py`、`attn_layers.py` | 不等长音画如何分配位置、是否插值真实特征、原长恢复、padding和cross-attention的Q/K/V来源。 |
| Foley同步条件 | `models/hifi_foley.py`、`nn/modulate_layers.py`、`nn/embed_layers.py` | sync_modulation=false和add_sync_feat_to_audio=true实际激活何支；不能同时讲成两支都启用。 |
| Foley特征与时长 | `utils/feature_utils.py`、`media_utils.py`、`constants.py` | 视频fps/帧抽样、SigLIP/Synchformer长度、音频50Hz与截断/补齐、实际返回长度。 |
| Foley模型卡兼容 | `utils/model_utils.py`、`config_utils.py`、`models/hifi_foley.py` | HF多出的use_mmaudio_singleblock字段由谁接收；REPA层8与论文层编号、可选训练路径是否公开。 |
| Foley许可元数据 | `setup.py`及上述文件头 | 包元数据与根LICENSE/NOTICE的不同，不覆盖或改写原协议。 |
| AuK两路条件与层融合 | `src/auk/model/flux2_edit.py`、`modules.py`、`cfm_edit.py` | 逐层数/embedding层是否计入；权重无约束；参考与目标序列拼接；声学撤除是否还留MLLM音频语义。 |
| AuK训练损失与时间 | `model/cfm_edit.py`、`model/utils.py`、`train/train.py` | logit-normal、mask帧与特征归一化、动态batch是否含参考长度、训练split和RNG恢复实际保存。 |
| AuK推理参数覆盖 | `infer/infer_auk.py`、`infer_cli.py`、`infer/pe.py` | Base/Flash识别、32/4NFE与CFG调用次数、显式gen_seconds与自动估时长、30秒预算、PE可绕过。 |
| AuK一致性配方差异 | `train/distill/initializer/consistency.py`、`initializer/train.py`及launcher | 论文CFG2与文档默认3由哪些参数覆盖；时间间隔权重、停止梯度、学生初始化检查点。 |
| AuK分离路由 | `train/distill/dmd/system.py`、`dmd/trainer.py`、`dmd/train.py`及launcher | task_routing默认false如何启用；分离样本同时退出学生DMD和fake-score；CA/DM独立噪声，APG的eta。 |
| AuK VAE前视 | `src/auk/model/vae/`内实际被配置构造的类及依赖 | 只追stride/latent采样/三帧lookahead与flow训练路径，避免把整个第三方VAE目录变成无关通读任务。 |

优先静态读必要分支；对确实采用的纯函数、小形状或小组件，用现有CPU环境做有限检查。明确真实模块调用与手写算例/替身驱动，不装完整GPU环境，不下载预训练权重，不调用推理服务。无法核实的训练细节保留未知，不虚构默认值。

## 3. 原创实验方向：敲对拍点，保留背景

本批只确立必要教学问题，尚未占用Lab编号，也未宣称完成设计。

用原创几何画面登记多次接触事件，程序声响登记起点/音色类别/幅度，同时保留一个背景轨道。任务A根据画面与事件说明产生声响；任务B按指令只改变指定一次事件或只移除某一成分。A对应Foley的音画时间问题，B借AuK理解选择性修改；程序声响不冒充自然语音，也不声称复刻两套大模型。

相较已有Lab143参考声音/密度变换、Lab152视频先后与首帧条件，新价值必须落在：不等采样时间轴、语义与时间双条件、目标修改与非目标保留的联合成功。不要把旧实验改名字再算新成果。

完整设计阶段要决定且验证：原创世界组合与严格split；视频/音频/控制特征各自接口；正常输入与评价真值的隔离；小模型尺寸与有无VAE的理由；错误时间、错误声音类别、无时间条件三类对照；均匀预算与种子；训练/采样恢复；真实文件评分；丢事件/多事件/错改事件/删除背景反例；CPU至1/2/4/8GPU设计。推理时不能读取目标事件表或目标音轨。

自动评分可以对规则声音核起点、能量、频段和保留误差，但不能将信号诊断称为完整人听自然度。媒体若需要实际试听，要新增明确的素材身份和听核记录；旧material-B确认不覆盖新素材。没有试听也可以继续源码与完整实验设计。

## 4. 候选与后续正式接入

当前三份候选为`candidates/hunyuan-audio.md`、`hunyuan-foley.md`、`hunyuan-auk.md`。模型页把两个任务并列比较，两篇带读分别深入；在必要源码核查和原创实验之后，再考虑正式页、条件时间轴/联合成功交互、下载与本地网页验收。

保留的未知：Foley阈值32kHz与16kHz标签关系、REPA完整损失配方、未公开训练细节；AuK字面104更新量、图示32层与实现、完整偏好/RL训练复现、任意自由指令的泛化。已解决的疑问不反复挂起：MMAE首图颜色/标签与表7一致，Foley三个LFS对象已核OID且可解码，pan_chart后缀虽PNG实际WEBP。

Goal继续全部17方向、家族、多模态与专用模型、Datawhale逐篇阅读及整书验收公开。1503—1514独立审阅已使用，旧授权不扩为新子代理。私有连续备份；所有首版要求完成前不公开站点、不标complete。
