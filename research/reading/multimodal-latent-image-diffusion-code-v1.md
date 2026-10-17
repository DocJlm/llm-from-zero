# 1613：潜扩散训练、采样和条件入口源码

日期2026-10-18；父6784b175db77fbf30ee00af7b991853cadc90865，f6c992核对洁净且HEAD=origin/main。上一轮LPIPS/表示实现为progress。本轮直接读取已冻结LDM a506df5756472e2ebaf9078affdde2c4f1502cd4缓存，没有重新获取论文或源码；旧implementation-v1 ledger里的未读是历史状态，由本记录覆盖实际新增范围。

## 实际读完的文件

相对路径以`.references/multimodal-latent-image/implementation-v1/ldm/`为根。源码6文件共2581行，配置3文件230行。没有把全文阅读等同于整个上游环境或模型运行验证。

| 文件 | 完整行范围 | 观察与采用边界 |
| --- | --- | --- |
| ldm/models/diffusion/ddpm.py | 1—1445 | 原始DDPM基类与LatentDiffusion覆盖方法必须分开；潜表示在get_input抽样/缩放/detach，标准路径第一阶段eval、覆盖train并冻结参数。训练随机t一次直接加噪；不遍历反向链。详见下面分段记录。 |
| ldm/models/diffusion/ddim.py | 1—203 | DDIM只采样，核心默认按epsilon解释预测；schedule的register_buffer强制CUDA，不能直接宣称CPU可跑。CFG拼接双批次，空条件缺失时直接走条件支，即使scale=0也不会自动构造无条件。终点/步数和随机数使用须核实际helper。 |
| ldm/modules/diffusionmodules/util.py | 1—267 | linear名称实际对sqrt(beta)线性插值再平方，sqrt_linear才对beta线性；DDIM选步+1、前一alpha取数组首项。自定义checkpoint没有保存RNG或autocast上下文，不能直接套用现代checkpoint的恢复保证。已读所有工厂/辅助，但不运行完整模型。 |
| ldm/util.py | 1—203 | default只对isfunction为真时调用默认函数；instantiate_from_config动态导入target。日志图片会消费外围资源；预取线程/进程代码与本章主线无关，已读但不扩展成产品审计或执行。 |
| ldm/modules/encoders/modules.py | 1—202 | ClassEmbedder返回B×1×d；BERTEmbedder是BERT分词器加另建Transformer，不是直接加载预训练BERT编码器；Tokenizer返回IDs，未转交padding mask。文件有CLIP实现不能推出采用配置用了CLIP；Frozen命名本身也不证明构造时已冻结。 |
| ldm/modules/attention.py | 1—261 | Q来自图像、K/V来自context，按条件位置softmax。BasicTransformerBlock依次自注意力/交叉注意力/FFN，SpatialTransformer最后零初始化投影和残差。若mask一行全False，有限极小值会softmax成均匀，不能当全零输出；当前BERT接口不传这份mask。 |

读取证据：4cd305（ddpm1—260）、b06169（261—520）、7f92f2（521—780）、177c8e（781—1040）、92667a（1041—1260）、d35907（1261—1445及ddim全文）、b877ec（两个util全文）、f6734a（encoders及三配置全文）、87936a（attention全文）。每段均实际读过，不以rg命中冒充全文。

## DDPM/LDM分段核对

| 行范围 | 具体观察 |
| --- | --- |
| 1—260 | q_mean_variance的t=0表示第一步噪声，不是干净图；schedule存float32累计量。posterior首步方差0，其log被截小，采样再用mask禁噪。lvlb_weights[0]替换为第二项，不等于严格重建端点项；x0权重写法不能直接当通用ELBO推导，未采用。 |
| 261—423 | 基类q_sample允许提供固定噪声；get_loss支持L1/L2。每图CHW平均后批均值。普通/EMA验证各调用shared_step，重新取t/噪声；不能把两次结果当相同随机条件的配对实验。基类logvar虽然可列入优化器，基类p_losses未使用；潜类另有实际使用路径。 |
| 424—549 | scale_by_std只在首epoch/首global_step/首batch且非ckpt恢复时由rank0计算，取所有BCHW元素的flatten.std，默认样本标准差且不减均值。scale_buffer跨rank如何同步还需查框架执行，不假定已证明全局统计。第一阶段锁定eval/梯度；get_first_stage_encoding对KL后验sample，对tensor直用，再乘scale。 |
| 550—703 | 冻结条件编码可返回mode，区别于目标图后验sample。get_input本身no_grad；若条件编码可训练，先返回原条件，稍后在forward有梯度地编码。若force_c_encode则提前编码用于日志等路径，不能当训练标准路径。 |
| 704—863 | decode_first_stage先除scale，再交解码器；普通路径有no_grad，可微对应方法没有此装饰器。分块encode把各块结果stack，不能直接假定对返回分布对象的KL接口兼容；uf/df折叠中宽核也用ks[0]，非方形路径须另核。 |
| 864—1045 | 训练目标noise或x0取决parameterization；潜类logvar_t控制逐时刻损失权重，可学习时进入优化器。条件shorten分支会加噪，但不是CFG丢条件；当前三配置num_timesteps_cond=1，不启用它。主路径没有通用随机替换空条件实现，不能由DDIM支持CFG推断训练已覆盖空条件。 |
| 1046—1247 | DDPM预测x0后可选量化，与最终decoder量化是不同动作；有scale时此处未显式逆缩放。普通潜类clip_denoised=False，不能直接把像素[-1,1]裁剪搬到潜空间。采样mask替换、短条件递归加噪等是可选路径，其正确性不能由普通无条件路径推出。 |
| 1248—1445 | 日志还会解码中间潜数组，故“只解码一次”仅指只要最终图的常规采样；日志可额外跑多组采样。outpaint代码仍传相同mask，名称不证明反向区域。DDIM quantize_x0与日志kwargs quantize_denoised名字不同。训练优化器包含可训练conditioner，但EMA初始化只包去噪model。Wrapper明确concat沿通道、crossattn沿token拼条件。 |

