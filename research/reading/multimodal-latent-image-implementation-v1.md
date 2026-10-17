# 1613：LPIPS原文、表示损失与自编码器源码核查

日期：2026-10-18。父提交8da5c85b4fb406953164d1dbe99cc3e2a7c2db8b；c06290确认本地/远端一致且洁净，f22b2a确认PRIVATE。上一批VQ47页与第二节已经提交，不重复计信用。本文是新的实际阅读记录，获取时的`acquired_not_read`保持历史含义。

## 固定来源与阅读边界

- LPIPS：[1801.03924v2](https://arxiv.org/pdf/1801.03924v2)，作者项目页明确偏好arXiv版本。14页，含8页正文、引文及附录。全页文字与图像实际读完；没有另取CVF10页重复计数。
- LDM：[a506df5756472e2ebaf9078affdde2c4f1502cd4](https://github.com/CompVis/latent-diffusion/tree/a506df5756472e2ebaf9078affdde2c4f1502cd4)，2022-07-26。
- taming：[3ba01b241669f5ade541ce990f7650a3b8f65318](https://github.com/CompVis/taming-transformers/tree/3ba01b241669f5ade541ce990f7650a3b8f65318)，2022-11-07。
- LPIPS作者代码：[082bb24f84c091ea94de2867d34c4544f68e0963](https://github.com/richzhang/PerceptualSimilarity/tree/082bb24f84c091ea94de2867d34c4544f68e0963)，2023-12-19。

这三个提交是本次固定的公开源码，不宣称是论文训练当年的精确依赖组合。LDM的environment.yaml把taming指向可移动master，CLIP指向main；当前取得的taming提交比LDM晚，不能由“依赖名相同”推出训练环境相同。

发现来源：turn810search0/12与turn811view0/1；CVF页面web读取403（turn811view2），改用作者主动推荐的公开arXiv版本，不绕过登录。9a9e8f取得三个提交身份。c65bc5误把recursive当gh命令选项，未取得树；24bea6改用API查询参数后取得路径。733897→84f7ef完成首次获取42文件、14页提取/渲染；a27c78补取实际依赖导出文件1个，清单共43个文件、34个选定源码/配置/许可文件。PDF、树、正文源码及页图仅放忽略目录。

获取清单：`../manifests/multimodal-latent-image-implementation-v1.json`；缓存：`.references/multimodal-latent-image/implementation-v1/`。每个源码还比对Git blob SHA1，全部文件另有SHA256。没有获取模型权重、BAPPS/ImageNet图集、运行完整LPIPS/VGG/AE/LDM、安装作者整套环境或执行训练。LPIPS README的文字全部读完；外部演示、训练脚本与图片链接没有新增阅读/执行信用。

## LPIPS 14页逐页观察

| 页 | 实际观察与教学处理 |
| --- | --- |
| 1 | 图1以同一参考图旁的两个失真图作比较，模糊与结构差异会让像素指标和人的选择分开。它支持“先说明判断任务”，不能据几组示例宣布感知距离等于所有视觉质量。 |
| 2 | 论文主动区分相似性的不同侧面，并报告直接学习判断可能不泛化。采用“特征选择带来偏好”；不把语义表征与全部低层视觉需求画等号。 |
| 3 | 表1是patch三元组/失真图/人类判断等不同计数。349.8k与134.5k合为484.3k个2AFC判断；另列28.8k JND，不能把484k说成全部含JND的总数。 |
| 4 | 20种基础、308种顺序组合与96个CNN失真器的文字和为424，表中425没有在此解释。记录计数疑点，不补造第425项；真实算法结果是另一组验证任务。 |
| 5 | 表3两行RAISE验证子集误标Train，与Val小计、正文及README相矛盾；部分真实算法行漏k。采用明确划分和计数单位，不照抄错位表格。JND时序与2AFC任务不同。 |
| 6 | Eq1是按通道单位归一化、权重乘差值再平方、空间平均、层求和。图注说跨层平均，与式子有常数区别；全1权重的平方距离是2倍余弦距离，不是数值完全相等。人类一致率p²+(1−p)²不是理论最优分数。 |
| 7 | 不同任务相关系数是在方法之间计算，不能推出某张图的语义正确性。正文指Table5的相关矩阵实际在Table4；只采用有边界的相关观察。随机与学习特征必须分开。 |
| 8 | 全网络微调在训练型失真上更好，却降低部分真实算法迁移表现；这能解释固定特征加少量校准的动机，但不能承诺在任何新图像域有效。图6与正文Fig11指代保留区别。 |
| 9 | 引文1—38读完；注意pix2pix正文编号22对应的文献实际是visual groups，列表21才是image-to-image。相关引文不是本次新增38篇通读，不把编号错误带入来源链。 |
| 10 | 引文39—64及附录A读完。明确oracle应为max(p,1−p)，随机抽另一人的一致率才是p²+(1−p)²；表中Human/Oracle混用标签需要解释。通道零权重说明某些差异会被忽略。 |
| 11 | 六幅分任务柱图全部查看，坐标下界并非0，不能用柱高倍数解释效果倍数。帧插值误差棒明显更宽；没有从图片估算新精确数值。 |
| 12 | 表5所有行/列实际读过。灰色训练型失真分数与新算法迁移列不同，不能只挑最高列；六任务均值不是按样本数加权总准确率。附录训练头不是最终推理距离本身。 |
| 13 | 线性校准权重图按值排序，不是原始通道顺序；非负投影与分歧标签0.5是训练定义的一部分。初始化后随意换负权重，不能仍沿用非负距离解释。 |
| 14 | TID2013采用多尺寸评价，分布不同于几何失真丰富的BAPPS；不能把该图排名推广为无条件优劣。附录D说明v2移动了部分结果以适应版面，故本次只记一个版本完整阅读。 |

文字/页图批次：dd6e72（1—3），8e396d（4—6），fc7aff（7—9），b0f4e5（10—12），97e7cc（13—14）。均实际看过对应渲染页，不以提取数量充当阅读数量。

## 逐文件源码观察

下表路径相对于缓存；行数含空行。均实际读完所列文件，不是搜索命中范围。

| 文件 | 行范围 | 采用点、疑点和边界 |
| --- | --- | --- |
| taming/taming/modules/losses/lpips.py | 1—123 | VGG五切片、[-1,1]输入平移缩放、通道归一化后平方差、1×1无偏置卷积、空间平均层求和，输出B×1×1×1。所有参数关闭梯度，但没有禁用输入图；构造本身未eval，外层loss调用eval。未加载VGG或校准权重。from_pretrained分支的get_ckpt_path缺root，与正常构造路径分开记录。 |
| taming/taming/util.py | 1—157 | LPIPS文件来源/MD5与缓存逻辑明确：现存文件默认check=False，不保证每次重验。其余retrieve会原地展开可调用节点；已读但不纳入课程或执行。 |
| lpips/lpips/lpips.py | 1—241 | 作者库默认alex/v0.1，可选vgg/squeeze、spatial和normalize。pretrained控制校准层，pnet_rand控制骨干，两个开关不能混用。v0.0跳过输入缩放。卷积直接作用平方差，不能把权重再次平方；eval不冻结校准层参数。比较头还接收差值和比值，非只有两个原始距离。 |
| lpips/lpips/__init__.py | 1—126 | normalize与精简版本一致；RGB/Lab转换、AP等是辅助路径。代码导入trainer，不能因为读了此文件就宣称trainer已读。归一化后加epsilon的位置应固定。 |
| lpips/lpips/pretrained_networks.py | 1—180 | VGG切片与taming吻合；Alex五组、Squeeze七组，改变骨干就改变表征。未调用torchvision构造和下载；ResNet辅助类存在不等于主LPIPS接口支持net=resnet。 |
| taming/taming/modules/losses/vqperceptual.py | 1—136 | L1+广播LPIPS取整体mean；pixel_weight仅保存未使用。生成器用负logit均值，判别器可hinge/softplus。自适应系数是梯度范数比、加1e−4、裁到[0,1e4]、detach后乘权重，解决论文梯度向量比的含混。阈值只乘损失，不自动跳过前向。 |
| taming/taming/modules/discriminator/model.py | 1—67 | 默认五个4×4卷积，stride2/2/2/1/1，卷积名义RF70、jump8；BatchNorm训练统计跨空间/样本，不能把70当完整训练依赖边界。可选ActNorm实现未读，不声称其分布式语义已核。 |
| ldm/ldm/modules/losses/contperceptual.py | 1—111 | L1与LPIPS相加后用exp(logvar)缩放、再加logvar，每图sum/批均值；KL同样批均值。感知项使它不能直接冒充规范化像素似然。weights影响主重建项，但自适应系数用未加weights的nll。pixel_weight未生效。 |
| ldm/ldm/modules/losses/vqperceptual.py | 1—167 | 可选L1/L2、码本困惑度；perceptual_loss虽然断言接受clips/dists，后续实际拒绝这两项。forward第一行exists未定义/导入，独立探针证实该入口NameError；不据此宣称整仓所有路径不可用。 |
| taming/taming/modules/vqvae/quantize.py | 1—445 | VectorQuantizer2默认legacy=True把beta放码本项，False才放commitment项；查最近码及STE不变。remap只在量化后映射输出编号，未知码随机映射还引入随机性；默认perplexity返回None。Gumbel路径不是最近邻路径；EMA备选构造含未绑定codebook_dim/num_tokens，未执行或采用，不能直接用作复现承诺。 |
| ldm/ldm/models/autoencoder.py | 1—443 | VQModel量化后返回，VQModelInterface.encode改返回量化前h、decode默认先量化；连续KL返回后验对象，forward默认sample而非mode。两种“quant_conv”名称不证明都在做离散量化。KL优化器名单没有loss.logvar，与training_step注释不同；没有优化器训练证据。VQ optional EMA/scheduler/resize/version等分支还有缺失导入，未采用不扩成全仓审计。 |
| ldm/ldm/modules/distributions/distributions.py | 1—92 | 通道平分mean/logvar，clamp到[-30,20]，std=exp(logvar/2)。sample使用CPU默认dtype随机张量再移device，不能未经核对改成设备randn_like后仍声称同随机流。KL对CHW求和、mode为mean；deterministic返回CPU标量是另一接口边界。 |
| ldm/ldm/modules/losses/__init__.py | 1—1 | 明确导出contperceptual.LPIPSWithDiscriminator，因此已读KL配置中的简短target可以解析到该损失；不是空模块或缺失类。 |

源码13文件共2289行。读取工具：2eb76d、36273e、d0f336、ae23ec、77d1d5、3cf437、281b29、3f9aa2、a27c78，具体文件/行范围同时写入ledger。

## 配置、说明与许可

| 文件 | 范围 | 实际观察 |
| --- | --- | --- |
| ldm/environment.yaml | 27行全文 | Python3.8.5/Torch1.7.0/torchvision0.8.1/Lightning1.4.2等属于作者文件；taming/CLIP分支未固定。当前探针Torch2.9.1+cpu不是该环境复现。 |
| ldm/configs/autoencoder/autoencoder_kl_32x32x4.yaml | 53行全文 | 256输入、4级ch_mult对应三次下采样、embed_dim4、KL权重1e−6、disc_start50001、disc_weight.5、batch12/accum2；只是配置含义，实际Decoder与数据管线尚待核，不能由此称训练可运行。 |
| lpips/README.md | 187行文字全文 | 明确RGB[-1,1]、不同骨干/版本、BAPPS划分。README所谓length N实际forward保留B111形状；未执行安装/数据下载/演示脚本，外部图片不计新查看。 |
| ldm/LICENSE | 21行全文 | MIT正文和2022 LMU署名已读；后续若分发采用源码需保留原文。软件许可不自动回答权重与图集的许可。 |
| taming/License.txt | 19行全文 | MIT型许可正文及2020三作者署名；尾部原有斜线保留快照，不改上游。 |
| lpips/LICENSE | 24行全文 | 两项再分发条件与免责文本已读，保留五作者署名；不以taming的许可替代LPIPS原有许可信息。 |

## 小范围执行及首次失败

`../check-latent-image-implementation-v1.py`只提取已读AST定义，不导入整个上游仓库。第一次5c101a在import einops失败，尚未执行任何算例；失败与原脚本身份保存在`../latent-image-implementation-check-attempts-v1.json`。0544b5从PyPI取得作者环境列出的einops0.3.0纯Python轮子，核官方SHA256后放忽略目录，仅从zip导入；不改变现有Python安装，不拉取传递依赖。ea216a固定首次失败脚本身份，随后修复导入。

3a2bc6首次实际完成10项检查，结果`../latent-image-implementation-check-v1.json`。这是固定CPU张量、源码小函数/方法和静态AST核对，没有完整图像模型前向、优化器步或训练：

1. RGB[-1,1]平移缩放与[0,1]减均值除标准差的对应，容许源码float32常量的舍入。
2. 两位置/两通道手工特征经归一化与非负通道权重得到0.56；冻结权重仍有输入梯度。这不是预训练LPIPS图片分数。
3. 三个单位特征的平方距离给出三角不等式反例，直接2大于经中点约1.1716；不冒称真实图片反例。
4. 固定线性特征的输入梯度(8,18)，参数梯度空；no_grad切断输入图，父train可重新开启子Dropout。三个概念不能互代。
5. 原VectorQuantizer2.forward在手工码本上，两种legacy损失都为0.125；mean约定下，编码器梯度True为(-.4,.2)、False为(-.1,.05)，选中码梯度分别(.1,-.05)/(.4,-.2)。不是旧28项重复执行。
6. B111感知标量广播后，12标量/图的mean为1.4，而sum再批均值16.8；差异来自归约，不是随机训练。
7. 原自适应权重方法核范数比5/(2+1e−4)再乘.5、detach及启用阈值包含等号。
8. 卷积RF递推70、步长8，并保留BatchNorm使训练完整依赖超出此数的限制。
9. 固定LDM VQ损失孤立forward触发未绑定exists；是预期失败探针，完整LDM未实例化。
10. 静态读取AutoencoderKL优化器参数名单，确认不含loss.logvar；没有构造或运行优化器来伪造更新证据。

执行来源及行范围、版本、许可身份均在结果中。VGG/LPIPS训练权重未加载，非负校准权重实际内容未验；模板代码支持某选项不等于该选项运行通过。旧24/27/28项与Lab108实验不重跑。

结果里的executed_fragments列出加载到隔离命名空间的定义范围，不表示类的每个方法和分支都执行过。实际调用范围以十项证据为准；ScalingLayer、NetLinLayer和手工线性层这些小型辅助对象确实构造过，“无模型构造”只指没有构造完整LPIPS/VGG/图像生成模型。

## 正文采用与剩余路径

本次只增强候选第2节中已有小节：2.14—2.15说明legacy和mean，2.20给LPIPS具体运算与有限例子，2.21限定判别器名义感受野，2.22固定范数比、归约与模块状态。仍为前两节35小节，不增加整章完成信用。论文/源码的非采用错误保留研究记录，不把正文变成上游全面故障清单。

9882b8逐段复读全部五个变更小节，c75498全文复读本笔记。随后给1.4/16.8的比较明确补上logvar=0和无额外样本权重，并在本笔记澄清定义加载与分支执行的差别。第一节正文保持，正式docs/labs未修改。

接下来先读LDM ddpm/ddim、实际Encoder/Decoder、attention、condition编码及所采用配置，追踪冻结、尺度、缓存、条件和采样入口，再写第3—8节、六题答案、Lab109完整设计与交互。其余获取文件的实际阅读状态仍为未读；尤其taming/models/vqgan.py虽已下载，不能写成已读。旧Datawhale无新增通读，主线/家族/带读/17编/最终公开范围保持，Goal active。
