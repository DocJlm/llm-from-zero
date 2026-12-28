---
{
  "id": "paper-hunyuan-dit",
  "title": "读HunyuanDiT：长提示怎样进入图像，评价怎样回到数据",
  "description": "从双编码、长跳连和位置网格读到数据反馈与评价分母。",
  "kind": "paper",
  "part": "图像生成与条件编辑",
  "order": 153,
  "sourceChecked": "2026-10-24",
  "prerequisites": [
    {
      "id": "course-unified-multimodal",
      "title": "理解和生成，究竟共享了什么",
      "link": "/zh-cn/course/16-multimodal/unified-multimodal"
    }
  ],
  "related": [
    "model-hunyuan-image",
    "paper-hunyuan-image30",
    "lab-preserve-edits",
    "course-image-diffusion",
    "course-latent-image-generation",
    "course-diffusion-transformer",
    "course-flow-matching"
  ],
  "sources": [
    {
      "title": "HunyuanDiT报告v1",
      "url": "https://arxiv.org/abs/2405.08748v1",
      "version": "2024年25页报告；与仓库v1.2分开"
    },
    {
      "title": "HunyuanDiT固定源码",
      "url": "https://github.com/Tencent-Hunyuan/HunyuanDiT/tree/bf37693476a86e281006173ddd364debbb3c3624",
      "version": "按采用范围核文本、注意力、位置与预测目标"
    },
    {
      "title": "HunyuanImage 2.1固定源码",
      "url": "https://github.com/Tencent-Hunyuan/HunyuanImage-2.1/tree/307df8801d176740dafb67b2872c831cb9362cf9",
      "version": "基础与细化VAE、输入重排、文字及采样"
    },
    {
      "title": "HunyuanImage 3.0报告v3",
      "url": "https://arxiv.org/abs/2509.23951v3",
      "version": "2026-06-26修订，17页"
    },
    {
      "title": "HunyuanImage 3.0固定源码",
      "url": "https://github.com/Tencent-Hunyuan/HunyuanImage-3.0/tree/6e9113a692a27a0751d82aba3b2015a876646c03",
      "version": "主干、位置、打包、采样；可选Taylor缓存未采用"
    }
  ],
  "originalTitle": "Hunyuan-DiT: A Powerful Multi-Resolution Diffusion Transformer with Fine-Grained Chinese Understanding",
  "originalUrl": "https://arxiv.org/abs/2405.08748v1"
}
---

# 读HunyuanDiT：长提示怎样进入图像，评价怎样回到数据


## 1. 一句有六个条件的话

“白色桌上放两个蓝杯子；左边杯子高，右边杯子矮；后面有一把红椅子。”我们先把它拆成对象、数量、颜色、相对位置和大小。模型即使画出了杯子和椅子，也可能把颜色交换、数量加一，或者弄反高矮。

论文的细粒度提示问题就在这里：如何让较长描述中的限制进入生成过程，而不是只留下几个最显眼的名词。读者应先看哪些条件能被独立核对，再看文本编码器和数据工程如何帮助。

## 2. 两种文本表示如何合在一起

报告使用CLIP与mT5。设两路输出为长L1、L2，宽d1、d2的矩阵。对第二路做投影，使宽度与第一路可兼容，再沿长度得到(L1+L2)×d的序列。图像块通过交叉注意力读取这些特征。

若我们把两个编码器比作两本笔记，投影统一每条笔记的格式，长度拼接保留两本的条目。沿通道拼接则要求明确每行怎样一一对应，不能把两个不同分词序列当作天然对齐。

