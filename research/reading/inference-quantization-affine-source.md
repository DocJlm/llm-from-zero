# 1306 整数量化：固定 PyTorch 2.8 定义与必要实现

2026-09-21，阅读者 `/root/quantization_affine_source`。先完整读 `inference-quantization-intake.md`，然后读取本文件列出的固定官方源码与两个 API 文档正文。仅为一般量化定义补证，不重新审计 QLoRA、NF4、Lab53、所有 PyTorch 后端或整个量化生态。没有导入、执行源码、模型、observer、quantizer 或实验；下文数字来自代码常量或符号推理，均非实测。

## 版本、原件和实际阅读范围

`git ls-remote --tags https://github.com/pytorch/pytorch.git refs/tags/v2.8.0 'refs/tags/v2.8.0^{}'` 返回 `v2.8.0 = ba56102387ef21a3b04b357e5b183d48f0afefc7`，保存于 `.references/inference-quantization/torch-affine/v2.8.0-tag.txt`。GitHub API 首次查询遭遇共享 IP 速率限制，改用上述只读 Git 查询成功；没有把错误响应保存成版本证据。

来源身份及阅读范围详见 `research/manifests/inference-quantization-torch-affine.json`。源码统一来自该提交的官方 raw URL，保存原始字节：

| 原件 | 字节 / 总行数 | SHA256 | 本次实际采用范围 |
|---|---|---|---|
| `torch/ao/quantization/observer.py` | 79,254 / 2,131 | `b77b59a7665feb6db54e309b5ec5bac3eb8720fd1058734a86ec8bc8354d178e` | 183–290 基类定义/构造；319–422 验范围与完整 `_calculate_qparams`；435–579 完整 MinMaxObserver；681–794 PerChannelMinMaxObserver 的定义、构造、完整 forward/_forward/calculate_qparams/extra_repr。另显示并读292–318旧状态迁移，以及796–801下一函数开头，不据此宣称该函数通读。 |
| `torch/ao/quantization/utils.py` | 28,921 / 838 | `0e5a582a9210902e038fe59a20a5fa916f0a71bf562a6bff5d281babed56dde1` | 完整小函数156–165（tensor/channel分类）、396–422（输入范围检查）、425–484（整数码范围）、593–614（自定义范围验证）。显示到其他函数开头仅用于定位，不计那些函数已读。 |
| `aten/src/ATen/native/quantized/AffineQuantizerBase.cpp` | 9,555 / 278 | `456a63fb8d96a87b7eedb3b5b45518039eb9f1a65cbb910a2e4a974cf1228bad` | 1–191 完整读取，包含有限的编译分支、整数 quantize/dequantize 小函数、float-qparams 小函数。FBGEMM调用点已读，被调用库实现未读；192–278后续重定标及模板实例化未读。 |

官方 2.8 文档 `torch.quantize_per_tensor`、`torch.round` 均通过网页读取其完整 API 正文、参数、例子和注释，再保存 HTML 快照及校验值。网页页眉/页脚不算技术内容。API 文档说明接口语义；本次没有追踪 Python 接口到每种设备的完整分派链，不能宣称证明所有后端按同一浮点运算顺序逐位一致。

## 一、先把三种工作分开

1. **观察数据，选择量化参数。** `MinMaxObserver.forward` 更新曾见过的最小值/最大值，并原样返回输入；它本身没有把张量变成整数。`calculate_qparams` 才把累计范围送入共用函数，返回 scale 和 zero point。
2. **给定参数，编码。** `torch.quantize_per_tensor` 接口要求调用者给 scale、zero point 和目标量化 dtype；不能把它描述成会自动寻找合适 scale 的接口。它的 `int_repr()` 显示整数载荷，张量打印中的浮点数则是对量化值的解释。
3. **解码。** 在普通整数零点的 affine 表示中，整数码 `q` 对应的重建值为 `s(q-z)`。这只能恢复网格上的代表值，不能恢复舍入与裁剪丢弃的原始细节。

