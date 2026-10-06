# Lab97首轮失败与采样边界接读

2026-10-06，root。`development-v1`确实完成44条路线，31成功产物、13按合同拒绝；旧评审器仅38/44符合预期。五条A01/A02/A03/G10/G11只因单元素轴的步长判断误报；G09有5个像素与作者原先的采样表不同，连带RGB身份和张量数值不同。没有删掉失败案例，没有覆盖原表或第一次运行。

## 步长误报

全文读NumPy2.3的`ndarray.flags` API文章95行（工具30854a），不是NumPy实现源码通读。其注记明确：即使C/F连续，shape为1的轴仍可能具有任意stride。因为该轴只有索引0，索引位移始终是0；连续性不要求给这个无法前进一步的轴指定唯一数值。

真实A01形状[3,1,4]、strides[16,48,4]；G10/G11形状[3,1,1]、strides[4,12,12]。旧检查强制[H×W×4,W×4,4]，拒绝了合法数组。修正只让非单元素轴接受C布局要求，保留实际C标志、shape/dtype、二进制大小/身份、逐值解码和独立有理数比较。不能把修复误解为“不看步长”或“C_CONTIGUOUS可以自报就算通过”。原冻结预期本来没有具体stride字段，五条不用改预期。

## G09的最近邻分界

对4×3主图做pad到7×7，内容取整为7×5，贴在(0,1)。原表将输出内容第3列中心按精确有理数映到原图边缘坐标2，然后取整选原图第2列。固定Pillow这条RGB最近邻路径使用不同的算术序列。

实际读到的调用链（12.3.0 tag固定commit `bb1d8e8ab8d29048624d96e3ee53cecf7c13d13d`）：

- 已安装Image.py的resize完整2329–2439行，111行：本例不走同尺寸裁剪或特殊超高图分支，转到core.resize。
- `_imaging.c`完整`_resize`1936–2001行：NEAREST构造double比例，再交给AFFINE。4×3→7×5不是同尺寸裁剪快捷路径。
- `Geometry.c`1–20行含COORD宏、832–919行的完整ImagingScaleAffine、1010–1049行所读派发段。零交叉项的最近邻缩放进入专用函数，先算`xo = a[2] + a[0] * 0.5`，每列`xin = COORD(xo)`，再执行`xo += a[0]`；行方向同理。不是每次以精确分数重新计算像素中心。
- `Storage.c`40–148行，重点58–62与134–141：默认UINT8，RGB分支保持该type；`Imaging.h`64–82行含UINT8=0、SPECIAL=3。因此这里不是SPECIAL类型导致的通用滤波分支。只读到这些采用段，没有读完整C模块。

标准库算术推导脚本`derive-image-input-boundary-amendment.py`不导入Pillow/NumPy/processor，不读运行结果。它依照上述赋值与累加顺序，用冻结原始网格展开新预期：横向索引[0,0,1,1,2,3,3]，纵向[0,0,1,2,2]。第3列累加坐标为`1.9999999999999998`（hex `0x1.fffffffffffffp+0`），小于2，所以取原图第1列。原表与新表只在最终坐标x=3、y=1…5的5个RGB像素不同。

这解释了所测固定wheel的结果；源码与Python二进制64位算术推导吻合，不证明wheel全部编译参数或所有版本/平台均如此。API没有承诺本书原先假定的精确有理数分界选择，不能据此称库实现错误，更不能换重采样器来迎合原表。

原有逆矩阵`[[4/7,0,0],[0,3/5,-3/5],[0,0,1]]`和有效内容框[0,1,7,6]仍正确：它描述连续几何位置，不编码逐次浮点累加或完整采样权重。这个案例与G12共同说明：位置映射和像素生成过程要分别留证。

## 修订边界与证据

`expectations.json`和35文件freeze完全保留。新增`expectations-amendment-v2.json`只替换G09四个字段：完整RGB表、两个RGB身份、张量有理数表。原几何、形状、dtype及其它43个案例不变。修订绑定基础表SHA、freeze SHA、算术推导SHA及来源commit；父评审器默认采用v2，可显式选v1复查旧表。处理函数不知道预期版本。

第一次源采集helper把安装包CRLF源与上游LF源作原字节相等断言，失败后保留原件；重取URL字节经核未变，随后只报告换行归一化后的源相同，两份原始SHA仍分别保存。此辅助失败不是处理器运行失败，也不是源实现差异；完整细节在两个boundary manifest。上游原件不上Git。

阅读证据：d8f2ea、30854a、c571a2、d6e955；推导执行130656。采集manifest中的not_read是采集时状态，最新实际阅读范围由本笔记与同名ledger记录。没有扩展成无关图像格式/全部NumPy/Pillow实现审计；唯一Datawhale新增全文、模型、tokenizer、GPU调用均0。作者回查和复跑结果另存，不称为独立审阅。

一手链接：[NumPy flags](https://numpy.org/doc/2.3/reference/generated/numpy.ndarray.flags.html)、[Pillow Geometry.c固定源](https://github.com/python-pillow/Pillow/blob/bb1d8e8ab8d29048624d96e3ee53cecf7c13d13d/src/libImaging/Geometry.c)、[core resize固定源](https://github.com/python-pillow/Pillow/blob/bb1d8e8ab8d29048624d96e3ee53cecf7c13d13d/src/_imaging.c)。本笔记用自己的话解释采用机制，没有转载整段上游代码。
