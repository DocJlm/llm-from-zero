# 1613：训练入口、数据与更新时钟

日期2026-10-18。父624517aed492adf04440f3de50b8be0de7ca1796，e01d9f核洁净且HEAD=origin/main；上一轮第五节是progress。保持整书原目标，推进第六节和后续Lab109运行设计。旧论文/机制检查不重读重跑来增加信用。

## 当前实际阅读

| 缓存路径（相对multimodal-latent-image） | 实际范围 | 具体观察 |
| --- | --- | --- |
| implementation-v1/ldm/setup.py | 全13行 | 包声明只列torch/numpy/tqdm，不能替代完整environment.yaml；未安装。 |
| implementation-v1/ldm/main.py | 全741行 | e01d9f1—250、ac7fc8251—500、8d2b7d501—741，完整读过。按下文记录配置、数据、日志、资源与恢复路径，未执行训练入口。 |
| implementation-v1/taming/taming/models/vqgan.py | 全404行 | ac7fc81—210、8d2b7d211—404，完整读过。普通VQ的encode已经量化，与LDM VQModelInterface连续encode不同；两优化器各调用forward，返回列表由框架控制。其Gumbel/EMA/NoDisc变体只记录采用边界，不全部运行/修复。 |
| data-v1/ldm/data/base.py | 全23行 | 只有IterableDataset接口、valid_ids/sample_ids与长度，没有公开文本数据加载或条件丢弃实现。 |
| data-v1/ldm/data/lsun.py | 全92行 | 中心裁成min(H,W)方形后PIL bicubic resize、可选水平翻转、HWC float32 [-1,1]。Churches/Cat/Bedroom各自文件列表；验证默认flip0，训练默认.5。 |
| data-v1/ldm/data/imagenet.py | 全394行 | 60f1d61—205、d0638d206—394。构造会准备下载/解压和标签映射，不能为查看shape直接实例化。固定子集时类别默认按本子集synset重编号；keep_orig依赖映射初始化路径。Train/Validation预处理委托taming ImagePaths，对应实际实现见下文。SR有随机裁剪/退化独立路径，不等于普通ImageNet训练。 |
| data-v1/configs/latent-diffusion/cin-ldm-vq-f8.yaml | 全98行 | 60f1d6完整读过。VQ f8潜32²4、K16384、条件512，与cin256-v2的f4/K8192配置不同。first_stage ckpt_path实际写到model.yaml，不能假装已有权重匹配；未加载。训练batch64、workers12，数据ImageNetTrain/Validation256，无显式空类别丢弃。 |

dd2cfd取得后四个文件，同LDM a506df5756472e2ebaf9078affdde2c4f1502cd4，Git blob与SHA256核对，获取清单`../manifests/multimodal-latent-image-data-v1.json`。获取与阅读状态分别记录。environment.yaml27行旧全文本次只定点复核版本，不增加唯一阅读：PyTorch1.7/torchvision.8.1、NumPy1.19.2、Lightning1.4.2、albumentations.4.3、OmegaConf2.1.1；taming@master与CLIP@main没有固定依赖commit，不能声称当前选定taming提交就是当年训练环境。

## 主入口带来的复现要求

