# GLM-5.3-Flash：固定配置、缓存与视觉链路核查

完成日期2026-10-23，父提交a5b9fb3291aadc89dac70d6c13edaf0674f5f4a5。本批跨过本地午夜，继承前批固定的2026-10-22公开快照。正式仍288内容+7导航页。

## 来源与实际阅读

Transformers固定提交360d22e2d1183af882ad437bfc74ce3337065f5d，代码版本5.21.0.dev0。[源码归档](https://github.com/huggingface/transformers/tree/360d22e2d1183af882ad437bfc74ce3337065f5d)HTTP200，28757679字节，SHA256为59f8c99456e59f60d9b81b11d2877fc813922e501b9b870eb10524cca824f6d5。只解出源码及许可/构建描述，共3136文件；没有把获取与建索引记成通读。

结合前批已读范围，本批补完modeling_glm5_next.py全部2372行、图像处理322行、视频处理425行；配置315行与处理器193行本批重读，不重复授予全文信用。另读configuration_utils的旧名迁移、cache_utils的选定缓存实现/分发表、VideoMetadata及两个依赖检查文件。10条文件记录、实际行范围及逐项观察在[阅读账](glm53-pipeline-files-v1.jsonl)，全部源码文件读完的说法为假。

固定Flash版本46a050bec13002ad29ee795c16e61cf4fa3c4a9c的tokenizer.json另取HTTP200，20217442字节，SHA256为19e773648cb4e65de8660ea6365e10acca112d42a854923df93db4a6f333a82d。运行时确实加载，但未逐项阅读整个词表/merge表，不记全文阅读。模型源码SHA仍为7870e7ce6ca477d26de3ec79b31d41553b75a09a726c661f04c2e26e790bdf36。源代码/分词器/依赖均留在ignored目录，未下载发布模型权重。

## 环境隔离与执行范围

原环境的Transformers4.57.3、hub0.36.0、tokenizers0.22.1、safetensors0.7.0保持原版本。为固定新源码建立独立runtime-deps目录，安装19个依赖分发包，含hub1.31.0、tokenizers0.23.1、safetensors0.8.0；安装解析报告保留每个下载对象校验值。pip对旧环境发出的版本冲突提示不表示旧包已被覆盖。

运行脚本只在当前进程前置固定源码和该目录，HF_HUB_OFFLINE/TRANSFORMERS_OFFLINE开启。Torch2.9.1+cpu/torchvision0.24.1+cpu来自既有环境。KDA与causal_conv1d使用参考PyTorch回退，未安装对应加速kernel；不把速度记录当生产性能。

构造三个随机小模型实例：种子136和138各81470参数，种子137保留发布词表和特殊token编号，共10028606参数。全部FP32/CPU；无训练迭代、优化器、GPU、费用或新增代理。

## 四次真实配置加载关闭旧疑点

Flash与Flash-BF16两份原始配置分别通过AutoConfig.from_pretrained本地加载和显式Glm5NextConfig.from_dict加载。没有先手工改layer_types再宣称原配置通过。

通用PreTrainedConfig初始化尾部会调用remap_legacy_layer_types，将deepseek_sparse_attention变成indexed_attention。四次结果都是34层线性/11层索引、池4、文本宽4096且视觉输出宽4096。原本只看子类而留下的名称衔接疑点现已关闭。[配置加载结果](../glm53-pipeline-v1/config-load.json)

## 小模型数据流与缓存证据

第一组15次完整模型前向入口：14次完成、1次按预期拒绝不匹配图片占位数；含短串缓存3+3+1+1、左填充、图片/三帧视频、预计算特征对照、一次图像反向与文本两token贪心生成。一次loss.backward产生121个梯度张量，25个视觉参数张量梯度非零；loss3.4754仅是随机小网络计算图检查，未做更新。

第二组真实模板/分词器/处理器：图片33词序列含16视觉位置；三帧预解码视频按时间块补帧，形成61词序列/32视频视觉位置。两次处理器及两次模板调用。图像单束/双束、视频单束生成通过；视频双束报错。9次完整模型入口中8次完成、1次失败。

第三组13次完整模型前向：批2，长度65、66、129；分段1+63+1、63+1+2、63+2+63+1，66长度第一行左pad3。有效位置整段/缓存logits误差最大1.043081283569336e−7；三组批交换均同步重排线性状态和主索引缓存。线性状态形状不变，主潜变量和逐词packed索引随长度增长。

合计37次完整随机小模型前向入口、35次完成、2次拒绝/失败；12次视觉编码器调用、35次文本模型调用、一次反向、零优化器。另有3次直接beam扩展方法调用，无新增模型实例或前向。结果分别见[小模型检查](../glm53-pipeline-v1/tiny-pipeline.json)、[真实处理器](../glm53-pipeline-v1/real-processor.json)、[缓存边界](../glm53-pipeline-v1/cache-boundaries.json)。

## 保留的已知失败

固定版本的扩展函数按video_token_id计数，但预处理后的视频视觉位置使用image_token_id，并位于视频开始/结束区间内。原始video标记数为0，扩展后的pooler_output为空，随后torch.cat失败。单束不走这条重复扩展逻辑，因此同输入单束通过不能覆盖多束。

[最小复现](../glm53-pipeline-v1/video-expansion.json)没有实例化模型：图片16特征复制为[16,16]；视频32特征本应为[32,32]却得到空列表；图片/视频分处同一批两行时视频同样丢失。只将此结论限定在固定源码的该方法，未改上游，也没有通过换模态、吞异常或缩小成功条件掩盖失败。

完整生产权重、FP8/BF16/GPU后端、文件视频解码、实际抽帧、语义能力、任意mask孔洞、静态缓存/回滚/卸载均未由本批验收。视频束搜索为明确的已知失败，不能说所有配置路径已通过。

## 如何进入本书

新增[链路伴读](../glm53-pipeline-v1/pipeline-study.md)8节6答案，并修订[GLM候选](../glm53-primary-v1/model-candidate.md)的配置、缓存及视频边界。后续正式示例采用已核的单束视频路径并保留具体版本限制；多束升级需重新检查，不据此阻断其他原创讲解。

下一制作项是原创IndexPool Lab133，然后将GLM53、SAO134、mHC135和配套内容接入正式导航、交互与下载包，完成浏览器验收。17方向、全部模型家族、多模态、Datawhale逐篇正文/Notebook/练习/媒体及全书验收仍保留。本批不新增论文或Datawhale通读信用；B音频人工确认沿用。