## 采用配置的实际区别

| 文件 | 完整范围 | 实际合同 |
| --- | --- | --- |
| configs/latent-diffusion/lsun_churches-ldm-kl-8.yaml | 1—91 | 256输入/32²×4潜形状，KL第一阶段，scale_by_std=True，无条件，loss_type=l1，beta端点.0015/.0155；不要把本章用于推导的MSE冒称此配置原样目标。Identity loss用于已训第一阶段的构造，不是完整第一阶段训练损失。 |
| configs/latent-diffusion/cin256-v2.yaml | 1—68 | VQModelInterface、64²×3、8192码、class_label、可训练512维ClassEmbedder与cross-attention；n_classes1001只说明槽位数量，未见在这段代码自动把标签丢到空类。use_ema=False。 |
| configs/latent-diffusion/txt2img-1p4B-eval.yaml | 1—71 | KL、32²×4、scale_factor明确为0.18215、可训练BERTEmbedder1280维32层、context_dim1280、use_ema=False。这个固定原LDM仓库配置确实有0.18215，不能说它只属于后来SD；也不能推广到所有LDM或倒推论文训练的所有设置。 |

主文既有“不能从另一个模型随手复制尺度”的原则保持；新增第三节明确总体标准差教学例与源码默认样本标准差的区别。Q/K/V采用已读源实现而不是论文尺寸笔误。attention和encoder的精细教学进入第四节；第三节只解释条件作为输入的角色，是否训练条件编码器的细节留待第四节。

## 本轮采用的推导问题

1. 区分第一阶段输出u、缩放后干净潜变量z0、加噪zt和图像x；VQ扩散输入是量化前连续特征，不给离散编号相加高斯。
2. KL后验sample、mode与缓存单样本的聚合分布不同；总方差分成均值间差异与后验内变化。缓存均值/方差可重新抽样，但图像裁剪与增强仍需版本合同。
3. 把DDPM前向/反向公式移植到潜空间，不把像素似然、空间字节比或重建分数界一起偷换。原实现还支持L1，对应绝对误差最优的中位数，不自动等于MSE条件均值。
4. 标准差缩放只改尺度，非中心化或高斯化；实际torch.std默认修正分母。源码的DDIM选步数量、端点alpha和CUDA限制须记录，不能仅写“50步”或“CPU支持”。

## 首次有限检查与正文复读

569ee0运行`../check-latent-image-training-v1.py`首次10项全部通过，结果`../latent-image-training-check-v1.json`。只提取已读函数/方法到隔离命名空间，采用固定小数组、数学分布对象和手工小模块；没有调用完整LDM/AE/UNet构造器，也没有完整采样链、优化器步或训练。

- 原beta调度三点分别得到linear的[.01,.04,.09]与sqrt_linear的[.01,.05,.09]。
- 原DDIM helper总长10请求4步得到[1,3,5,7,9]，前一端点alpha为.9；请求10步会产生越界索引10，预期IndexError已记录。没有调用强制CUDA的schedule构造。
- 默认样本标准差把[2,6]除以sqrt8，样本方差1、总体方差.5，仍有非零均值。
- 实际Gaussian后验对象配合get_first_stage_encoding/get_learned_conditioning，以种子314核目标sample并乘2、条件mode不乘目标尺度；没有图片编码器。
- 两分量Gaussian混合的完整潜方差5、均值缓存4、选定一次抽样缓存1，是解析/指定例子，不是Monte Carlo或训练结果。
- 原q_sample/get_loss得到zt=(1.1,-2.2)、epsilon MSE=.065、z0估计=(1.225,-2.15)、潜MSE=.0365625，误差比例.5625。
- 手工D(u)=2u经过原解码方法核逆scale=.5：普通输出2且无图，可微输出2且输入导数4。
- 原第一阶段冻结方法用于小Linear+Dropout模块，父train不重新开启它的模式或参数梯度；工厂只是手工返回该小模块，不冒称原AE已构造。
- 有限条件目标(-1,0,3)按(.1,.6,.3)分布，均值.8与中位数0分别最小化不同风险；并未更改扩散边缘噪声分布。
- 原DDIM单步方法接收手工epsilon预测，结果约(1.22619995,-2.29229986)，与独立float64公式差在3e−7以内；即使sigma=0，内部noise_like仍消耗随机流，换该噪声种子不改变这一步输出。未使用去噪网络或原CUDA缓冲构造。

00cf28首次严格静态352公式/72显示式/4表/14来源零warning，候选前3节51小节，前两节正文保持。4c6684全文复读第三节，ae8c3a全文复读截至推导问题的研究笔记。随后把DDIM较早时间符号改为r，避免与前文潜尺度s重名；公式含义不变。这些是候选局部验证，不是完整章节/网页验收。

本轮暂未读model.py835行、openaimodel.py961行、main.py741行、EMA/调度与数据预处理依赖、x_transformer。也未运行模型权重、图集、GPU、分布式或完整原环境。以前的14页LPIPS及13源码文件不重计；Datawhale无新增通读信用。仍须完成第4—8节、六答案、Lab109、交互和全书验收/公开，Goal active。
