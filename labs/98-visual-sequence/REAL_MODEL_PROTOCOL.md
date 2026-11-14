# Lab98扩展：在真实ViT上追踪同一条视觉序列

固定 ViT 权重已在 CPU 上对两张原创图分别完成三种分辨率的前向，并实际检查 CLS、分类分数、注意力行和与单块置零的差异。读者包内的实测数组与检查记录位于 `research/first-edition-review/part16-vision-record/vit`。下文的早期运行记录按当时的范围保留。

这是可按步骤实施的实验协议。先用Lab98的小数组算清楚机制，再选择是否准备预训练权重。默认路线只运行已有NumPy实验；下面的下载、真实模型推理与GPU实验都由读者按资源选择，不会在Lab98的`run.py`中自动启动。

实验分成两个问题：固定模型收到什么序列；改变输入尺寸、批量和设备时，数值与资源怎样变化。两张原创小图没有ImageNet类别标签，不能拿它们的top-1输出计算识别准确率。扩展到真实照片时另建数据清单和标签任务，不沿用合成材料的结果作质量结论。

## 1．把模型、软件和输入材料固定下来

### 模型身份

| 项目 | 固定值 |
|---|---|
| 仓库 | `google/vit-base-patch16-224` |
| revision | `3f49326eb077187dfe1c2a2bb15fbd74e6ab91e3` |
| 权重文件 | `model.safetensors` |
| 远端声明字节数 | 346,293,852 |
| 权重SHA-256 | `1cea07110a4a47edc51420b2dda6f3b8b58e7256e8f44b4ea6aa9696162ccb5d` |
| config.json SHA-256 | `abdf73cc4ce79495a83f32a8c9265daa7a1363f5a3efa4704c88a6e7f45ad19d` |
| preprocessor_config.json SHA-256 | `90d1ae427c27d2b9dcb01f6a62ba96aa67aac2de1697c59cd212055b5035c4a2` |
| README.md SHA-256 | `edb38cc47675c7320f41d9c9760bb0cc88c5820b482d87e1b5b6b5cc5459938d` |