1. 多份base配置从左到右，再由dotlist覆盖；Trainer的非默认CLI另覆盖lightning配置。保存合并后的实际配置，不能只存原始YAML。resume会把日志目录历史configs放到新base之前，既恢复又覆盖的语义要明确。
2. 默认accelerator写ddp；未提供gpus才删除。ngpu靠gpus字符串分割计数，学习率默认base_lr×batch_size×ngpu×accumulation，没有显式乘num_nodes；整数gpus和字典型累积不符合这段直接算式。应保存最终learning_rate，不能只看base_learning_rate。
3. prepare_data与setup分别实例化数据，主入口又显式调用两者；构造器中的下载与文件准备因此不是无副作用步骤。map-style训练shuffleTrue，验证默认False，DataLoader未显式drop_last；分布式采样器实际行为还要看固定框架。
4. worker_init_fn对可迭代数据按num_records//num_workers切valid_ids，余数未分派，且没有rank维度。WrappedDataset可能改变isinstance结果；不要把这个辅助函数直接当通用多机数据合同。
5. ImageLogger切eval/no_grad并调用model.log_images，之后再切train；它没有在这一层保存/恢复随机状态。根据已读ddpm的log_images路径，日志可能额外采样/解码，影响随机流与成本。文件写出rank0限制不等于log_img的模型计算只在rank0发生。
6. CUDACallback进入默认callbacks且直接使用torch.cuda；CPU分支删除accelerator没有同时删它。SIGUSR1/2无平台保护；文件resume按正斜杠分割。作为历史实现说明，不直接承诺跨平台整入口可执行。
7. 每10000步可选weights-only检查点不能替代完整训练恢复；主入口save_checkpoint交给框架，固定1.4.2的保存字段已在下文逐项核查。异常/finally引用trainer时若创建前已失败，可能覆盖最早错误，应保留初始失败上下文。
8. taming普通VQ构造VectorQuantizer2且beta.25默认legacy语义，沿用已核梯度结论。decode_code调用embed_code而已读VectorQuantizer2没有该方法；Gumbel验证传return_pred_indices但父forward不接受；EMA构造和NoDisc旧TrainResult等非采用路径不宣称已跑通。

## 数据路径需要保留的区别

LSUN先中心裁方形后resize；已读taming ImagePaths确认ImageNet先缩放短边再裁剪，不能因为最终都是256²就把操作当相同。uint8转到[-1,1]是输入约定，不是潜变量标准化。随机裁剪/翻转与缓存潜变量的组合会改变训练分布，后续合同须固定是否每次重新变换和重新抽样后验。

ImageNetBase中process_images被设为True，覆盖子类传入的False；SR get_base意图只拿路径的参数不应据名称当作已生效。keep_orig_class_label的synset2idx仅在sub_indices路径初始化。只发现静态边界，未运行原数据构造，也未下载任何图像/索引大包。

## 固定依赖的实际读取范围

988852从官方GitHub API解析Lightning1.4.2到b845c449a89f72c78570462aa1a0d05d2f91a6b4（2021-08-11）；d0638d取得完整tree元数据。网页搜索返回的其他版本/issue不用于断言1.4.2行为。4c5464取得下列8文件并逐个核Git blob与SHA256，清单`../manifests/multimodal-latent-image-execution-deps-v1.json`，没有安装旧框架。以下路径相对execution-deps-v1；部分读取明确保留未读区间。

| 相对路径 | 实际行范围 | 具体观察和边界 |
| --- | --- | --- |
| taming/taming/data/base.py | 1—70，全文 | ImagePaths先SmallestMaxSize再Random/CenterCrop，组合只有这两个操作，没有HorizontalFlip；输出HWC float32 [-1,1]和file_path_。NumpyPaths另有squeeze/transpose。默认插值委托固定albumentations，尚未读取其底层实现，不宣称已逐像素复现。 |
| taming/taming/data/utils.py | 1—169，全文 | prepared只看.ready存在，不证明文件数/哈希正确；下载/解包和自定义collate只是工具。custom_collate含torch._six等历史内部接口，main.DataModule默认DataLoader没有传它，不能把此函数当主路径实际collate。 |
| taming/taming/data/imagenet.py | 1—285，部分 | 采用的ImagePaths来自base；str_to_indices区间右端不包含，sorted不去重；give_synsets用yaml.load无Loader。普通ImageNet委托ImagePaths，后面的get_preprocessor会额外翻转但不是该主路径。286—558深度/边缘扩展未读，也不为本章而全面审计。 |
| lightning/pytorch_lightning/loops/epoch/training_epoch_loop.py | 1—446，全文 | 每批先batch_loop，再非plateau scheduler，再on_train_batch_end，之后validation/plateau/global_step；step scheduler在should_accumulate时返回。global_step委托accelerator更新，不能仅凭这里宣称每次optimizer.step都+1或AMP成功才推进。 |
| lightning/pytorch_lightning/loops/batch/training_batch_loop.py | 1—683，全文 | 无optimizer频率时每优化器各调用training_step；多优化器toggle/untoggle。loss固定除accumulate_grad_batches，最后不满窗口仍可能更新，不保证按实际样本数归一化；累积时closure整个包在block_backward_sync中，包含forward/backward。优化器step进度在hook返回后记录完成，不是梯度有限或权重实际改变的证明。 |
| lightning/pytorch_lightning/plugins/precision/native_amp.py | 1—97，全文 | closure、unscale、precision基类钩子、scaler.step/update；returnFalse表示本插件已处理optimizer步骤，不是“此次溢出失败”的结果。读取完整文件并未在GPU执行AMP；不要把返回False当success标志。保存/恢复native_amp_scaling_state。 |
| lightning/pytorch_lightning/plugins/training_type/ddp.py | 1—166、269—406，部分 | 默认find_unused_parameters=True，除非显式覆盖；这补上原文本encoder未用词表头的默认处理依据，但不等于完整DDP已运行。分布式sampler参数包含nodes×processes/rank；没有据此宣称data connector替换/尾部行为已核。167—268子进程/初始化段、407—453协调收尾未读。 |
| lightning/pytorch_lightning/trainer/connectors/checkpoint_connector.py | 1—449，全文 | 完整checkpoint有模型、callbacks、优化器、调度器、precision和自定义钩子；loops仅fault-tolerant开关路径。dump把global_step+1，未到max时epoch+1；恢复明确警告mid-epoch可能从下个epoch开始。标准字典没直接列逐rank RNG/数据游标，用户钩子可能另加，不能把任意checkpoint称位级续跑。weights_only缺优化器/调度器恢复会拒绝。 |