固定代码默认L1=77、L2=256，投影后宽1024，所以交叉注意力收到333个位置。原文件一处“205”的旧注释不能替代这个形状计算。短句剩下的填充位置用可学习向量替换，并没有从交叉注意力中移除。原始mT5特征还单独进入无掩码的AttentionPool，形成全局条件。因此“拼接前处理了填充”与“所有分支都不受填充影响”不是同一结论。见[文本投影与forward](https://github.com/Tencent-Hunyuan/HunyuanDiT/blob/bf37693476a86e281006173ddd364debbb3c3624/hydit/modules/models.py)。

报告的消融支持它在该实验设置中选择双编码和长度拼接。不要把这句话扩大为“任何模型加第二个编码器都会提升”；消融本身有模型大小、数据、步数和评价条件。

## 3. DiT块与长跳连各做什么

输入图像经过VAE和patch划分，成为一串连续视觉特征。块内的自注意力沟通图像区域，交叉注意力读文字，前馈网络更新表示，时间步条件告诉网络当前处在怎样的去噪阶段。

深层长跳连把前面层的信息送到后面层。它与U-Net编码器—解码器的联想有关，但这里不能据“encoder/decoder”字样直接画出空间分辨率阶梯。读图7时应跟踪实际表示尺寸，区分深度方向的连接与空间方向的缩放。

源码把早期隐藏状态与当前状态沿通道拼接，归一化后再线性投影回原宽度；这一步不缩小图像网格。40层配置保存19份、取出19份，中间还有两层；不是机械地前20层存、后20层取。注意力内部则先做Q/K线性投影，按头归一化，再应用RoPE。图像自注意力旋转Q和K，读文字的交叉注意力只旋转视觉Q，不能给两条分支画同一位置处理图。见[注意力实现](https://github.com/Tencent-Hunyuan/HunyuanDiT/blob/bf37693476a86e281006173ddd364debbb3c3624/hydit/modules/attn_layers.py)。

报告还使用v-prediction。这里的v必须结合扩散参数化定义，不能因为字母相同就当成flow matching线性路径的速度。两套目标之间的关系需要噪声日程和变换公式，不由名字决定。

令干净数据为x₀、标准噪声为ε，当前状态为xₜ=aₜx₀+σₜε，且aₜ²+σₜ²=1。该参数化定义vₜ=aₜε−σₜx₀，于是x₀=aₜxₜ−σₜvₜ。代回去，两个混合项抵消，剩下(aₜ²+σₜ²)x₀。这是可直接检查的反解。线性flow路径xₜ=(1−t)x₀+tε的速度则是ε−x₀；它们用的系数与路径不同，不能直接互换训练标签。

<ImageLatentPathLab initial-route="dit" />

$$
x_t=a_tx_0+\sigma_t\epsilon,\quad v_t=a_t\epsilon-\sigma_tx_0,\quad x_0=a_tx_t-\sigma_tv_t.
$$

## 4. 长方形为什么不能两轴各拉满

假设训练参考坐标长度S=8，而当前图像块高h=4、宽w=2。论文在h≥w的情况下让两轴共用S/h的尺度：

u(i)=S/2+(S/h)(i−h/2)，v(j)=S/2+(S/h)(j−w/2)。

按论文的一基索引i=1…4、j=1…2，纵轴是2、4、6、8，横轴是4、6。两轴相邻位置都差2，短轴位于参考区间中部。若横轴单独按宽度拉伸，就会变成4、8；相邻横向间距翻倍，长宽几何被改写。

这个例子还提醒我们检查索引约定。固定源码先按比例缩放并取整，计算居中裁剪边界，再用不含右端点的零基等距网格。上述整比例例子的纵轴是0、2、4、6，横轴是2、4，与论文一基例子各差2。

但不能把所有长宽比都归结为同一个偏移。S=8、h=5、w=3时，短边先四舍五入为5，再居中裁剪；代码的横轴是2、11/3、16/3，而把论文连续公式直接改成零基后得到1.6、3.2、4.8。差值并不恒定。若只是对自注意力的Q、K施加同一个坐标平移，旋转内积可保持；在只旋转视觉Q的交叉注意力中，没有相同的抵消条件。小数值对照覆盖了这两种情况。见[位置网格](https://github.com/Tencent-Hunyuan/HunyuanDiT/blob/bf37693476a86e281006173ddd364debbb3c3624/hydit/modules/posemb_layers.py)。

$$
u(i)=\frac S2+\frac Sh\left(i-\frac h2\right),\quad v(j)=\frac S2+\frac Sh\left(j-\frac w2\right).
$$

### 两支箭头一起转，哪一个分数会变 {#rotate-together}

先看[图 7 和式 2](https://arxiv.org/pdf/2405.08748v1#page=8)。把上例短轴的两个位置从 2、4 改成 4、6。坐标都加了 2，能不能把这个差别忽略掉？

用一对二维向量来试。让查询和键起初都指向右边，长度都是 1。为了方便画图，规定坐标每增加 1 就逆时针转 45 度。下面只算点积，暂不加缩放或 softmax。

- **图像读图像。** 坐标为 2、4 时，查询朝上，键朝左，点积为 0。坐标变为 4、6 后，查询朝左，键朝下，点积还是 0。两支箭头始终相差 90 度。
- **图像读文字。** 保持文字键朝右，只把图像查询从 2 移到 4。先前朝上，点积为 0。现在朝左，点积变成 −1。

设共同追加的旋转为 $R$。旋转满足 $R^\top R=I$，因此 $(Rq)^\top(Rk)=q^\top k$。如果只旋转查询，式子里就只剩 $q^\top R^\top k$。这解释了为什么换坐标原点前，还要看键有没有跟着转。这里的 45 度是手算取值，真实模型为不同维度对分配不同频率。

## 5. 描述、数据分类和评价组成一条反馈流程

描述重写会利用图像、原始caption与辅助标签。标签提供具体对象、风格或知识，但也可能错误；看图8时要关注核对步骤，而不是把“补了更多词”当成“有了更多真实信息”。

数据被组织成不同质量与用途的层次：大规模图文对支持基础对齐，进一步筛选和重写支持生成训练，更精细的数据支持后续调整。报告的铜、银、金是管线分工，不是我们独立给每个样本完成了质量鉴定。

convoy把类别采样、训练、评价和来源优先级连接起来。比如模型总把左右杯子的高矮弄反，就可以检查相对关系类样本与描述。与此同时，反复据同一评测集调数据会让它成为开发反馈；最终泛化仍需要另留冻结测试集。

## 6. 对话不是DiT自己读完全部聊天

多轮系统先由另一个多模态语言模型组织提示，再交给绘图模型。用户说“把后面的红椅子改成绿的”，上游模块应保留杯子数量、高矮和左右关系，仅修改目标条件。

论文用draw/switch等机制区分继续绘图与改变主题，并通过样本构造学习交互。固定随机种子、尽量少改提示，是保持画面连续的工程约束；它们不保证所有未提及的像素完全不变。对话示例中保留了整体构图，同时细节仍会变化。

因此实验记录应同时保存原始请求、改写提示、种子、生成器设置和输出。只留下最终图片，就无法知道变化来自提示扩写还是绘图采样。

## 7. 59分怎样算，哪里还不能重建

报告依次聚合评价员、提示、二级类别和一级类别。它的例子把一级得分70%、80%、90%按0.3、0.5、0.2加权，得到79%。这不是将所有投票不分组地混在一起。

用一个反例就能看出区别：第一类只有1条提示并通过，第二类有9条提示且都没通过。两类等权时是(100%+0%)/2=50%；所有提示池化时是1/10=10%。

附录列出的七项外部类别权重加起来是90%，另有10%内部多轮。若七类每类都是80%，按原权重相加得72%；把七类重新归一则得80%。报告没有充分交代外部比较去掉多轮后怎样处理这个归一化，因此不能凭表格唯一重建所有总分。

主表还分别列文本一致、伪影、清晰度、美学等维度，Hunyuan的overall是59.0，并非四维均值。主比较的1.5B与消融的0.7B/COCO256设置也不同。看消融曲线可以讨论某设置中的训练趋势，不能把曲线转写成没有公开的训练日志。

## 8. 六个检查问题

<details class="check-question"><summary>1. 双编码的两个L不一样，沿通道拼接缺什么？</summary>

缺行对应关系；长度拼接的语义不同。

</details>

<details class="check-question"><summary>2. 长跳连是否意味着图像每过几层就变小？</summary>

不意味着，应检查实际张量尺寸。

</details>

<details class="check-question"><summary>3. S=8、h=4、w=2时短轴为何是4、6？</summary>

两轴用同一缩放S/h，短轴居中；使用论文一基索引。

</details>

<details class="check-question"><summary>4. 保持随机种子是否保证未修改对象逐像素不变？</summary>

不保证；提示条件和网络更新会共同影响全图。

</details>

<details class="check-question"><summary>5. 两类别样本数1和9时，类平均能否直接当样本平均？</summary>

不能；50%与10%的反例可复算。

</details>

<details class="check-question"><summary>6. 能否从七项90%权重推断作者外测总分计算必然错误？</summary>

不能；缺少归一化说明应标未知，而非替作者补公式或判错。

</details>

继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。