这里的权重身份来自固定revision的服务器元数据。真正下载后必须重算SHA才算本地身份核验。保留模型卡、Apache2.0许可元数据和转换来源；模型卡的BibTeX误指另一篇论文，本章引用正确的[ViT原文](https://arxiv.org/abs/2010.11929v2)。

CPU参考组合为Python3.13、torch2.9.1 CPU构建、transformers4.57.3、numpy2.3.5、Pillow12.3.0、huggingface-hub0.36.0、safetensors0.7.0。下面按[PyTorch官方历史版本页](https://pytorch.org/get-started/previous-versions/#v291)的Linux/Windows CPU索引准备独立环境，省去本实验不用的torchvision和torchaudio。

```powershell
python -m venv .venv-vit-study
.venv-vit-study\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.venv-vit-study\Scripts\python.exe -m pip install transformers==4.57.3 numpy==2.3.5 Pillow==12.3.0 huggingface-hub==0.36.0 safetensors==0.7.0
.venv-vit-study\Scripts\python.exe -m pip check
.venv-vit-study\Scripts\python.exe -m pip freeze > vit-environment.txt
```

完成后记录torch完整版本串。GPU环境采用相同PyTorch基版本，在官方历史版本页选择与系统及驱动兼容的CUDA构建；另记CUDA构建、驱动、设备型号、设备数量、CPU线程和依赖清单，不能把CPU的`+cpu`锁文件拿来声称GPU环境一致。实验不用torchvision快处理器，避免更换图像后端。

仅在选择真实模型路线后，运行一次显式下载：

```python
from huggingface_hub import snapshot_download
snapshot_download(
    repo_id="google/vit-base-patch16-224",
    revision="3f49326eb077187dfe1c2a2bb15fbd74e6ab91e3",
    allow_patterns=["README.md", "config.json", "preprocessor_config.json", "model.safetensors"],
    local_dir=".references/experiments/vit-b16-pinned",
)
```

下载阶段和测量阶段分开。后续使用本地路径和`local_files_only=True`；网络传输、缓存命中和模型加载均不计入稳态前向延迟。第一次启动耗时可另外记录，不能混入同一个分位数。

### 输入身份

第一组取仓库内`labs/97-image-inputs/fixtures/grid.png`与`kernel.png`，由本项目原创、许可沿用项目许可。先与Lab97的`input-freeze.json`所指原件SHA比对，不能只检查文件名。保留原图文件、SHA、解码尺寸、模式和处理后张量。每张图是一个独立sample_id；为吞吐实验重复装入同一张图时另给inference_id，不宣称增加了独立样本数。

两张图只用于数值和系统检查，`class_id=null`。这两份指定材料都是静态8位RGB图；若读入的模式、帧数或身份不同，停止并检查输入，而非自动转换后掩盖差异。另用同一图像的一份复制件检验保存/重复运行，不把复制件当第三个语义样本。

若增加自拍或许可清楚的照片，逐图记录来源、授权、原始SHA、EXIF处理、透明背景、ICC策略和数值类别ID。只有目标类别表与checkpoint的1000类一致、标注独立核对且有明确测试集，才计算top-1/top-5。`id2label`里的`crane`对应134和517两个ID，反向名字表只有一个键，严禁按显示名合并类别或反查ID。

## 2．明确送入模型的像素

采用`ViTImageProcessor`慢处理器，明确指定Pillow双线性、目标高宽、除255、mean/std均为0.5、输入HWC、输出CHW。输入已经是RGB，因此不靠处理器猜颜色或修方向。

| 项目 | 基线 | 可控对照 |
|---|---|---|
| 高×宽 | 224×224 | 224×336、448×448 |
| 几何处理 | 直接缩放到指定高宽 | 保持同一策略，避免把裁剪变化混入尺寸比较 |
| 像素数值 | uint8→float32，先乘1/255再减0.5除0.5 | 重复除255只作为明确命名的错误诊断，不能用于性能结论 |
| 模型输入 | `[B,3,H,W]`，float32，连续布局 | GPU精度路线另外注明转换发生在哪里 |
| patch | 16×16，固定已有核 | 不把16直接改8后继续加载同一份权重 |
| 位置插值 | 224×224关闭 | 其余两种尺寸打开 |

224×336会把一张方图拉宽。这是本协议选择的可控几何变换，不是保持内容比例的质量评测方法。实际任务可另设保持比例/裁剪组，但必须单独命名并保存变化后的像素，不能把两组混算。

所有尺寸必须是16的正整数倍。本版模型开启插值后允许Conv2d只取完整窗口，故入口自行拒绝225×225等尺寸。`head_mask`不是补边掩码；`bool_masked_pos`是替换内容的机制，也不是删除补边。本协议不把不同长宽的张量随意补成同一画布后假装模型忽略了补边。

可先做三个无需识别标签的预处理检查：全黑输入归一化后为−1，全白为1；RGB常量图各通道保持各自的值；处理结果shape与显式尺寸一致。对中间灰值允许float32舍入，以处理器的实际顺序为准，不要求与重排的实数公式逐位相同。

## 3．一次可追踪的CPU推理

下列是完整的最小诊断程序，可保存为`vit_probe.py`，在仓库根目录运行。它只读取已下载的固定本地权重，输出目录必须不存在。默认CPU、batch1、float32、eager，记录一张原创输入在三个尺寸下的最终表示与分类分数。更完整的数据清单、性能测量和多卡协议见后文。

```python
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
import torch
from transformers import ViTForImageClassification, ViTImageProcessor

root = Path.cwd()
snapshot = root / ".references/experiments/vit-b16-pinned"
expected = {
    "model.safetensors": "1cea07110a4a47edc51420b2dda6f3b8b58e7256e8f44b4ea6aa9696162ccb5d",
    "config.json": "abdf73cc4ce79495a83f32a8c9265daa7a1363f5a3efa4704c88a6e7f45ad19d",
    "preprocessor_config.json": "90d1ae427c27d2b9dcb01f6a62ba96aa67aac2de1697c59cd212055b5035c4a2",
}
def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

for name, digest in expected.items():
    if sha(snapshot / name) != digest:
        raise ValueError(f"模型文件身份不符：{name}")

torch.set_num_threads(1)
torch.manual_seed(1602)
model = ViTForImageClassification.from_pretrained(
    snapshot, local_files_only=True, use_safetensors=True,
    attn_implementation="eager", dtype=torch.float32,
).eval().to("cpu")
processor = ViTImageProcessor.from_pretrained(
    snapshot, local_files_only=True,
    do_resize=True, resample=Image.Resampling.BILINEAR,
    do_rescale=True, rescale_factor=1 / 255,
    do_normalize=True, image_mean=[0.5] * 3, image_std=[0.5] * 3,
    do_convert_rgb=False,
)
image_path = root / "labs/97-image-inputs/fixtures/grid.png"
if sha(image_path) != "9510bb0214b92e6b6e219a0ad1979b6cd7066dd4c004ca57f56efc51cf55d315":
    raise ValueError("原创输入身份不符")
with Image.open(image_path) as image:
    if image.mode != "RGB" or getattr(image, "n_frames", 1) != 1:
        raise ValueError("只接受已经核定的静态RGB材料")
    image.load()
    rgb = np.array(image, dtype=np.uint8, copy=True)

outdir = root / "vit-probe-results"  # 每次改成新的目录，不覆盖旧结果
outdir.mkdir(exist_ok=False)
records = []
for height, width in [(224, 224), (224, 336), (448, 448)]:
    if height % 16 or width % 16:
        raise ValueError("尺寸必须是16的整数倍")
    pixels = processor(
        images=rgb, size={"height": height, "width": width},
        input_data_format="channels_last", data_format="channels_first",
        return_tensors="pt",
    )["pixel_values"].contiguous()
    interpolate = (height, width) != (224, 224)
    with torch.inference_mode():
        encoded = model.vit(
            pixel_values=pixels, interpolate_pos_encoding=interpolate,
        ).last_hidden_state
        cls = encoded[:, 0, :]
        logits = model.classifier(cls)
    length = (height // 16) * (width // 16) + 1
    assert list(encoded.shape) == [1, length, 768]
    assert list(logits.shape) == [1, 1000]
    for name, value in [("pixels", pixels), ("encoded", encoded), ("cls", cls), ("logits", logits)]:
        array = value.detach().cpu().numpy()
        if not np.isfinite(array).all():
            raise ValueError(f"{name}含非有限值")
        np.save(outdir / f"{height}x{width}-{name}.npy", array, allow_pickle=False)
    # 同分时用较小ID优先，避免显示名重名和排序不稳定。
    scores = logits[0].tolist()
    top5 = sorted(range(1000), key=lambda i: (-scores[i], i))[:5]
    records.append({
        "height": height, "width": width, "sequence_length": length,
        "interpolate_pos_encoding": interpolate,
        "top5_ids": top5, "top5_logits": [scores[i] for i in top5],
        "class_id": None,
    })
files = {p.name: {"sha256": sha(p), "bytes": p.stat().st_size}
         for p in outdir.glob("*.npy")}
report = {
    "purpose": "synthetic image mechanism probe, not accuracy evaluation",
    "input": {"path": image_path.as_posix(), "sha256": sha(image_path), "shape": list(rgb.shape)},
    "model_files": expected, "device": "cpu", "dtype": "float32",
    "attention_backend": model.config._attn_implementation,
    "records": records, "outputs": files,
}
(outdir / "report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
)
```

把`vit-environment.txt`、程序本身及其SHA保存到结果旁边。若中途异常，保留已写文件及stderr，并标`error`；新运行改目录，不用删除失败目录后冒充一次成功。上述程序不报运行时间，保存所有数组的诊断过程不是性能基准。

三个尺寸的shape先验为：

| H×W | patch网格 | patch数N | 总长L | 最终序列 | 单层12头显式概率矩阵 |
|---|---|---:|---:|---|---|
| 224×224 | 14×14 | 196 | 197 | `[B,197,768]` | `[B,12,197,197]` |
| 224×336 | 14×21 | 294 | 295 | `[B,295,768]` | `[B,12,295,295]` |
| 448×448 | 28×28 | 784 | 785 | `[B,785,768]` | `[B,12,785,785]` |

这些是结构推导，不是运行日志。高分辨率路线在前向中插值旧位置表，没有新建可训练位置参数，模型参数仍为86,567,656；另建更大的可训练表才会改变参数量。

## 4．表示与注意力的对照设计

先对`grid.png`和`kernel.png`分别完成三种尺寸，共6个输入条件。每个条件保存输入、patch投影、加入位置后的序列、第一层和最后一层输出、最终LN后序列、CLS和1000维logit。上面最小程序只保存其中四类；扩展诊断可在对应模块注册forward hook，离开运行后remove，按模块名保存tensor，不用未经核对的数组下标猜层名。

明确命名以下表示：`patch_projection`不含CLS/位置；`embeddings`包含CLS/位置；`block_11`是第12个block输出；`final_layernorm`才是分类头收到的序列。直接`model.vit(...).last_hidden_state`取最后一种。不要把独立ViTModel默认的`pooler_output`当同一个结果。

注意力只抓第1层与第12层，使用eager、eval、batch1。对`model.vit.encoder.layer[i].attention.attention`加forward hook，该模块输出二元组的第2项为注意力概率。保存全部头的原始矩阵和所画行的索引，检查非负、有限、每行和接近1（float32阈值1e−5）。画CLS行时去掉第0列后还原patch网格；剩下数的和通常小于1，因为CLS也会关注自身。若为作图再归一化，必须明确保存原始值和归一化规则。

做两组数值控制：同一设备/后端/精度重复相同输入；把同一张图单独推理与放入batch2的第一项比较。先登记float32比较阈值`atol=1e−5, rtol=1e−4`，分别报告CLS和logit的最大绝对差、最大相对差（分母小于1e−6时单独标出）及top5 ID。超过阈值保留原数组、后端/线程信息并定位，不以只看top-1相同来消除差异。

再做一项明确的干预：在**处理后的224张量**中，把一个16×16块替换为归一化后的中性灰值0，其余值保持不动。保存干预前后张量SHA、块坐标、CLS/logit差和注意力图。它回答局部数值变化如何传播，不能单靠一张热图断言模型“因为什么”分类。合成图更不能支持物体部件语义解释。

## 5．CPU与单GPU资源实验

| 路线 | 固定项 | 改变项 | 必须保存 |
|---|---|---|---|
| CPU机制 | float32、eager、单线程、B1 | 三种尺寸/两张原图 | 数组、shape、SHA与上述数值检查 |
| CPU线程 | 224²、float32、eager、B1 | 1与指定线程数 | 完整线程设置、每次延迟；不能省略其他负载 |
| 单GPU尺寸 | 同一设备、float32、eager、B1 | 三种尺寸 | 同步后的每次延迟、allocated/reserved峰值 |
| 单GPU后端 | 224²与448²分别比较、B1、float32 | eager与sdpa | 数值差、实际后端、是否返回注意力、性能记录 |
| 单GPU精度 | 同一尺寸、B1、同一后端 | float32与设备支持的bfloat16 | 参数/输入dtype、数值差；不支持就记unsupported |
| 单GPU批量 | 224²、固定精度/后端 | B=1,2,4,8…，上限128 | 成功/异常、实际B、每轮时间、吞吐、每卡峰值 |

精度路线统一采用**参数和输入都转换到指定dtype，不使用autocast**，与float32基线比较。若研究autocast，另起一组，记录参数存储dtype和autocast dtype。禁止把“混合精度”四个字当成完整合同。float32性能基线显式关闭TF32；对允许TF32的路线另行命名。BF16预登记`atol=1e−2, rtol=5e−2`作为需调查差异的门槛，报告所有样本的差异和ID变化；门槛内并不保证任务精度不变。

每个矩阵单元新开进程，加载模型、准备张量并移到设备后：预热5次；设备同步；重置CUDA峰值；再做20次前向。每次用`time.perf_counter()`在同步后的起止点计时；模型在eval和inference_mode，关闭中间输出/hook/文件写入。原始20个时间必须保留，给中位数和按nearest-rank定义的p95（20个值升序的第19个）。同时报B/中位延迟与`20B/总测量时间`，写清秒和毫秒，不能把单图延迟等同于batch延迟。

建议性能循环结构：

```python
import time
def sync(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)

# model、pixels、device和interpolate已经按本单元设置好；没有诊断hook。
with torch.inference_mode():
    for _ in range(5):
        model(pixel_values=pixels, interpolate_pos_encoding=interpolate)
    sync(device)
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    seconds = []
    for _ in range(20):
        sync(device)
        start = time.perf_counter()
        result = model(pixel_values=pixels, interpolate_pos_encoding=interpolate)
        sync(device)
        seconds.append(time.perf_counter() - start)
        del result
```

此边界测量设备就绪张量到前向完成，不含解码、处理器、H2D和磁盘写入。另做端到端组时从读取原图开始，明确是否包含模型加载/缓存，不能把两种时间放在同列。GPU的`max_memory_allocated`和`max_memory_reserved`分列；它们不等于整机显存使用。重置峰值不会清掉模型常驻参数，报告基线与峰值总量；CPU记录进程RSS使用采样间隔，采样峰值不是精确瞬时峰值。

批量扫描按固定候选顺序，首次OOM保留错误、B、尺寸、dtype和显存记录后结束该组，下一次尝试使用新进程。只报“已通过的最大测试批量”和“下一个失败批量”；没有遍历中间值，不能声称已经找到精确最大值。吞吐输入即使重复两张图，也要报告唯一图片数=2和执行样本数=20B。

注意力分数张量的纸面存储量为`B×12×L²×每元素字节数`，只描述一张显式矩阵。它不是全模型内存，也不证明SDPA会物化这张矩阵。质量、吞吐、延迟、最大批量和内存分别作图，不能用其中一个替代其他四个。

## 6．多GPU：先说清要并行什么

### 独立推理分片

每张卡各持有完整ViT，按全局inference_id做`id % world_size == rank`分片。固定输入ID清单和顺序，rank各写独立目录，合并时验证无重复、无遗漏；不通过跨卡平均logit来伪装分片推理。每卡先通过对应单卡数值检查。

每轮所有rank barrier，计时起点在barrier后；每卡完成其份额并cuda synchronize，再barrier，结束时间包含最慢卡等待。20轮保存每rank局部时间和整体墙钟时间；整体吞吐是全局已完成样本数/整体时间，不能把不同测量窗口的单卡吞吐直接相加。结果归并和写盘若在计时外，明确说明。

两种扩展实验分别运行：强扩展固定全局B=8，world_size取1/2/4且均能整除B，每卡B分别8/4/2；弱扩展固定每卡B=2，全局B=2/4/8。设备少就只做可用子集。相对于同一任务单卡时间T1，速度比=T1/Tp，效率=T1/(pTp)；两种扩展的任务量不同，不共用一条速度比曲线。

### DDP训练设计

只有有意研究训练时才加入这一组。先用原创小图与显式任意标签做**优化器一致性控制**，标明标签只为产生梯度，不能报告识别能力；真正微调使用独立定义的有标签数据与训练/验证划分。使用DistributedDataParallel复制模型、分片数据、同步梯度，不会自动让一份模型参数分散占用多卡。

一致性控制固定16张输入（可为两张图各8个带唯一ID的实例）、固定顺序、无增强、dropout0、float32、SGD(lr=1e−3, momentum=0, weight_decay=0)、5个优化器step。全局batch始终16：单卡B16；2卡每卡B8；4卡每卡B4；每步使用同一全局样本集。起始权重必须相同，关闭TF32。记录每步全局样本加权loss、梯度范数、分类头和patch投影参数变化，比较单卡/DDP对应step最大差。预登记atol1e−5/rtol1e−4，超限留证据，不允许用“分布式有误差”一笔带过。

加入梯度累积时满足`global_batch = world_size × local_batch × accumulation_steps`，loss除以累积步数；前面的累积microstep用no_sync，最后一步才同步。no_sync必须同时包住forward和backward，不要每个microstep都optimizer.step。DDP本身不替调用者分片数据，需要显式采样方案。[DDP接口约定](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)

控制实验样本数可整除，避免DistributedSampler自动补重复样本改变合同；真实数据不能整除时明说drop_last、补样本和loss计数策略。每个epoch在创建迭代器前设置sampler.set_epoch。训练吞吐计时含forward/backward/optimizer/必要通信，与推理吞吐分开。[DistributedSampler接口约定](https://docs.pytorch.org/docs/2.9/data.html#torch.utils.data.distributed.DistributedSampler)

正式任务训练需要另定数据许可、类别映射、split、增强、优化器、学习率日程、训练步数、评测频次、种子及停止预算。它不属于“换成多卡就自动更准”的结果。出现不支持的通信后端或硬件缺失时记unsupported，不借助未授权的云机器完成表格。

### 模型切分

若一份模型不能放入单卡，才另研究按层切分、张量并行或参数分片。ViT-B/16在这里用于可解释实验，不为凑“多卡”而强行切模型。切分设计至少写出每层所在设备、激活传输边界、每卡参数/激活占用和通信时间；DDP复制、数据分片与模型切分三个术语不能互换。

## 7．交付一份可以复查的报告

每个run有唯一ID与新目录，保存：软件/硬件环境、源代码SHA、模型和输入SHA、精确processor设置、尺寸和网格、device/dtype/后端、批量/线程/预热/重复数、数组或原始时间、异常、比较阈值与检查结果。多卡另有rank/world_size、每卡B、全局B、累积步数、样本分配及完整合并检查。缺测值用null并给`not_run`/`unsupported`/`error`，不要填0或猜一个看起来合理的速度。

结论按证据写。例如“448²让结构上的序列长度从197变785”是算术结论；“这台设备上前向中位时间增加多少”需要20次记录；“更高分辨率改善识别”需要同一有标签测试集，不能从形状、单张预测或注意力颜色推断。

最终验收分为输入身份、结构shape、数值控制、性能口径和任务质量五项。只完成前三项就如实交前三项，不把未运行的GPU表、未标注的质量表填成成功。完整实验设计允许读者在自己的设备上继续填入真实证据。

## 来源与实现范围

- [固定模型revision](https://huggingface.co/google/vit-base-patch16-224/tree/3f49326eb077187dfe1c2a2bb15fbd74e6ab91e3)：模型卡、配置和远端权重身份。
- [ViT处理器源码](https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/vit/image_processing_vit.py)：本协议采用4.57.3慢处理器。
- [ViT模型源码](https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/vit/modeling_vit.py)：投影、插值、表示出口和非因果注意力。
- 完整阅读范围及小规模代码检查见`research/reading/multimodal-vit-transformers-v1.md`；它与本协议的预训练/设备测量状态分开记录。