工具：3e6e93读taming imagenet1—285/base70/utils169；7d4692读epoch1—245和native_amp97；832653读epoch246—446和batch1—285；e71894读batch286—683以及DDP两段；7943cf读checkpoint449全文。AST函数目录只用于定位，不计额外行阅读。

累计本批完整13文件3679行（其中配置98行），另2文件589行部分读取，总实际4268行。最初implementation选定34文件现在全部完成文字阅读；README外链媒体范围仍按旧记录，不能改写成所有链接通读。新的全文/部分状态只在本ledger覆盖旧未读清单，不改历史获取或阅读证据。

## 三项必要的小机制核对

b8e2b5首次运行`../check-latent-image-execution-v1.py`，3项通过，结果`../latent-image-execution-check-v1.json`冻结。只执行原AST定义的LitEma、DDPM.on_train_batch_end及worker_init_fn；没有实例化完整LDM、Lightning Trainer、DataLoader工作进程或优化器。

1. 单个手工参数从0→1→1，三次原batch-end钩子使EMA调用数1/2/3、影子值0/.75/约.9230769。仅在参数变化时调用一次EMA则为约.8181818。参数不变时EMA也会继续靠近参数，说明按batch计与按更新计不是同一个算法。此处参数用fill_改值，不冒充训练。
2. 只把模型从float32改double而不转换EMA，原type_as更新了局部副本：参数1、EMA调用数1，但已注册float32影子仍0。这是具体错配路径，不推翻同dtype正常更新；后续协议要求参数与影子dtype/设备一致或采用明确的主副本设计。
3. 原worker_init_fn在单进程mock元数据中，10个编号/3worker只分[0,1,2]、[3,4,5]、[6,7,8]，遗漏9。真实worker/DDP没运行；这个有限反例足以要求后续Lab显式处理余数和rank×worker分片。

## 第六节与当前仍待

第六节16小节已写：实际配置四路、合并与学习率、依赖身份、预处理与类别映射、训练/缓存链、两优化器、五种计数、EMA、随机日志、分片/加载与完整恢复、按路径排错。13186f严格静态550公式/123显示式/9表/32来源零warning，前五节正文保持；候选前六节105小节、132137B/SHA1a3dbedbf304792c18357a1950a4b4e4d0f2cecd4bfc2f5631979f2880efdfd1。13186f和2ce6c9实际分段全文复读第六节与笔记；本段更新为实际完成状态，不是第二人独立审阅。

完整运行设计还需固定具体采用的模型/权重/依赖和预处理，保留空条件训练来源缺口；不把本批静态源码和三项小机制检查当完整历史环境复现。新的taming imagenet286—558与DDP167—268/407—453仍未读；这些未采用范围不自动扩大为本章任务。下一步第7节评价与Lab109具体输入/完整实验规格，再第8节/六答案/交互/正式1613。全书目标保持active。
