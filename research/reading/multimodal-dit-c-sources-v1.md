# Lab110 C：作者模型、VAE与评测依赖的实际核查

2026-10-18。父提交3805628589ef48fe06d0c104e7bae70429d0811c，02583d核工作区洁净。上一轮完成B并私有推送，分类progress。本记录服务C复现设计，不把来源获取、HEAD响应或源码片段阅读称为模型复现。

## 固定身份与可得性

DiT仍采用已全文读过的[ed81ce2作者版本](https://github.com/facebookresearch/DiT/tree/ed81ce2229091fd4ecc9a223645f95cf379d582b)。31c607重读environment/download/README，0622a1重读sample_ddp，57f655回看sample.py的八类及grid保存；不增加这些文件的首次通读数。environment没有锁timm/diffusers等实际依赖，不能推出唯一历史环境。

5c2ead启动获取，session94705由ef18a1确认退出0；该会话已结束。DiT两个作者.pt入口HEAD均200，256为2700611775B、512为2704152777B，ETag分别是带322/323后缀的multipart标识；没有可据此推断的发布SHA256。没有读取任何权重正文。

两种VAE均固定Hugging Face revision：EMA `f04b2c4b98319346dad8c65879f680b1997b204a`，MSE `31f26fdeee1355a5c34592e401dd41e45d25a493`。config两份相同，4潜通道、四组通道128/256/512/512、每组两层、GN32、sample_size256；这些配置不是一份运行环境lock。metadata给出bin/safetensors的LFS SHA与大小；HEAD的Xet ETag与LFS SHA不同，必须分字段保存，不能用ETag代替文件SHA。

原始bin各334707217B，EMA发布SHA `7c98ebcd7ca5cb69d47b2ae287feba0695689fbf2c8fead2fab05fd3e0c28303`，MSE为`1b4889b6b1d4ce7ae320a02dedaeff1780ad77d415ea0d744b476155c6377ddc`。这些是发布元数据，下载后计算值仍未知。safetensors各334643276B，身份也保留在manifest，不未经逐张量比对就声称两容器字节或数值相同。

评测器固定[guided-diffusion 22e0df8](https://github.com/openai/guided-diffusion/tree/22e0df8183507e13a7813f8d38d51b072ca1e67c/evaluations)，不是浮动main。34997b核作者引用的256/512参考NPZ与Inception图三项HEAD200，分别2037122530B、857466338B、95673916B；仅响应头，正文0字节、实际SHA与内部数组schema未知。README说参考批含全数据统计与部分真实图，但不能仅凭HEAD确定每个文件实际图数/分辨率。主复现运行门槛需检查四项统计、实际arr_0和特征维度，不能悄悄把缺失全量统计改成只用参考子集重算。

## 实际新增阅读

采用diffusers [v0.35.2 / b712696](https://github.com/huggingface/diffusers/tree/b71269675ec1b85193107a691dd35c308e46f0a5)。这是本实验选定依赖版本，不称为作者2023历史版本，也不称为当前最新版。下面仅给真实读取范围；完整缓存不等于整库已读。逐文件SHA与范围在同名ledger。

| 文件与范围 | 实际观察 |
| --- | --- |
| guided-diffusion/evaluations/README.md全文72行、requirements全文4行（0622a1） | 参考/生成NPZ角色不同，原入口自动取Inception图；requirements只有宽松下限，不能直接作环境lock。 |
| evaluator.py全文653行（b9b629/1ce443/949724） | feature图输入NHWC[0,255]；pool_3和mixed_6/conv前7通道分别用于FID/sFID。生成统计用mean/np.cov；若NPZ含mu会信任现有四项统计，故生成归档必须拒绝偷偷附带过期统计。IS按5000块平均；PR默认k3，无百分位裁剪，平方距离先尝试FP16，非有限才退FP32；不能替换成另一个同名指标而不改协议。 |
| evaluator.py的兼容与资源边界 | 两处np.bool在现代NumPy不再可用；原SciPy sqrtm(disp=False)也要锁版本。PR的distance_batch默认10000×N，即使列分块也占整行缓存，不能把10000²一次距离块当全部峰值。NPZ流式路径只处理兼容NPY头/非Fortran/非object，其他情况可能整数组入内存。 |
| AutoencoderKL代码1—329行（43b474/7709fd） | decode直接post_quant_conv→decoder，既不自动除scaling_factor，也不自动tanh/clip；force_upcast是配置，不应把文档措辞当任意直接decode自动升精度的证据。slicing/tiling默认关闭，sample_size只影响tile门槛。 |
| vae.py 181—317（43b474） | Decoder中间块、四个up块（layers_per_block+1）、GN/SiLU/Conv输出，没有tanh。潜32²/64²经三次2倍上采样才得到256²/512²。 |
| unet_2d_blocks.py 494—507、589—750、2575—2647（7709fd） | 选定UpDecoder分支、普通mid与up块；中间attention为单头、GN、residual，up块三残差再nearest+Conv；没有采用文本条件或其他UNet分支。 |
| attention_processor.py 300—307、657—705、1101—1170（7709fd/2f4a1a） | Torch2默认可选SDPA；显式AttnProcessor走baddbmm→softmax→bmm，softmax可升FP32。选择哪条路径必须记录，不能把“FP32”当成所有注意力算子相同。 |
| resnet.py 189—373、upsampling.py 76—192（57f655） | 采用GN/SiLU/两卷积残差和nearest2+Conv；decoder不传temb，默认无dropout效果。BF16特殊兼容路径与当前FP32参考分开。 |
| modeling_utils.py 809—881、935—990、1247—1275、1330—1352、1819—1876（2f4a1a/7709fd） | local_files_only、dtype、容器选择、加载诊断与旧attention query/key/value/proj_attn→to_q/to_k/to_v/to_out.0改名；只读这些范围，没有审计完整下载、meta加载或分片实现。 |
| AutoencoderKL文档58行（2f4a1a） | 区分本地diffusers目录加载与原始单文件入口；这里的论文摘要不是该VAE论文正文阅读。 |
| 软件许可 | OpenAI MIT21行（2f4a1a）、diffusers Apache2全文201行（57f655）实际读，保留原文；不把软件许可自动套到参考图集。DiT CC BY-NC4旧已读许可仅复用身份。 |

VAE EMA模型卡83行文字在1238a5全文读，两张config也完整读。MSE卡通过同块完整差异映射确认只替换两处仓库名/空格，其余文字与EMA卡一致，记去重文字阅读，不另造独立教学观察。卡中说仅decoder微调、两种版本都使用EMA权重；MSE名称不是“没有EMA”。六幅模型卡重建图没有获取/查看，不计像素阅读。页面自动生成的DiffusionPipeline示例不是采用的AutoencoderKL调用合同。

Context7检索返回AutoencoderRAE及其他模型片段，并不能证明AutoencoderKL是否自动缩放；实际结论采用固定源码。PyPI四份JSON仅机器解析元数据，1bf887检查Python约束、直接依赖和候选Linux cp310 wheel名/大小/发布SHA；没有下载或安装wheel，也没有解决全部传递依赖。评测环境候选Python3.10/TF-CPU2.12.0/NumPy1.23.5/SciPy1.10.1须与生成环境分开，尚未验证可执行性。

## 八类映射发现与边界

作者sample.py八类是207/360/387/974/88/979/417/279。903505最初把无外层花括号的旧标签片段直接literal_eval，解析失败；c6385d明确包裹花括号后成功。未修改源，也不把失败当读取完成。

旧LDM的index_synset对360和417给出与同仓库文本标签不相称的WNID。985e88获取[Keras固定源码](https://github.com/keras-team/keras/blob/15fdc4ed5f28722ef49c757f71c83dd387e70e7c/keras/src/applications/imagenet_utils.py)所用公开class-index，核其发布MD5；060589只读12—16、133—151行加载合同。八条实际核对中360采用n02444819/otter，417采用n02782093/balloon，其余六条一致。详见`multimodal-imagenet-classmap-errata-v1.md`；旧LDM原始表保持未改，当前未全审所有1000条，也未读取图片/devkit。

Lab109原选25/187/448/992四条在060589另核与Keras一致，因此这两个新发现不推翻其四类映射核查。原完整数据集运行门槛仍未通过；全1000类目录映射必须独立核验，不能以“四类正确”推断其余都正确。

## 当前边界

这批新增的是实际来源阅读与资产可得性证据，权重/参考数据/Inception正文均未下载，没有模型加载、采样、FID或GPU运行。所有来源快照留`.references/`且不提交；metadata保留当时状态，不覆盖为“已运行”。无新Datawhale或论文通读信用。C完整配置/作业/运行门槛和D资源仍须按这些发现闭合，B419作业、材料与前七节候选保持。
