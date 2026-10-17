# DDPM正式原文、补充与采用代码阅读

2026-10-17。接续正式1611之后的连续图像扩散单元，暂拟1612。此次是实际阅读；下载清单与阅读状态分开保存。论文原件、逐页文字和PNG位于`.references/multimodal-image-diffusion/ddpm-v1/`，不上Git。

## 版本与实际范围

- [NeurIPS2020正式正文](https://papers.nips.cc/paper_files/paper/2020/file/4c5bcfec8584af0d967f1ab10179ca4b-Paper.pdf)：12页，包括第9页结论/影响/致谢及第9—12页参考文献；全部文字与页图已读。
- [同版补充](https://papers.nips.cc/paper_files/paper/2020/file/4c5bcfec8584af0d967f1ab10179ca4b-Supplemental.pdf)：13页，印刷页13—25；全部文字、图表及页图已读。共见正文图1—8、补充图9—19，表1—4、算法1—4和式1—26。参考文献列表被读到，不意味着列表中的72篇已逐篇阅读。
- [作者仓库](https://github.com/hojonathanho/diffusion/tree/1e0dceb3b3495bbe19116a5e1b3596cd0706c543)：固定提交`1e0dceb3b3495bbe19116a5e1b3596cd0706c543`（提交元数据2020-06-22）。完整静态读README、requirements、`diffusion_utils_2.py`、`models/unet.py`、`nn.py`、`utils.py`、`scripts/run_cifar.py`、`tpu_utils/datasets.py`；`tpu_utils/tpu_utils.py`仅1—235、390—515行。另一个`diffusion_utils.py`只取得，尚未读，不把它与后缀2的实现混算。
- 代码未导入、未安装TensorFlow1.15、未下载模型/数据、未运行作者训练/采样/指标。根目录没有独立LICENSE文件，已保存完整树身份；不据公开可浏览推断代码许可，本书先用原创公式实现，不把原代码复制进交付目录。
- 旧`systems-diffusion-primary-crosscheck.md`只核arXiv v2第2—3页公式。它与本次正式版范围分别记录，不能把旧局部核查当旧全文。旧Datawhale `systems-batch15-cookbook08/10.jsonl`中两Notebook/两辅助代码的已读状态沿用，本轮只读其台账，未再次宣称通读这些原件。Notebook保存图像仍有未视觉审校项。

取得16原资产共100147764B。第一次默认`pdftotext`编码导致UTF-8读取失败，原脚本/失败/提取文件均保留；显式`-enc UTF-8`后在本地完成，不重复下载。PDF中嵌入的LaTeXiT元数据导致第2页文字包含base64及巨量空白，阅读辅助文本只去这些标签、压缩横向空白；原抽取不改，公式以页图核对。

## 前向、后验和生成必须分开

式1定义的是从标准高斯起点向数据走的模型联合分布；式2定义训练中已知的前向加噪链。二者在图2的箭头方向相反，不能把从原图加噪到噪声的视频倒放，就当成训练好的生成模型。

式4的均值系数是`√alpha_bar_t`，条件方差是`1-alpha_bar_t`。因而采样时标准高斯前必须乘标准差`√(1-alpha_bar_t)`。把方差直接当噪声乘子会把实际方差再平方。每次噪声独立与均值系数相乘共同给出闭式边缘；一次抽到任意t不等于同一噪声在所有t上构成原Markov联合轨迹。

式6—7计算`q(x_{t-1}|x_t,x_0)`：已知干净样本后是可解高斯。生成时没有x0，真正的反向条件`q(x_{t-1}|x_t)`一般需对可能原样本混合，不会自动保持一个高斯。正文关于小beta的条件需保留，不能把有限大步的高斯近似宣称为任意分布的精确逆。

式7的系数须完整讲清：

\[
\tilde\mu_t=
\frac{\sqrt{\bar\alpha_{t-1}}\beta_t}{1-\bar\alpha_t}x_0+
\frac{\sqrt{\alpha_t}(1-\bar\alpha_{t-1})}{1-\bar\alpha_t}x_t,
\qquad
\tilde\beta_t=\frac{1-\bar\alpha_{t-1}}{1-\bar\alpha_t}\beta_t.
\]

第一个真实加噪步的`alpha_bar_0=1`，已知x0时后验退化在x0，方差0。这个边界不等于离散图像解码似然的尺度为0，也不等于网络已经知道真实原图。

建议用两组原创反例：对称双点分布说明同一噪声观测有多种可能原图，平方损失的最优预测是条件期望；平稳标准高斯数据说明正确反向方差可为beta而非带x0条件的tilde-beta。两例都用解析分布，不称模型实测。

## 损失的推导与删权重的含义

正文式3是负对数似然的变分上界。附录A式17—22通过贝叶斯改写和连乘消去得到先验KL、中间后验KL、最后解码负对数概率。必须把`t=1`单列；不能把条件后验零方差塞进一般高斯KL公式。

固定模型方差时，式8中不依赖参数的C可以忽略。式11把均值改写为噪声预测：

\[
\mu_\theta(x_t,t)=\frac1{\sqrt{\alpha_t}}
\left(x_t-\frac{\beta_t}{\sqrt{1-\bar\alpha_t}}\epsilon_\theta(x_t,t)\right).
\]

中间项因此带权重`beta_t² / [2 sigma_t² alpha_t (1-alpha_bar_t)]`。式14不是与原ELBO完全相等的MSE：它去掉时间权重，且t=1采用高斯密度×bin宽的近似，并忽略边缘与尺度因素。T固定时均匀抽时间的平均与时间求和还相差全局常数；报告loss数值前须说明sum/mean及维度分母。

平方误差训练的目标噪声是已采出的样本标签，但网络通常只能学习给定xt、t时噪声的条件均值，不能把“准确预测每次任意随机噪声”设成理论保证。条件score和边缘score也要分开；可由加噪混合密度求导解释`E[epsilon|xt]/(-sqrt(1-alpha_bar_t))`的关系，不能把单个噪声向量直接说成数据分布的score。

算法1每样本抽一个t和一份噪声训练共享网络，不需为每个原图存完1000步。算法2从新的xT开始，每个`t>1`再抽噪声；最后不加噪声。只固定xT不固定完整采样路径。去掉所有随机项也不自动成为DDIM，后者需要另读原推导。

## 数据尺度、解码和展示

正文§3.3将整数0—255线性映到[-1,1]。邻近值间距2/255；每个中间bin半宽1/255，两端延伸至负/正无穷。式13是对区间积分得到离散概率，不是把某点高斯密度直接当像素概率。采样末步展示均值与精确离散似然计算要分开。

作者`utils.py`112—133用tanh近似标准正态CDF，概率下限1e-12；本书若用`math.erf`做精确CDF对照，要说明实现不同，不能声称逐位复现作者近似。`tpu_utils.py`64—65及149行闭合从整数图到模型输入的归一化路径。

论文式15及图6/14画的是中途预测的干净样本xhat0，不只是中间噪声状态xt。图7与补充D把同一中间状态分叉，再抽后续噪声，说明共享起点仍可得不同图；图8/9的插值先扩散再混合。正式正文§4.4印出的混合式使用x0/x0'，但前后文及“latent”定义指向xt/xt'；教材必须自行写清实际混合对象，不照抄这个符号不一致。

## 论文结果所能支持的结论

表1原文无条件CIFAR10的Lsimple FID3.17是相对训练集，正文另报相对测试集5.24；它不是2026年的最新成绩，也不是本项目运行值。表2表明该论文设定下噪声参数化+简化目标改善样本质量，而标准变分界更利于码长；不能由一次消融宣称学习方差一概不稳定。

附录B给出CIFAR10约35.7M参数、batch128、800k步、Adam2e-4、T1000、beta从1e-4到.02、dropout.1、随机水平翻转、EMA.9999。正文和补充所列TPU训练/采样时间只属于作者环境，不能换算本机/新GPU费用或保证速度。其他分辨率的batch/lr/训练步不同；大Bedroom与小Bedroom的FID分别4.90/6.36，不能丢掉模型大小再比较。

附录B还说明最终实验各训练一次、沿训练挑最低FID检查点、用50000个样本；“±”不自动等于多次训练的不确定性。小train/test码长差与最近邻图是作者提供的过拟合分析线索，不是对所有样本无记忆的证明。图12的人脸近邻比较采用100×100裁剪；图15另列像素与Inception特征，两种距离可能选出不同近邻。

补充第1页明确渐进压缩只是概念证明：算法3/4依赖高维下不可行的最小随机编码过程，不是可交付压缩器。本书不把图5与表4的rate-distortion曲线写成本地压缩实验。

## 固定代码中的重要实现差异

1. `GaussianDiffusion2`代码t=0指已经加过一次噪声，对应论文t=1；`alphas_cumprod_prev=np.append(1,...)`提供干净边界。先用float64建系数，`_extract`再转换float32并广播成[B,1,…]。
2. 构造器允许beta≤1，但倒数系数在beta=1有奇异风险；`posterior_variance[1]`还隐含至少两步。教材有限合同可明确拒绝T<2及非开区间beta，不暗称原程序已拒绝。尚未运行边界观察。
3. `posterior_variance[0]=0`，相应log值替换为索引1。fixedlarge返回的variance数组与log数组在索引0可不相等；采样用的是exp(.5×log)，最后由mask取消新噪声，解码NLL仍需正尺度。两个字段不能混着解释。
4. eps/xstart路径默认先夹xhat0到[-1,1]，再算均值；这会改变未夹值的线性参数化等价关系。xprev分支的model_mean直接取网络输出，夹住的xhat0仅作附加返回，不会自动改model_mean。
5. `training_losses`先逐样本meanflat所有非batch轴，`run_cifar.train_fn`再对batch平均。MSE不启用clip，KL训练也显式clip_denoised=False。最后一步用离散decoder NLL，其他步用KL，再换算bits/dim。
6. `run_cifar`是无条件模型：y被置None，数据标签强制0、num_classes=1。不能据接口有y就说已实现类别条件或文本条件。sampling函数只利用dummy_noise的shape，实际初始噪声由noise_fn生成，传入一张固定dummy_noise不等于固定采样种子。
7. U-Net下采样各层2残差块，上采样各层3块并消耗skip；16×16位置有attention，中间最低分辨率还有无条件attention。时间嵌入经MLP后加到残差块的卷积间，group norm的temb参数本身未用。没有文本cross-attention。
8. `nn.default_init(scale=0)`实际用1e-10的方差缩放，并非严格全零。sin/cos时间嵌入的half_dim−1分母也有小维度边界，不在未核情况下推广任意宽度。
9. 原CIFAR入口默认grad_clip=1、warmup5000、fixedlarge、eps/mse；TPU封装实际传grad_clip/replicas并用CrossShardOptimizer。未阅读其底层梯度聚合实现，不能由命名断言与本书CPU/DDP全局裁剪逐位相同。训练入口没有把论文800k步传给封装，封装max_steps默认1e10；复现方案必须显式停点。
10. `datasets.py`训练repeat/shuffle，batch均drop_remainder；get_dataset的seed参数在这三类实际路径未传入。wrapper在求值恢复后调用seed_all，但本次未验证图构造/随机算子种子的最终效果；不得据有seed字样声称跨机器精确复现。
11. wrapper顶层会请求Inception图，故连简单导入也不作为无网络检查。当前只静态读。其dump_samples按ceil(N/batch)逐批写，旧合并截断逻辑已注释；若使用该分支须额外核最终样本数，不能把请求N自动当保存N。

## 本次可直接进入教材的内容

先用2×2黑白图与一维数值定义分布，再做一条有明确噪声的两步链，推到任意t边缘。随后用双点条件歧义和标准高斯平稳反向展示“去噪不是找回唯一原件”，再推后验、变分界和噪声目标。模型/训练/评价章节接到上述真实代码路径。引用原论文报告与原创算术分别标明，图像样本网格不复制到本书当自有产物。

完整章节尚未写成，DDIM/改进调度/score历史原文及下一单元潜空间/流匹配需要另行采用与阅读；此处未将作者相关工作列表扩成已读清单。
