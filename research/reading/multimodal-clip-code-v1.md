# 1603：CLIP同期推理代码与提示集成阅读

2026-10-13。采用官方仓库固定提交[`8cad3a736a833bc4c9b4dd34ef12b52ec0e68856`](https://github.com/openai/CLIP/tree/8cad3a736a833bc4c9b4dd34ef12b52ec0e68856)，选择规则是2021-07-25 UTC之前最后一个提交。它是历史推理参考，不宣称它就是论文训练所用提交；仓库没有随这些文件公开完整训练循环。

## 实際阅读范围

- README.md、model-card.md、LICENSE、requirements.txt、setup.py全文：03482a。
- clip/model.py的1–432行全文：f7de8d。
- clip/clip.py的1–221行及clip/simple_tokenizer.py的1–132行全文：8ae43f。
- 从固定提交的Git tree核出notebook路径（33e004），另外采集`notebooks/Prompt_Engineering_for_ImageNet.ipynb`，22个cell（0–21）的全部Markdown、代码与存储文本输出全文读取：9c9880。两个Jupyter进度条widget仅识别其MIME和文本表示，没有渲染成运行界面。1000类别及80模板列表已读，不代表逐类核对ImageNet标注正确性。
- 没有读另一份Interacting_with_CLIP.ipynb，没有下载BPE词表或模型权重，没有运行notebook的安装、下载、分词、预测或训练命令。旧输出是上游保存的历史输出，不是本项目实测。

8文件身份见`research/manifests/multimodal-clip-primary-v1.json`，另采notebook见`multimodal-clip-notebook-v1.json`；当前阅读身份见同名code ledger。

## 双塔表示的精确合同

1. `model.py:202–236`的ViT先用无bias卷积做patch投影，接class embedding和固定长度位置表，再`ln_pre`、Transformer、CLS的`ln_post`、`proj`。没有1602里那个检查点的位置插值路径；把任意宽高直接送进来不会自动得到正确可变位置编码。视觉宽度与共享投影宽度是两个概念。
2. `model.py:167–199`是pre-LN残差、4倍MLP、QuickGELU `x*sigmoid(1.702x)`；LN临时转float32，再还原dtype。代码没有显式设置LayerNorm epsilon，其数值取决于采用的PyTorch默认，不能未核依赖就补一个已验证结论。
3. `model.py:324–350`构建上三角负无穷的加性因果mask，文本经最终LN后取`text.argmax`位置，借助EOS在该词表中ID最高这一合同再做投影。这不是任意tokenizer通用的“取最后有效token”算法；手填token或改词表会破坏假设。零padding位在EOS之后被因果mask挡住，不等于这里另传了padding mask。
4. `encode_image`/`encode_text`本身返回投影后但未L2归一化的向量。`forward:354–368`才逐行归一化、`exp(logit_scale)`缩放，分别算图×文与文×图。两批数可不同，输出可为M×N/N×M；注释global_batch_size方阵不是强制校验，更没有自动all-gather。
5. 初始化`logit_scale=log(1/0.07)`；forward没有clamp。论文报告训练倍率限制100与推理实现是不同范围。README把forward写成余弦乘100过于简化，示例手算的固定100也不能冒充checkpoint真实倍率。真实协议应保存参数实际值。
6. 直接除范数未加epsilon或零向量拒绝策略。原创教学程序需明确有限数/零范数合同，不以“跟官方一样”掩盖无定义输入。
7. ResNet三个stem卷积+平均池，残差下采样使用平均池，末端注意力池把空间均值接在序列前面。这个历史版本attention query仍是全部序列，最后只返回第一项；不能倒用后来的仅一个query优化叙述当前代码。
8. `build_model:395–432`从state_dict shape反推视觉/文本参数，转换部分权重fp16，加载后eval；不是训练入口，也不凭README的一条示例完成全部论文复现。

## 输入、加载与版本差异

- `clip.py:71–78`依次Resize(n_px,BICUBIC)、CenterCrop、RGB、ToTensor、按CLIP三通道均值/标准差归一化。这与1602 ViT slow processor直接双线性缩放到指定H/W不同。torchvision/Pillow内部resize舍入及抗锯齿仍依赖版本，未来实际协议要钉住。
- `_MODELS`当时只有6款，不包括主文默认的ViT-L/14@336px；历史发布覆盖不能等同论文评估覆盖。下载器用URL倒数第二段作SHA256，加载默认jit=False，CPU路径转float32；这里没有调用下载器。
- tokenize默认77位置，包含SOT/EOT；超长默认报错，truncate=True才截断并把最后一个位置改成EOT。77不是77汉字/词，也不能全部给正文token占用。
- SimpleTokenizer先ftfy修复、两次HTML反转义、合并空白、小写，再regex分块、UTF8 byte映射和BPE；数字regex逐个数字匹配。decode不能保证恢复原来大小写、空白或HTML表达。词表未下载，不虚构任何具体句子的token IDs。
- README线性探针示例直接使用encode_image，即投影后表示；补充材料A.3的ViT论文基准明确投影前。示例C=0.316也不是为本书数据验证得到，`np.float`是历史写法。它是使用示范，不能充当论文Table3的逐步复现实验。
- requirements未锁版本，setup引pkg_resources；README历史PyTorch1.7.1安装命令和JIT图修补不是当前Windows安装验证。模型卡记录英语研究用途、类别设计影响、训练数据未公开等边界；不把这份2021卡当今日所有CLIP衍生物的统一声明。
- MIT许可已读；未来若复制实质代码保留许可及修改说明。当前上游文件只存忽略目录。

## Notebook：为什么平均前后都要归一化

cell18：每个类别生成80条完整句子→tokenize→encode_text→每条L2归一化→沿模板轴平均→平均向量再归一化→按列堆成D×类别数。cell21把图像向量归一化，用固定100做logits，再top1/top5；没有对模板概率做平均。

平均前归一化可防某模板仅因向量较长而占更多权重；平均后归一化去掉模板方向一致程度造成的长度差别。这是从代码得出的解释，不代表每一种prompt ensemble都必须如此。

cell12明确类别名曾按ImageNet训练集上RN50/RN101/RN50x4的低准确率类别反复修改，涉及nail/kite/crane等；cell14模板也经历约一年直觉试错，80条锁定后另做顺序前向选择得7条。没有梯度更新图像模型不等于完全没使用评测任务相关信息。7条后续选择不能替代论文80模板版本。

存储输出只列RN50/ViT-B32，但当前固定源码列6款；cell9使用model.input_resolution.item()/context_length.item()/vocab_size.item()，与固定源码默认non-JIT属性位置/类型有差异。notebook的历史输出并不能证明在本次固定提交和当前依赖上原样执行成功。记录的55.73/83.45是上游ImageNetV2输出，不是原ImageNet或本书新测结果。

## 用于1603/Lab99的决定

章节分别解释投影、单位长度、相似矩阵、倍率和两个softmax方向；加入非方阵检索与候选变化；保留重复描述导致非对角也可能合理这一数据问题。手算对比loss由本书原创实现，不能声称这些推理文件提供了完整训练loss。多GPU实验设计必须明确特征通信与梯度如何回传，不能从global_batch_size注释推断框架已处理。

SigLIP与新实验设计仍待续，当前没有1603正式正文、Lab99实现或新模型执行。
