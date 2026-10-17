# 1613：分类器引导原文与实现核查

日期2026-10-18。接续b60dfb30905906c286798588f8ade5e10c61550f，9147a3核对HEAD及本批两个未提交采集文件。Goal active；1503—1514独立审阅已在application-independent-review-acceptance-v1.json接收，22a9c6复核制作流水中四原报告/六补充、11项关闭记录，不重复派审。本文属于1613第五节的研究制作，不是正式章节验收。

## 来源与实际范围

采用Dhariwal、Nichol《Diffusion Models Beat GANs on Image Synthesis》NeurIPS2021正式15页及补充30页，共45页。获取脚本`../acquire-latent-image-guidance-v1.py`、清单`../manifests/multimodal-latent-image-guidance-v1.json`，49c13f启动/62632会话、e6f6f6终态exit0；15源文件取得，未下载权重/数据。网页初次双引号正则未找到链接，216dda用HTMLParser取得真实公开链接；网页工具补充链接曾返回错误，普通公开PDF获取成功。清单的acquired_not_read是获取时状态，实际阅读由本笔记及ledger另记。

- [正式15页](https://proceedings.neurips.cc/paper_files/paper/2021/file/49ad23d1ec9fa4bd8d77d02681df5cfa-Paper.pdf)：2955704B，SHA256 a5952286ac4e028b290191c9bdb0246d2fc825c865705e5216685c56180ec0b9。
- [补充30页](https://proceedings.neurips.cc/paper_files/paper/2021/file/49ad23d1ec9fa4bd8d77d02681df5cfa-Supplemental.pdf)：37225761B，SHA256 f6485ea50a544c44385a7c5d8879698c85ff47c5cc0a1784955b9e60a092f6f2。
- guided-diffusion固定22e0df8183507e13a7813f8d38d51b072ca1e67c；LDM固定a506df5756472e2ebaf9078affdde2c4f1502cd4。源码阅读另在下方逐项登记，不将取得11个文件当作已读。
- 旧LDM47、VAE14、CFG14、VQ47、LPIPS14页与旧机制检查只沿用，不重复计算。本批没有新增Datawhale唯一全文。

正式页逐页文本和页图全部实际阅读：df5bb6页1—3，5299f8页4—6，2dc1ef页7—9，783000页10—12，37c088页13—15。补充PDF内部页1—30对应印刷页16—45：22a9c6页1—3，76d2cb页4—6，38f4ea页7—9，3a3189页10—12，ad6b38页13—16，53e160页17—20，8b2985页21—25，d010f5页26—30。各批均实际展示文本与每张页图；没有把只有标题的样本网格页略过。包括79条参考文献和checklist，阅读引用条目不等于通读79篇论文。

## 正式15页逐页观察

| PDF页 | 教学观察、技术问题与采用边界 |
| --- | --- |
| 1 | 512示例是选取展示；3.85结果含上采样组合。25次前向的说法不能覆盖分类器反向和两阶段全部成本。 |
| 2 | 架构改进与保真度/多样性控制分开。DDPM与Langevin有分数匹配联系，不把有限步递推直接称为同一算法。 |
| 3 | 采样改进与学习方差/混合目标联系；比较FID需同参考集合和评估实现。更深模型按训练步可能占优，按墙钟可能变差；每头32和64通道选择取决于比较尺度。 |
| 4 | 表1/2部分项是相对基线的差值，不是负FID。AdaGN论文缩放与代码(1+scale)参数化需对应。分类器训练输入带时间对应的噪声，普通干净图分类器不能直接代替。 |
| 5 | Algorithm2输入列s，噪声修正式未显式写s；算法1有sΣg。噪声修正是减去sqrt(1-abar)乘分类器梯度。类别置信度接近100%并不保证图像质量。幂次分类器的归一化常数需区分对固定类别的图像密度归一化与每个x上的标签归一化，后者随x变化。 |
| 6 | 表3无条件基模FID26.21，加引导1为33.03、10为12.00；有条件基模10.94，引导1为4.59、10为9.11。更强引导并非单调改善，IS/precision与recall存在权衡。 |
| 7 | 表4外部报告、双分辨率、拒绝采样及不同步数的脚注要保留。512下25步8.41对8.43不是相同算力实验。 |
| 8 | 图4与表5分开：只在低分辨率阶段加引导，上采样另一个模型；各250步不能合称整条生成仅250次网络调用。 |
| 9 | 5—20倍单次前向延迟是当时模型/实现比较，不作为当前资源实测。没有显式latent是2021像素模型语境；CLIP noisy guidance在此是后续想法，不是已训练文字模型。 |
| 10 | 结论及参考1—13全部读过；历史优势需保留评估设置，不能推广成2026年所有任务排序。 |
| 11 | 参考14—34区分VQGAN、DDPM等来源；公开模型链接不是本轮下载记录。 |
| 12 | 参考35—55包括Improved DDPM、图像缩放评测和CLIP；旧Improved DDPM已读记录不能替代本篇ADM。 |
| 13 | 参考56—76中2019 score论文年份标法与正式会议不同；本书沿用已核NeurIPS2019原来源，不据引用年份重造历史。 |
| 14 | 参考77—79页仍实际查看；THOP是运算估计工具，不等于GPU耗时实测。 |
| 15 | checklist明确没有多随机种子误差条，原因是计算昂贵；不补造统计显著性。开头说明未找到数据集官方许可，后面资产项勾选不能当作数据使用条款已经查明。 |

## 补充30页逐页观察

| PDF页（印刷页） | 教学观察、技术问题与采用边界 |
| --- | --- |
| 1（16） | 图5架构消融用10k而非50k样本FID，横轴墙钟小时；图6的截断/引导分别扫参，不能拿散点网格当同一随机种子对照。AdaGN表6对15.08/13.06是特定实验。 |
| 2（17） | 表7每V100秒吞吐是作者实验，理论上限按120TFLOPs假设；优化还改变单卡batch，非只替换算子。表8提前停训与完整训练的费用不同。 |
| 3（18） | 表10把生成器与分类器训练成本分列；TPUv3到V100的换算是作者粗略假设。看页图才能正确关联表格列。256组合329+30=359；与旧LDM转引表出现的349不混用。 |
| 4（19） | DDPM公式复述：累乘下界写s=0但前文干净x0/加噪从1开始，本书统一索引。式8是负对数似然的上界形式，不能称正log likelihood下界本身。β与后验β的上下界表述不扩成任意数据、任意观测的逐点条件方差定理。 |
| 5（20） | 式14—30从噪声过程不依赖标签推出边缘过程不变；积分y在离散分类时应读为求和。关键是条件独立结构，不是把所有条件都随意删除。 |
| 6（21） | 式41—46精确条件反向为q(xt|xt+1)q(y|xt)/q(y|xt+1)。分母对待采样xt是常数，但依赖给定xt+1；不能在别的求导变量下同样丢掉。 |
| 7（22） | D2在均值μ处线性化log classifier，并忽略相对Σ逆矩阵较小的曲率，配方得到μ+Σg。这是近似，有限大步/强引导会破坏。实际算法在当前噪声输入取梯度，与均值处推导不是逐字相同。D3通过score=-epsilon/b得到负号修正；神经网络预测仅近似真实score。末端高噪声近似条件无关也是假设。 |
| 8（23） | 图7仅检查少量生成图的Inception特征近邻，不能证明全模型不记忆；正文的绝对措辞不采用。图8固定各行噪声、扫0—5.5强度，部分图变化大、部分小，支持控制变量式展示。 |
| 9（24） | 图9猫/马/卧室三类，左GAN、中ADM、右训练样本；卧室基线是StyleGAN而非所有行都StyleGAN2。目视丰富不等于定量覆盖证明。 |
| 10（25） | DDIM反向积分只近似反演，作者发现249次比250次重建好；这不是双向有限步严格可逆。这里latent是初始噪声，不是LDM压缩潜空间。图10a外侧真图与内部重建端点需区分。 |
| 11（26） | 图10b/c分别分类器1与2.5，较强时重建形状/颜色偏离原图，不能把重建差全归于自动编码器。cosθ/sinθ混合也用于类别embedding和log probability。 |
| 12（27） | 降低每步随机噪声与除epsilon的两种temperature操作都没有显著改善本实验指标；图11横轴是1-temperature的对数，不是temperature。图12温度0.98下平滑/模糊，不能直接等同CFG或LLM温度。 |
| 13（28） | 50k生成/完整训练集FID，precision/recall用50k/10k且K3；不同指标分母不同。没有在送入Inception图之前再resize不代表图内没有resize。FP16运算同时保留FP32权重/EMA/优化器；原生DDIM25与250的间隔规则不同。 |
| 14（29） | 表11—14逐表看图核列：训练均1000步，64用cosine，其余linear；256采样强度250步1、DDIM25步2.5。各分辨率、分类器和上采样器不同参数量，不能合成一个默认配置。 |
| 15（30） | 五段250步调度90/60/60/20/20在卧室上选择后用于马/猫，搜索本身有成本。它改善FID但未完全达到1000步；sFID/precision/recall不能全称同步改善。举例250/0/0/0/0超出单段200个唯一时间点，实际respacing是否接受要看代码。 |
| 16（31） | 图13为512最优组合的六类示例；网球行也有狗与罐头，按目标类别展示不意味着整图只含目标物。 |
| 17（32） | 图14是同一512最优组合的另六类；汉堡、喷泉、气球等存在构图变化，但选定类别网格不是总体随机抽样证明。 |
| 18（33） | 图15明确是困难类别，巴松、双人车、店招有形状/文字问题；整体FID3.85不能保证复杂关系或文字正确。 |
| 19（34） | 图16改为512直接引导250步/scale4/FID7.72，不再是3.85的两阶段条目。 |
| 20（35） | 图17沿用直接引导配置；列出同类多张只能支持视觉观察，不另造人评得分。 |
| 21（36） | 图18被作者标为最优512模型随机样本，包含多类和截断构图；与前面的按类挑选网格区分。 |
| 22（37） | 图19随机512直接引导，配置250/4/7.72；不因同为512就合并前页来源标签。 |
| 23（38） | 图20最优256组合标FID3.94，十二类横排；不能把它替换成正文单阶段4.59。 |
| 24（39） | 图21单阶段256/250/scale1/FID4.59，包含形状/颜色瑕疵，未给逐图正确标签。 |
| 25（40） | 图22为256/DDIM25/scale2.5/FID5.44，步数和强度都变；不是只减少步数的单变量比较。 |
| 26（41） | 图23最优256随机样本，FID3.94是整个评估集统计，不是64张网格直接计算。 |
| 27（42） | 图24随机256/250/scale1/FID4.59，与前页比较只作定性，不推断每类胜率。 |
| 28（43） | 图25卧室1000步/FID1.90；可见类似文字/水印的纹理，低FID不等于语义正确或没有训练分布痕迹。 |
| 29（44） | 图26马1000步/FID2.57，含多马、骑手及复杂肢体；不把类内多样展示等同于完整recall指标。 |
| 30（45） | 图27猫1000步/FID5.57，照片风格、水印状纹理及结构瑕疵并存；保留随机样本展示而非只看优选图。 |

## 已有LDM README本次补读

`implementation-v1/ldm/README.md`全文362行：bd7e4a读1—170，903928读171—362。只完整读Markdown文字/代码/表；外链图/GIF/Colab没有逐一打开，不称图文及配套教程全部完成。

April2022新闻的class CFG FID3.6与model zoo旧ImageNet分类器scale10结果7.77/15.82属于不同权重和路径。约两倍加速是作者当时合批实现说法，不是本机计时。July RDM使用检索CLIP特征/额外数据库，与普通BERT文本扩散不同，依赖和大文件均未取得。txt2img-large的scale5/50步/eta0只是示例；超出256的卷积采样写sometimes，不保证任意尺寸控制。inpainting有独立模型脚本。数据说明中的自动下载/解压会在实例化时触发，后续Lab不默认运行。训练命令的Churches vq-4等名称与本批固定真实KL配置不同，以实际已读配置文件为准。AE zoo的rFID与生成FID分开；代码credits也不能代替被引用仓库的完整阅读。

## 代码与Notebook的实际阅读

下表路径均相对guidance-v1。源码8文件2375行、README176和LICENSE21行，共10文件2572行全部读过；另加前述已有LDM README362行。Notebook不拿JSON/base64行数冒充源码行数，单独记13单元及一张嵌入输出图。

| 相对路径 | 完整行范围 | 具体观察与采用边界 |
| --- | --- | --- |
| guided/LICENSE | 1—21 | MIT文字完整读过；原件留缓存，不把代码许可当作ImageNet/权重许可。 |
| guided/README.md | 1—176 | 分开条件/无条件基模、分类器强度、两阶段上采样；250与ddim25不只是use_ddim不同。128的示例scale1与论文最佳1.25不相同，不能混称最优配置。README文字无新增示例图。 |
| guided/scripts/classifier_sample.py | 1—131 | cond_fn在enable_grad内detach输入，对log_softmax选定类求和后只求输入梯度，再乘scale；eval不等于无输入梯度。class_cond决定基模是否收到y，分类器始终收到y。scale0仍会前向/求导；DDPM/DDIM通过不同sample_fn分派。all_gather后截num_samples，不等于每卡各自保存不重复数据。 |
| guided/scripts/classifier_train.py | 1—226 | 默认noised、uniform时间，q_sample输入CE；microbatch按子batch/整batch大小缩放，训练microbatch未使用no_sync。sample返回的importance权重被丢弃，改成非uniform时不能宣称保持原uniform风险。训练时间直接传sub_t，若改respacing/rescale需重新核，不能默认自适应。保存模型/优化器不是完整RNG恢复协议，零迭代终态还可能没有step；本章不采用原驱动作为完整恢复实现。 |
| guided/guided_diffusion/respace.py | 1—128 | 分段round与ddim整数步长不同；容量不足明确拒绝。构建新beta保留选中累积alpha，wrapper把紧凑索引映回原时刻并可缩放；去噪器与cond_fn使用相同wrapper。ddim异常文案显示num_timesteps而非desired_count，不能据异常文字判断实际请求。 |
| guided/guided_diffusion/script_util.py | 1—452 | defaults的class_cond=False和learn_sigma=False不是论文各模型配置；构造器将attention的像素分辨率转下采样率。learn_sigma时输出6通道，分类器1000类；模型输出x0/eps、方差与loss选项独立。自定义channel_mult用int解析，不把默认512的0.5字符串假设能原样传入。 |
| guided/guided_diffusion/gaussian_diffusion.py | 1—908 | condition_mean用variance乘gradient且float32；condition_score从pred_xstart重建eps后减sqrt(1-abar)梯度，再算x0/后验均值，没有再次clip。DDIM走condition_score、随机DDPM走condition_mean；两者有限步系数不同。schedule数组float64提取后float32。t0是第一加噪步，最终随机项mask0；eta0仍调用randn消耗随机流。learned-range没有显式clamp输出，不能保证严格处于方差区间。训练VLB的均值分支detach、方差学习与MSE相加；NLL/KL以bit每维记录，不把函数名lower-bound误读为正loglikelihood。 |
| ldm/ldm/models/diffusion/classifier.py | 1—267 | 设计意图是冻结潜扩散后对其get_input所得潜变量分类，类别/分割路径不同，优化器只含分类器。当前get_x_noisy却访问use_continuous_noise并给q_sample传continuous_sqrt_alpha_cumprod；61a712核同固定提交ddpm只定义q_sample(x_start,t,noise=None)，未找到对应连续属性/方法。记录静态接口缺口，不宣称当前训练入口已跑通；不扩成整个仓库不能使用。 |
| ldm/scripts/txt2img.py | 1—165 | scale!=1时实际编码空字符串，条件/空条件传DDIM，shape写死4,H//8,W//8；未校验8整除。load helper先model.cuda，后面的CPU设备选择不能消除这个前置调用。strict=False默认不显示missing/unexpected，不当完整权重匹配证据；没有seed参数。PLMS仅看到入口，未读实现。 |
| ldm/scripts/inpaint.py | 1—98 | mask阈值0.5，1表示生成区域；先在[0,1]图上置零后全batch映到[-1,1]，mask也映为±1。条件编码masked_image后拼缩小mask；最终(1-mask)原图+mask预测保证相应像素来自原图。不是观测梯度引导。未显式model.eval、权重torch.load未map_location；完整模型兼容仍待，不直接承诺CPU可运行。 |

阅读工具：329d94读许可/README/采样全文；2cd80e读分类器训练与respace全文；2cefcc读gaussian1—260和script_util1—210；3833d7读gaussian261—530和script_util211—452；96f05c读gaussian531—908；cbe124读LDM三源码全文。只加载或静态阅读的路径不等于全部执行。

Notebook由61a712逐一显示全部13单元的Markdown/代码及保存文本输出，未执行单元。e37b03将唯一image/png解码到忽略缓存并实际查看，1550×1034，3118129B/SHA256 eb978df8cfdd6fa8f18159551dcba94cac28d383d63023a0324b5b8b79304bf7。四行分别对应作者设置的类别25/187/448/992，各六样本；图像结构与文字对应，但不是本轮生成。安装输出有历史依赖冲突，保存日志日期2022-04-03/K80和37秒每组不能写作本机测量。cell11以编号1000构造空条件、scale3、20步/eta0、潜形状3×64×64；配置1001类与该入口相互对应。下载约1.7GB、无固定commit克隆/安装命令仅读，没有运行；Notebook仍不足以证明权重具体训练时的条件丢弃概率。空cell12也查看到。

## 首次有限检查与第五节

dc1e5e首次运行`../check-latent-image-guidance-v1.py`，7项通过；结果`../latent-image-guidance-check-v1.json`冻结。原AST函数仅加载采用定义，手工标量/常数预测器/时间记录器不是完整图像模型。无权重、数据、GPU、优化器步或完整采样链。原helpers把部分数组显式转float32，检查允许1e-6误差，独立纯标量用1e-12。

1. 二分类sigmoid在log3、power2：未标签归一化的log梯度0.5，标签归一化后概率0.9/log梯度0.2，缺少的归一化导数0.3。
2. 原cond_fn用手工二分类logits，外层no_grad内局部输入求导，两样本梯度均0.5；求和无batch除数，外部输入和分类器参数没有累积grad。
3. 原condition_mean与condition_score：betas(.1,.2,.3)、索引1、abar.72、梯度.5，均值位移约.0357142945（手算1/28）；eps位移−.2645751238；改eps再算后验均值位移.1118033876，有限步系数确实不同。
4. 原condition_score在预先clip的x0=1之后给出1.164991572，证实没有再次clip。
5. 原space_timesteps的10→5：分段法[0,2,4,7,9]，ddim5为[0,2,4,6,8]；补充的250/0/0/0/0例子被真实容量检查拒绝。
6. 原SpacedDiffusion选原索引[0,2,3]，紧凑索引1映原2；四训练步并rescale时，去噪器与分类器都收到500，累计alpha.504。
7. 原创观测链z=.5、a=.8、b=.6、epsilon=.4z、latent scale.5、D(u)=2u、target2.5：前向1.9，完整梯度2.28，停止epsilon梯度后3.0；前向相同不代表反向一致。

首次工具输出有PyTorch警告：比较辅助函数把requires_grad Tensor转换为float。它出现在标量断言，不参与被测梯度构造；7项仍实际通过。保留警告与原源身份，不为消掉警告重跑或覆盖结果。

第五节21小节已写入course-candidate：Bayes/两类引导、噪声负号与均值近似、两种归一化、丢条件训练/边缘期望、gamma与原文w换算、瞬时幂次不等于终态、双路计算、空条件/时间映射、观测链/导数近似、修补/clip/评价。使用gamma避免与潜尺度混淆。既有24/27等算例只引用冻结结果，不重新执行。bca66f首次严格静态538公式/119显示式、89小节/5表/24来源零warning，前四节正文保持；v1结果保留。67e3cb与1c5e82分段全文复读第五节及整份研究笔记后，为观测链补正尺度/方差和条件独立假设，最终以v2静态绑定为准。这是作者自审，不是第二人独立审阅。

## 仍未完成

实际LDM main训练驱动、数据预处理、setup及taming/models/vqgan仍待实际采用核查；完整训练中的空条件来源不能由采样入口替代。第6—8节、六题、Lab109完整设计/目录、交互、正式1613及整书最终公开验收都未完成。保持17方向/家族/精读/Datawhale全范围和持续私有备份。