有限来源：observer 553–569；[官方接口文档](https://docs.pytorch.org/docs/2.8/generated/torch.quantize_per_tensor.html)；[解码函数171–174](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/aten/src/ATen/native/quantized/AffineQuantizerBase.cpp#L171-L174)。

## 二、普通 affine 如何选 scale 和整数零点

记观察到的最小值为 `m`、最大值为 `M`，允许的整数码范围为 `[qmin,qmax]`。本版共用函数369–370先做 `m⁻=min(m,0)`、`M⁺=max(M,0)`，即把观察范围扩到包含真实的零。普通 affine 分支402–405接着得到：

- `s = max((M⁺-m⁻)/(qmax-qmin), eps)`；
- `z = clamp(qmin - round(m⁻/s), qmin, qmax)`，其中结果转为整数类型。

`eps` 默认是 float32 的机器 epsilon，通过 buffer 保存；它是尺度下限，不是“给每个权重加一点噪声”。因为整数零点位于允许的码区间，码 `z` 可以表示真实零（假设合法有限尺度及通常算术条件）。分母是端点距离 `qmax-qmin`，而区间内整数码个数是 `qmax-qmin+1`，教材不能混用。

这里有两个值得直接写进排错说明的边界：

- **未观察到数据**与**观察到全零数据**不同。`check_min_max_valid` 对空范围或尚处于 `+inf/-inf` 初始化状态返回 false，共用函数返回默认 `s=1,z=0`。观察到全零且走普通 affine 分支时，实际 `s=eps`，不是1。
- `MinMaxObserver` 文档字符串495–496、`PerChannelMinMaxObserver` 705–706写着 min=max 时使用1和0，但本版实际函数不是无条件这样做。常数正值先把下界扩到0，常数负值先把上界扩到0；普通 affine 仍有可计算的区间。教材以固定实际代码为准，不复制这个过度简化的注释。

`check_min_max_valid` 断言允许 `min<=max`，并不是注释暗示的严格 `<`。它也不是完整的任意非有限数清洗器；不能据此给 NaN/inf 输入作“都会安全回退”的保证。

精确出处：[共用函数344–422](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/ao/quantization/observer.py#L344-L422)、[有效性检查396–422](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/ao/quantization/utils.py#L396-L422)。

## 三、对称、码范围与 dtype 的条件

本版 symmetric 分支376–392取 `A=max(-m⁻,M⁺)`，`s=max(A/((qmax-qmin)/2),eps)`。通常有符号类型的零点保持0；默认 uint8/quint8 的零点设为128，自定义 unsigned 范围采用向下取整的区间中点，uint16另设32768。不要把这段概括成“所有 symmetric 零点都必须是整数0”。

对默认 qint8/int8，utils466–470给出 `[-128,127]`，所以这里的尺度分母是127.5。教材若选择手算用的 `[-7,7]`、最大绝对值除7并空出 `-8`，这完全可以是明确的教学约定，但不能声称它逐字复现此处默认 INT8 规则。对称校准也不保证一个具有偶数个整数码的 signed 区间，两端重建值严格对称。

范围处理还包括：

- 默认 uint8/quint8 为 `[0,255]`；reduce_range 时分别变为 `[-64,63]`、`[0,127]`。此版本构造器已提醒未来改用显式 qmin/qmax，不把 reduce_range 作为当前一般性能建议。
- 只有同时指定 quant_min 和 quant_max 才进入自定义区间分支；验证要求区间包含整数0且下界严格小于上界。部分 signed dtype再验证码个数；`reduce_range` 还会对两端整除2。不能从这个 helper 推导出所有自定义值都符合每个后端的实际载荷范围。
- 基类构造器实际允许的 dtype 比 docstring 的早期说明更宽，包含 quint4x2、若干整型/float8项；公共 `torch.quantize_per_tensor` 文档列的是 quint8/qint8/qint32。observer接受某个参数、选择四位码范围与存在对应的打包存储/可用计算kernel是三件事。

精确出处：[构造/范围选择230–290](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/ao/quantization/observer.py#L230-L290)、[整数区间425–484](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/ao/quantization/utils.py#L425-L484)、[自定义范围验证593–614](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/ao/quantization/utils.py#L593-L614)。

## 四、舍入、裁剪，以及不能随意移动的零点

在固定源码非 FBGEMM 分支的完整 `quantize_val`（107–124）中，先以 float 计算倒数尺度并乘输入，再 `nearbyint`，然后加整数零点，再限制到载荷类型的上下界。解码函数（171–174）对应 `s(q-z)`。这支持教材明确选择的理想算术规则：

`q = clamp(round_even(x/s) + z, qmin, qmax)`。

它不是对任意后端所有浮点中间值的逐位预测：源码实际用了 float 倒数乘法；`nearbyint` 跟随当前浮点舍入模式，注释说明常见平台的默认模式取最近偶数。`torch.round` 的官方 API 则直接约定中点取偶。教材应固定自己的 tie 规则，再区分具体实现。

对中点取偶，整数平移也不能总是搬进 round：若 `x/s=0.5,z=1`，先舍入再加得到1，把零点放进舍入则得到2。这是给定规则的手算反例，不是执行结果。父级正文所选 `z=4` 不暴露这个差异，也不能由该例推导两种公式普遍相同。

源码的 **float zero-point** 路径185–191则刻意把浮点零点放在舍入内部，使用 `lrintf(value*inv_scale+zero_point)` 后裁剪，和上面的整数路径不同。我们只读了这些有限函数和外层编译分支；没有审查 FBGEMM callee、CPU向量kernel或GPUkernel，也未证明公共接口总经过此标量辅助函数。

精确出处：[整数编码107–124](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/aten/src/ATen/native/quantized/AffineQuantizerBase.cpp#L107-L124)、[浮点零点177–191](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/aten/src/ATen/native/quantized/AffineQuantizerBase.cpp#L177-L191)、[torch.round 2.8](https://docs.pytorch.org/docs/2.8/generated/torch.round.html)。

## 五、per-tensor / per-channel 和 float-qparams 例外

`MinMaxObserver.forward` 对整个输入取一对 min/max，并跨调用累计。`PerChannelMinMaxObserver._forward` 把 `ch_axis` 对应的维度交换到第0维，再把其他维展平，沿第1维取 min/max，因此每个 channel保存一对统计量并得到一对 scale/zero point。原输入 shape 和各轴含义必须先交代清楚：对权重 `[out_features,in_features]`，这里 `ch_axis=0` 对应每个输出行，而换轴便是另一种分组。

`PerChannelMinMaxObserver` 本版拒绝 `is_dynamic=True`。这只是该类的接口限制，不能写成“逐通道量化在概念上不可能动态”。均匀 group 量化可由教材明确定义分组，但不是这个类看名字就自动支持任意 group size。

`per_channel_affine_float_qparams` 是单独分支393–400：使用原始 `m,M`，不采用扩到零的 `m⁻,M⁺`；`s=(M-m)/(qmax-qmin)`，若 `s<=eps` 则设为1；`z=-m/s` 是浮点值。结合cpp注释中的embedding行场景可说明它为何把范围起点带入舍入。它不是普通整数零点 affine 的一个仅更换dtype的小细节；“z一定是整数且码z精确表示零”的讲解只适用于前一类。

精确出处：[逐tensor观察553–569](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/ao/quantization/observer.py#L553-L569)、[逐channel构造和观察712–791](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/ao/quantization/observer.py#L712-L791)、[float-qparams393–400](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/ao/quantization/observer.py#L393-L400)。

## 五个最容易讲错的地方

1. **把 observer 当作量化器。** 一个收集统计并选参数，一个按给定参数编码；forward的返回值可能就是原浮点输入。
2. **把所有量化叫同一种“4bit”。** 码范围、zero point、NF4非均匀码本、FP4格式和打包kernel不能由一个位数相互替代；本次只核一般均匀affine，不扩大已读范围。
3. **照抄 min=max 的简化注释。** 本版普通 affine先包含零并使用eps；空输入、全零、非零常量和float-qparams分别判断。
4. **把对称码、分母和舍入约定当成唯一标准。** 127与127.5、15个码和16个码、round后加整数z和round内加z，都会改变边界结果；手算必须先写规则。
5. **只给“per-channel”名字，不写轴与参数数目。** 共享尺度的位置决定统计与误差。更细粒度还需保存更多metadata；本次源码没有提供任务质量、显存峰值或速度测量，不能据此承诺一定更好、更快。

## 交接边界

本次新增固定官方源码局部阅读与API正文阅读，足以支持1306的一般整数网格、参数、范围、轴和必要例外；不是完整 quantize_per_tensor 分派追踪、QAT库审计或实测验证。代码只作为文本读，运行数为0。授权写入的原件目录、manifest与本笔记之外未修改其他路径，未提交或push。
