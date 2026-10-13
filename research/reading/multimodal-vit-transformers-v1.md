# 1602：Transformers 4.57.3 的 ViT 实际采用范围

2026-10-13续作。以安装包为阅读入口，GitHub发布标签v4.57.3解析到提交`47b0e478f324b54f177ea7998a0791870fdd0324`。8份安装源码与该提交raw文件逐字节一致，采集记录为`research/manifests/multimodal-vit-transformers-4.57.3-v1.json`，上游副本在忽略目录`.references/multimodal-vit/transformers-4.57.3-v1/`。采集工具3f1943。网页入口turn663view0/1只用于定位，不算源码通读。

## 实际阅读

| 文件（相对src/transformers） | 读过的行 | 证据 | 采用观察 |
|---|---|---|---|
| models/vit/image_processing_vit.py | 1–288全文 | c8b181、64f77e；455b8a初读输出被截断后补读 | 固定慢处理器；resize→rescale→normalize→换轴；不能只从旧processor JSON推断完整合同 |
| models/vit/configuration_vit.py | 1–151全文 | 64f77e | 默认LN eps1e−12；图像/块尺寸及pooler选项；ONNX段读过但不采用、不执行 |
| models/vit/image_processing_vit_fast.py | 1–41全文 | 64f77e | 只是Fast类的默认值声明，主体在未读的BaseImageProcessorFast，不能据此称快慢后端数值一致 |
| models/vit/modeling_vit.py | 1–691全文 | 64f77e、8ba292 | patch Conv2d、CLS、bicubic位置插值、pre-LN两残差、最终LN和分类头；SimMIM段也读过但不纳入本章实验 |
| integrations/sdpa_attention.py | 1–108全文 | 8ba292 | 返回attn_output和None；实际核派发交给PyTorch；读取代码不等于测试所有设备分支 |
| image_processing_utils.py | 38–124、170–259 | ce4126、c8b181 | 基类调用和rescale/normalize转发；int size默认转方形，不是缩短边 |
| image_transforms.py | 54–215、323–453、781–799 | ce4126 | 布局转换、PIL中转、缩放和归一化采用完整函数；没有读整个图像工具库 |
| image_utils.py | 125–169、210–246、287–334、516–566 | ce4126 | 类型检查不等于颜色/有限值校验；列表展开、布局推断和参数存在性检查 |

不将搜索命中行数算阅读量。`utils/generic.py`只搜索了输出记录装饰器入口，尚未读其函数体；本次表示提取方案不依赖`hidden_states[-1]`的装饰器约定，而直接取`model.vit(...).last_hidden_state`。未读完整PreTrainedModel加载链、自动处理器派发、Fast基类、PyTorch的全部CUDA核或外链DINO论文/仓库。原许可及版权头保留在上游快照，本书解释和协议为原创。

## 处理器：从省略字段补到明确合同

固定checkpoint的`preprocessor_config.json`只有resize、normalize、224和mean/std0.5。4.57.3的`ViTImageProcessor`补出的默认值是Pillow BILINEAR、do_rescale=True、1/255、do_convert_rgb=None，输出默认为CHW。`get_size_dict(224)`得到height224/width224。没有中心裁剪或保持宽高比的隐式步骤。实验显式使用这个类，拒绝由AutoImageProcessor随版本替换成Fast。

先把材料解码成明确的8位RGB图像，之后交给处理器。`do_convert_rgb=True`调用的辅助函数只转换PIL对象；NumPy数组会原样返回，所以它不保证任何数组都变三通道。EXIF、透明合成、ICC和多帧选择继续由1601的输入合同处理，本协议默认只取无这些歧义的原创静态RGB PNG。

resize先经NumPy→PIL，传Pillow的尺寸是(width,height)，不是(height,width)。uint8输入不会额外缩放；浮点中转可能量化到uint8，不应把任意浮点图像视为无损路径。源码注释“PIL.Image只能存uint8”概括过度：这里只能据代码说明这个转换函数最终执行astype(uint8)，不能推广为Pillow所有模式的能力。rescale先float64乘因子再cast float32；normalize在其浮点dtype内减均值、除std。即使实数公式可化成2p/255−1，也不承诺另一运算顺序逐位相同。

`is_scaled_image`的警告只检查批中第一张，且警告后仍照样除255，不会替调用者修正。布局推断若首尾都像通道轴，警告并选channels_first；本协议显式声明input_data_format=channels_last、data_format=channels_first。`valid_images`主要检查对象类型，不能当完整有限性、像素范围或RGB验证。

## 模型：三个容易混淆的掩码和两个表示出口

Conv2d核和步幅均为patch大小，未指定padding，随后flatten空间轴并transpose成[B,N,D]。普通路径严格检查高宽等于配置；`interpolate_pos_encoding=True`绕过这个尺寸检查。卷积仍按完整窗口计算，因此非整除边缘可能未被使用。本书真实模型基准入口应额外拒绝H/W不被16整除，不能把这个检查省略后声称自动安全补边。

原位置表去掉CLS后按sqrt(旧N)还原方形，固定checkpoint恰好是14×14。新网格用height//patch、width//patch，bicubic、align_corners=False；CLS位置单独保留。不是Lab98自定义端点双线性，也不是历史Flax的SciPy order1。目标可以矩形不等于旧位置表可以任意矩形；patch构造接受tuple也不等于这段插值能接受tuple，因为此处直接除`self.patch_size`。

`head_mask`是头控制，eager分支在softmax/dropout之后乘它；不是softmax前的padding key mask。`bool_masked_pos`把内容换成mask token，用于另一个建模任务，也不表示删掉补边块。分类模型构造时甚至不创建mask token。采用的ViT公开入口没有Lab98那种有效像素/有效patch掩码，实验不向它塞一个同名伪掩码。

每个attention明确is_causal=False。eager先在float32做softmax，再转回query dtype；SDPA不返回概率矩阵。需要逐头概率的诊断路线必须指定eager，计时路线另开进程并关闭保存注意力和中间层，不拿两类运行的峰值作同口径比较。本次没有验证flash/flex/NPU/GQA分支，也不推断某张GPU上必定使用哪一种SDPA核。

最终编码器输出还经过`ViTModel.layernorm`。分类器构造`add_pooling_layer=False`，直接用这个最终归一化序列的CLS向量进线性层。独立`ViTModel`默认pooler是另加dense和tanh，不能把pooler_output、最后block输出、最终LN后的CLS当同一个向量。实验使用已加载分类模型里的`model.vit`和原分类头，避免另造带随机pooler的基础模型。

## 验证边界

采集时包元数据：torch2.9.1+cpu、transformers4.57.3、numpy2.3.5、huggingface-hub0.36.0、safetensors0.7.0；该环境没有Pillow/torchvision。不能由已安装torch推断图像处理路线已可执行。

另编`research/check-vit-transformers-contract.py`，只在CPU上构造D8、两层、两头、1491参数的随机模型，验证公式/shape/最终LN/非因果注意力/矩形插值/未覆盖边缘。其实际状态以`research/vit-transformers-contract-v1/report.json`为准；它不执行processor、不下载权重、不训练、不是预训练ViT精度或性能测量。Lab98的NumPy运行与本项上游微型模块检查分开保留。

实际执行bde8e5→session84628→e689dc，9项全部通过；报告全文采用字段复核89e436。注意力行和最大差1.7881393432617188e−7，分类头重算差0，最终LN与最后block最大差1.9936538934707642。8×12矩形插值得25个序列位置；外加一行一列值999的9×13输入，输出与8×12完全相同，证实这个具体控制里的边缘未进入卷积。关插值对8×12报尺寸不匹配。启动/结束时间包含Python/库导入及检查，未作为推理性能发布。

资源协议额外在线核对PyTorch官方历史版本页的2.9.1 Linux/Windows CPU安装段（turn664view0，185–205）；2.9 DDP说明66–111与no_sync298–315（turn665view0/1）；DistributedSampler780–813（turn665view2）。只采用这些段，没有通读整套分布式文档。特别补充no_sync必须包住forward与backward、DDP不自动切输入、sampler不足整除会补索引及set_epoch时机；相关安装和多卡协议没有实际执行。

本轮Datawhale唯一全文新增0。1602正文、网站集成、独立审阅仍须单独完成。
