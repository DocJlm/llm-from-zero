# 把图片和句子送入真实编码器：CPU到多GPU实验协议

CLIP 与 SigLIP 的固定权重已下载校验并在 CPU 上实际完成十二图、六句的编码和两向检索，另保留重复候选、文本长度、模板、几何与池化对照。读者包内的实测数组与检查记录位于 `research/first-edition-review/part16-vision-record/clip` 和同级 `siglip` 目录。下文的早期运行记录按当时的范围保留。

先打开`real-model-inputs/contact-sheet.png`。每行是一种颜色与形状，左列是方形画布里的居中图案，右列把同一图案放到横画布左侧。给模型六句话，例如`a red circle`和`a blue square`，让它为每张图排列候选句。这一步用到已经学好的图像塔、文本塔；Lab99里指定的二维向量只负责解释损失算术，两者的输出不能混用。

本协议先把输入、编码与分数的关系检查清楚，再设计资源与训练实验。代码块按顺序放进同一个脚本，从**项目根目录**运行；下载段单独执行，之后的测量使用本地文件。各组输出写入新目录，不覆盖旧结果。实际作者执行范围另存于`research/reading/multimodal-alignment-transformers-v1.md`。

## 1．固定模型和输入

| 条件 | CLIP | SigLIP |
|---|---|---|
| 仓库 | `openai/clip-vit-base-patch32` | `google/siglip-base-patch16-224` |
| revision | `3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268` | `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` |
| 权重 | `pytorch_model.bin` | `model.safetensors` |
| 下载字节数 | 605247071 | 812672320 |
| 权重SHA256 | `a63082132ba4f97a80bea76823f544493bffa8082296d62d71581a4feff1576f` | `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` |
| 图像塔宽度/层/头 | 768 / 12 / 12 | 768 / 12 / 12 |
| patch / 视觉序列长度 | 32 / 50（含CLS） | 16 / 196（无CLS） |
| 文本宽度/层/头 | 512 / 12 / 8 | 768 / 12 / 12 |
| 固定文本长度 | 77，含开头与结尾符号 | 64，含结尾符号 |
| 对齐向量宽度 | 512 | 768 |

这些检查点同时改变了训练资料、分词、patch大小、结构和目标。两个模型在这12幅图上的差异不能单独归因于“softmax与sigmoid哪个好”。真正隔离损失函数，需要另做同数据、同结构、同初始化的训练对照。

`real-model-spec.json`保存各文件的revision、字节数和SHA256；包含模型卡、配置、慢分词器的词表文件以及权重身份。权重项是远端声明，下载后才成为本地校验结果。CLIP在这个revision没有safetensors；不能把文件名换成想象中的`model.safetensors`。只加载此处固定的配置和权重，不执行远程自定义代码。

`real-model-inputs/dataset.json`给出12个image_id、6个caption_id、6个concept_id及12条正对关系。每个caption对应两张图，所以文检图已有两个正确答案。颜色与形状由绘图程序指定；它们是任务标签，不是模型预测。句子只描述颜色和形状，不声明位置或画布比例。原图为无透明、无EXIF、白底RGB PNG，圆用整数像素中心距离不超过48，正方形用半开区间96×96。图片文件SHA与解码后RGB字节SHA都已登记。

所有图只用于机制与输入控制，不提供泛化分数。中心图与横图共享source_group_id；以后划分数据集时不能把同一来源的变体分到训练和测试两边。几何材料生成器、图片和文字是本书原创；不从模型卡演示图片推断许可或真值。

### 环境和下载

CPU路线固定Python3.13.7、PyTorch2.9.1 CPU、Transformers4.57.3、NumPy2.3.5、Pillow12.3.0、huggingface_hub0.36.0、safetensors0.7.0、ftfy6.3.1、SentencePiece0.2.1、protobuf6.33.2。ftfy用于CLIP的文本修复分支，后两项用于SigLIP慢分词器；不省略依赖再比较token ID。新建专用虚拟环境，记录安装命令、解析日志、`pip check`和完整`pip freeze --all`，把传递依赖也固定到本次run。下面是CPU直接依赖安装方案，不是已经完成的安装日志：

```shell
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install transformers==4.57.3 numpy==2.3.5 Pillow==12.3.0 huggingface_hub==0.36.0 safetensors==0.7.0 ftfy==6.3.1 sentencepiece==0.2.1 protobuf==6.33.2
python -m pip check
python -m pip freeze --all
```

GPU单独建环境，按设备选择PyTorch2.9.1兼容的CUDA构建，登记完整版本后缀、驱动、CUDA运行时和设备；不把CPU包当成GPU包。模型的加载、分词和图像处理先在CPU完成。一次只载一个模型，完成并退出进程后再换模型，避免将两个模型的常驻内存计入单模型测量。

下面的下载段只下载清单中的文件，并逐个核字节数和SHA256；原件保存在项目的忽略目录`.references/`。下载失败保留异常和已取得文件，重试时校验已有文件，不切到未固定的main。需要约1.42GB的两份权重文件，缓存与临时文件还需额外空间；这个文件大小不是推理内存需求。

```python
from pathlib import Path
import hashlib
import json
import shutil
from huggingface_hub import hf_hub_download

root = Path.cwd()
lab = root / "labs/99-image-text-alignment"
spec = json.loads((lab / "real-model-spec.json").read_text(encoding="utf-8"))
cache = root / ".references/multimodal-alignment/real-weights"

def verify_file(path, entry):
    if path.stat().st_size != entry["bytes"]:
        raise ValueError(f"size mismatch: {path}")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != entry["sha256"]:
        raise ValueError(f"SHA mismatch: {path}")

for key, model_spec in spec["models"].items():
    target = cache / key
    target.mkdir(parents=True, exist_ok=True)
    for entry in model_spec["files"]:
        destination = target / entry["name"]
        if not destination.exists():
            source = Path(hf_hub_download(
                repo_id=model_spec["repository"], revision=model_spec["revision"],
                filename=entry["name"], cache_dir=cache / "hub"))
            verify_file(source, entry)
            shutil.copyfile(source, destination)
        verify_file(destination, entry)
```

每次离线运行仍先校验清单，设置`HF_HUB_OFFLINE=1`，加载参数使用`local_files_only=True`。CLIP bin采用`weights_only=True`，不能为绕过加载错误切换为任意对象反序列化。SigLIP显式使用safetensors。加载报告的missing/unexpected/mismatched keys必须为空；若不为空，先保存失败，不继续产出匹配结论。

## 2．像素和文字如何进入模型

### 先看两种几何变换

CLIP先把短边缩到224，再中心裁成224×224；SigLIP直接把整幅图缩成224×224。二者都用Pillow bicubic，但取景不同。384×256横图经CLIP变成336×224，中心裁剪从x=56开始；换回原图坐标，相当于横向保留约[64,320)的范围。图案左边原本在x=24，会被裁掉一部分。SigLIP保留全部范围，但圆的宽度会被压缩。观察结果时先保存实际预处理图片，不能把输入差别解释成网络注意力差别。

| 数值步骤 | CLIP | SigLIP |
|---|---|---|
| rescale | `pixel / 255` | `pixel / 255` |
| mean | `[0.48145466, 0.4578275, 0.40821073]` | `[0.5, 0.5, 0.5]` |
| std | `[0.26862954, 0.26130258, 0.27577711]` | `[0.5, 0.5, 0.5]` |
| 输出顺序 | BCHW，float32 | BCHW，float32 |

PNG解码先保留原尺寸RGB数组。输入都是uint8的HWC，不让处理器猜不同图片的通道顺序。保存归一化后的`pixel_values`，需要可视检查时另保存反归一化图，注明四舍五入规则；不要覆盖原图。

### 固定文本长度和补齐规则

CLIP慢分词器取词表与merges，先修复文本、合并空白并小写，再做byte BPE。SigLIP慢分词器使用SentencePiece，并进行小写、ASCII标点删除与空白整理。保留原始caption和实际tokens，不能把清洗后的字符串当原始数据。这里用英文作为共同基线；中文翻译仅供阅读。跨语言实验需要另立文本条件和数据，不能假定CLIP的英语基线自动给出等价中文表现。

两者都在加入特殊符号后检查长度。超长就保存原文、原长度与错误；本协议不静默截断。CLIP右侧用EOS补到77，同时传1/0 attention_mask。SigLIP右侧用EOS补到64，基线不传attention_mask。原因很具体：CLIP取EOS处表示，SigLIP取整个固定序列的最后一个位置，再过线性head。若把SigLIP改成“补到本批最长句子”，句子所在批次变化就可能改变表示，干扰候选集合实验。

下列片段给出输入准备与离线加载。`key`每次取`clip`或`siglip`，`run_id`每次用新名称。它依赖前一块定义的root/lab/spec/cache/verify_file；离线脚本可只复制这些定义与校验函数，**不用重新执行下载循环**。

```python
import os
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import torch
from PIL import Image
from transformers import (CLIPModel, CLIPTokenizer, CLIPImageProcessor,
                          SiglipModel, SiglipTokenizer, SiglipImageProcessor)

key, run_id = "clip", "clip-cpu-001"
output = lab / "results" / run_id
output.mkdir(parents=True, exist_ok=False)
folder = cache / key
for entry in spec["models"][key]["files"]:
    verify_file(folder / entry["name"], entry)
torch.set_num_threads(1)
torch.manual_seed(1603)
Model = CLIPModel if key == "clip" else SiglipModel
Tokenizer = CLIPTokenizer if key == "clip" else SiglipTokenizer
model, loading = Model.from_pretrained(
    folder, local_files_only=True, use_safetensors=(key == "siglip"),
    weights_only=True, dtype=torch.float32, attn_implementation="eager",
    output_loading_info=True)
if any(loading.get(k) for k in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs")):
    (output / "loading-error.json").write_text(json.dumps(loading, indent=2), encoding="utf-8")
    raise ValueError("checkpoint did not load exactly")
model.eval()
tokenizer = Tokenizer.from_pretrained(folder, local_files_only=True)
if key == "clip":
    assert tokenizer.bos_token_id == 49406 and tokenizer.eos_token_id == 49407
    assert tokenizer.pad_token_id == 49407
    processor = CLIPImageProcessor.from_pretrained(
        folder, local_files_only=True, do_convert_rgb=True, do_resize=True,
        size={"shortest_edge": 224}, resample=Image.Resampling.BICUBIC,
        do_center_crop=True, crop_size={"height": 224, "width": 224},
        do_rescale=True, rescale_factor=1/255, do_normalize=True,
        image_mean=[0.48145466, 0.4578275, 0.40821073],
        image_std=[0.26862954, 0.26130258, 0.27577711])
else:
    assert tokenizer.eos_token_id == tokenizer.pad_token_id == 1
    processor = SiglipImageProcessor.from_pretrained(
        folder, local_files_only=True, do_convert_rgb=True, do_resize=True,
        size={"height": 224, "width": 224}, resample=Image.Resampling.BICUBIC,
        do_rescale=True, rescale_factor=1/255, do_normalize=True,
        image_mean=[0.5]*3, image_std=[0.5]*3)

input_dir = lab / "real-model-inputs"
manifest = json.loads((input_dir / "manifest.json").read_text(encoding="utf-8"))
for entry in manifest["files"]:
    verify_file(input_dir / entry["path"], entry)
data = json.loads((input_dir / "dataset.json").read_text(encoding="utf-8"))
canonical = []
for item in data["images"]:
    with Image.open(input_dir / item["file"]) as image:
        assert image.mode == "RGB" and image.size == (item["width"], item["height"])
        rgb = np.array(image, dtype=np.uint8, copy=True)
    assert hashlib.sha256(rgb.tobytes()).hexdigest() == item["decoded_rgb_sha256"]
    canonical.append(rgb)
pixels = processor(images=canonical, input_data_format="channels_last",
                   data_format="channels_first", return_tensors="pt")["pixel_values"]
assert tuple(pixels.shape) == (12, 3, 224, 224)

def prepare_captions(captions):
    limit = 77 if key == "clip" else 64
    rows, masks, records = [], [], []
    for caption in captions:
        text = caption["text"]
        if not text.strip() or any(token in text for token in tokenizer.all_special_tokens):
            raise ValueError("ordinary caption required")
        tokens = tokenizer.tokenize(text)
        ids = tokenizer.build_inputs_with_special_tokens(tokenizer.convert_tokens_to_ids(tokens))
        if len(ids) > limit:
            raise ValueError(f"{caption['caption_id']}: {len(ids)} > {limit}; no truncation")
        if min(ids) < 0 or max(ids) >= model.config.text_config.vocab_size:
            raise ValueError("token ID outside embedding table")
        length = len(ids)
        rows.append(ids + [tokenizer.pad_token_id]*(limit-length))
        masks.append([1]*length + [0]*(limit-length))
        records.append(dict(caption_id=caption["caption_id"], original=text,
                            tokens=tokens, unpadded_ids=ids, length=length))
    kwargs = {"input_ids": torch.tensor(rows, dtype=torch.long)}
    if key == "clip":
        kwargs["attention_mask"] = torch.tensor(masks, dtype=torch.long)
    return kwargs, records

text_inputs, token_records = prepare_captions(data["captions"])
(output / "tokens.json").write_text(
    json.dumps(token_records, ensure_ascii=False, indent=2), encoding="utf-8")
```

CLIP旧config里的eos_token_id=2有兼容分支：实际取输入中最高token ID的位置。这里真正的EOS是49407，仍保留原配置，不擅自改成2号词或给词表加更高的ID。SigLIP配置类默认的bos/eos字段也不能替代实际分词器合同；本协议直接使用分词器确认后的ID。

## 3．CPU先核表示和分数

第一轮用float32、eager、单线程、eval、inference_mode。按image_id顺序逐图编码，文本六句在固定长度下编码一次。两种`get_*_features`返回未经单位化的向量，不能直接拿原始点积当余弦。CLIP视觉是最后CLS经过post-LN再投影，文本是EOS后投影；SigLIP视觉是可学习probe池化，文本是末位置后线性head。不要用平均patch或平均token替代这些出口。

```python
with torch.inference_mode():
    raw_image = torch.cat([model.get_image_features(pixels[i:i+1]) for i in range(len(pixels))])
    raw_text = model.get_text_features(**text_inputs)
    image_norm = raw_image.norm(dim=-1, keepdim=True)
    text_norm = raw_text.norm(dim=-1, keepdim=True)
    if not torch.isfinite(raw_image).all() or not torch.isfinite(raw_text).all():
        raise ValueError("nonfinite features")
    if not torch.isfinite(image_norm).all() or not torch.isfinite(text_norm).all():
        raise ValueError("nonfinite feature norm")
    if (image_norm <= 0).any() or (text_norm <= 0).any():
        raise ValueError("zero feature norm")
    unit_image, unit_text = raw_image/image_norm, raw_text/text_norm
    cosine = unit_image @ unit_text.T
    scale = model.logit_scale.exp()
    bias = model.logit_bias if key == "siglip" else torch.tensor(0.0)
    logits = scale*cosine + bias
    if not torch.isfinite(logits).all():
        raise ValueError("nonfinite logits")
    probability = logits.softmax(-1) if key == "clip" else logits.sigmoid()
    direct = model(pixel_values=pixels[:2],
                   return_loss=False, **{k:v[:3] for k,v in text_inputs.items()})
    direct_error = (direct.logits_per_image-logits[:2,:3]).abs().max().item()
    agrees = torch.allclose(direct.logits_per_image, logits[:2,:3], atol=1e-5, rtol=1e-4)
arrays = dict(pixels=pixels.numpy(), raw_image=raw_image.numpy(), raw_text=raw_text.numpy(),
              image_norm=image_norm.numpy(), text_norm=text_norm.numpy(),
              unit_image=unit_image.numpy(), unit_text=unit_text.numpy(),
              cosine=cosine.numpy(), logits=logits.numpy(), probability=probability.numpy(),
              direct_logits=direct.logits_per_image.numpy())
arrays.update({k:v.numpy() for k,v in text_inputs.items()})
np.savez(output / "cpu-arrays.npz", **arrays)
(output / "score-check.json").write_text(json.dumps(dict(
    logit_scale_parameter=float(model.logit_scale.detach().item()),
    multiplier=float(scale.item()), bias=float(bias.item()),
    direct_max_absolute_error=direct_error, direct_agrees=agrees,
    atol=1e-5, rtol=1e-4, image_ids=[v["image_id"] for v in data["images"]],
    caption_ids=[v["caption_id"] for v in data["captions"]]), indent=2), encoding="utf-8")
if not agrees:
    raise ValueError("preserved arrays: investigate direct/feature score difference")
```

CLIP forward的范数实现是平方求和再开方，SigLIP用norm；上面统一用norm重组，按浮点容差比较，不要求位级一致。打印并保存加载后的倍率与偏置，不能把配置初始化值、论文训练初始化和这份训练完的权重混为一谈。SigLIP的sigmoid值也不是已校准的“图片确实符合句子”的通用置信度。

`cpu-arrays.npz`只是核心数组产物，还应按第7节补全环境与清单。调用入口的每个异常保存到`error.json`，包括类型、消息、阶段、已完成image_id/caption_id，run状态记`error`；部分文件不是完整成功。

### 五组必要控制

1. **候选重排与重复。** 将六句倒序编码，按caption_id还原后比较所有旧pair的原始logit；再复制`text_red_circle`，新ID用`text_red_circle_duplicate`，变成12×7矩阵。固定77/64长度、像素和模型后，旧pair分数应在容差内相同。CLIP行softmax份额会变；SigLIP逐对sigmoid值应保持。重复项要有新ID并保留同concept，不能悄悄删除后宣称模型没变化。
2. **长度与mask。** 对SigLIP另建标为`dynamic_length`的条件，把六句统一裁到这个集合的最长未补齐长度，比较末位置表示；再保持64但传padding mask。二者是在改变输入合同，不要求表示相同，也不拿变化证明sigmoid依赖候选分母。CLIP裁去EOS之后的padding，可与77基线比较。超出77/64另设拒绝控制，保留完整失败文字。
3. **几何。** 对每幅图保存原图、224张量、反归一化视图及两个模型的排序。中心图与横图差异先检查裁剪/压缩。改变尺寸时另立条件，前向传`interpolate_pos_encoding=True`并确保高宽可被patch整除；不将9×8等偶然同网格裁边行为当合法预处理策略。
4. **汇总出口。** 只对第一张中心图、第一句保存patch投影、视觉末层、视觉pool、文本末层与pool、对齐向量。CLIP末层视觉序列尚未整体post-LN，应验证post-LN(CLS)后再投影；SigLIP视觉pool应验证probe head输出，文本pool应验证末位置经过head。保存模块名与shape，不能把同宽向量当同一种表示。
5. **提示模板。** 每类三句已在dataset的templates中固定。每模板分别编码并单位化，再按类平均，最后再次单位化，得到六个原型。若平均向量为零则失败。记录原始18向量和6原型；与单句基线分开。不能看完测试图排序后挑最好模板再叫零样本结果。

同设备/精度基线预登记`atol=1e−5, rtol=1e−4`。每项保存最大绝对差与相对差；参考绝对值小于1e−6的项单列，避免相对误差爆炸误导。排名发生变化时保存候选完整分数与间隔，即使数值差在阈值内也不省略。

矩形检索不调用内置`return_loss=True`。该实现假设当前对角为单正对方阵，不能识别source_group_id，更不能替代本实验的多正关系。评价按ID：图检文R@1/3；文检图R@1/2/4，某个正对出现在前k即为命中；另报前k覆盖了多少个正对。先按分数降序，再按稳定ID升序打破精确平局。正对覆盖率与“至少命中一个”的Recall不能混用。对重复候选控制分别给原始ID排名和按concept去重后的排名，说明分母变化。12图的小材料只报告这一组条件的结果，不冠以模型通用准确率。

## 4．CPU和单GPU资源设计

| 组别 | 保持不变 | 改变项 | 主要产物 |
|---|---|---|---|
| CPU输入/机制 | float32、eager、图batch1、文本固定长度 | 两模型，各12图/6句及五组控制 | 数组、分数、失败与身份 |
| CPU线程 | 同模型、同像素、同候选、B1 | 1与指定线程数 | 实际线程、20个时间、数值差 |
| 单GPU精度 | 同模型、224²、B1、eager | float32与支持的BF16 | 参数/输入dtype、特征与排序变化 |
| 单GPU后端 | 同模型、精度和B | eager与SDPA | 实际后端、误差、时间/内存 |
| 单GPU批量 | 固定224²、候选数6、dtype/后端 | 图B=1,2,4,8,…,128 | 最大通过测试B、下一失败B与错误 |
| 分数矩阵 | 先存固定图文向量 | 候选数与块大小 | score/loss代数一致、计时边界 |

CPU基线不是性能上限；首次可只跑一张图把流程走通，报告subset，随后补足12图。GPU基线显式关闭TF32，参数和浮点输入统一转换为指定dtype，整数token ID保持long；不用autocast。autocast另设组并写出参数存储与算子dtype，不能混称“半精度”。BF16预登记调查门槛`atol=1e−2, rtol=5e−2`，仍报告所有排序变化，不把门槛内当质量一致。

eager用于注意力诊断；SDPA不保证返回可供查看的注意力矩阵。SigLIP的视觉probe池化还调用`torch.nn.MultiheadAttention`，只登记encoder的`attn_implementation=sdpa`不足以证明整模型每个attention都走同一内核。保存相关PyTorch后端设置；不要强推这个CLIP入口不支持的FlashAttention配置。

性能分别测三条路线：

- **双塔在线**：设备就绪的图像tensor和token tensor到两塔及分数完成，文本塔每轮执行。
- **缓存文本检索**：固定六句的单位向量预先放在设备上，每轮只编码图像并做矩阵乘、倍率/偏置；记录缓存字节与身份。
- **仅分数计算**：两边向量都已缓存，仅测矩阵乘及后续计算。不能把这条快路径标成整模型推理速度。

每个矩阵单元新进程，eval与inference_mode，去掉诊断hook/hidden/attention输出。模型及输入上设备后预热5次，设备同步，重置GPU峰值计数，再测20次。每次在开始和结束同步设备，用perf_counter计墙钟，保留20个原始秒数。报告中位batch延迟、nearest-rank p95（升序第19个）、`20B/总秒数`吞吐，以及唯一输入数与执行样本数。基准复制输入可用于负载，但不增加质量评测的独立样本数。

`max_memory_allocated`、`max_memory_reserved`分别列出，并记加载后基线；重置峰值不会卸掉参数。CPU采样RSS需记录采样频率，采样峰值不是精确瞬时峰值。另做端到端路线时，从文件读取开始纳入解码、处理器、分词、H2D和编码，明确是否含模型首次加载/下载；不能与设备就绪前向时间直接比较。

第一次OOM保存异常、B、模型、候选数、精度和峰值，结束该组；下一条件新进程。只说“已通过的最大测试批量”，未搜索中间值就不报精确极限。大候选集合先用有唯一ID的可追溯真实文本，或清楚标注复制输入为压力材料；不能凭空生成语义基准的召回率。

## 5．多GPU先做独立检索分片

每张卡各放完整模型。按**image_id排序后的全局序号**取`index % world_size == rank`，避免使用跨进程不稳定的Python字符串hash。各卡缓存相同六句向量和候选ID，分别编码所分图片，写独立rank目录。合并时验证每个image_id恰好出现一次、每个caption_id一致，再按全局ID计算指标；不平均不同图片的logit。

多卡核对先做12图完整集合，再加只选前11图的尾分片条件，记录各rank实际数量。不要让DistributedSampler自动补样本产生“第12张”，也不要把为空的rank当出错。图像向量和分数与单卡按ID比较；多卡推理不需要DDP或跨卡反向传播。

计时每轮先barrier，各卡启动本地工作，完成后CUDA同步，再barrier结束。记录每rank计算时间与包含最慢rank等待的全局墙钟时间，合并写盘若在外需标注。全局吞吐=实际完成的全局样本数/同一时间窗，不能把不同时窗的各卡吞吐相加。

强扩展固定全局12图，使用可用的1/2/4卡，各卡12/6/3图；弱扩展固定每卡3图，global work随卡数变。弱扩展的重复输入只测负载，记唯一图片数。强扩展速度比`T1/Tp`与效率`T1/(p*Tp)`用同一全局任务；弱扩展另外报告吞吐/单位样本时间，不冒充同工作量加速曲线。

## 6．若研究训练，先冻结全局目标

推理分片不等于对比训练。训练时每张图需要哪些负文本、每个文本需要哪些负图像、哪些同concept配对不能当负例，都要在通信之前写清。DDP同步参数梯度，不会自动把其他卡的特征变成本卡负样本。

### 先做5步的一致性控制

使用小随机塔、固定seed1603、dropout0、float32、无增强、SGD(lr=1e−3,momentum=0,weight_decay=0)、5步，全局N=8对作者指定输入，按全局ID给对角正对。输入只是产生梯度的控制，不用于识别能力结论。单卡8对、2卡每卡4对、4卡每卡2对都从**同一个保存的初始state dict**开始，每步使用完全相同8对和顺序。

选定目标之后才分片：CLIP是两个方向CE平均；SigLIP是全N²对softplus求和除以N，标签按全局关系。先核每一对恰好计入一次，并保存每步loss、图文表示梯度、log倍率/偏置梯度、两塔参数梯度和更新后参数。使用`atol=1e−5, rtol=1e−4`与单卡比较，超限保留，不在看过输出后放宽阈值。

一种清楚的行分片约定如下。rank r有b_r个图像与同数量文本anchor，N为全局对数，p为卡数：

- CLIP本卡计算`A_r`：本卡图anchor对全局文本的CE之和，加本卡文anchor对全局图像的CE之和。全局目标是`sum_r A_r/(2N)`。
- SigLIP本卡计算`A_r`：本卡图anchor对所有全局文本的逐对损失之和。全局目标是`sum_r A_r/N`。
- 若DDP最后对p卡参数梯度取平均，且跨卡特征收集的反向把远端用途的梯度**按和**送回来源，则本卡backward的loss分别用`p*A_r/(2N)`与`p*A_r/N`。日志应另对未乘p的分子求和，再除全局分母，不能把backward用的本卡数值当整局loss。

这个倍率依赖明确的归约合同。若每卡重复算完整全局矩阵、使用detach收集、远端梯度被平均而非求和，或另外给梯度乘了p，就不是上面方案，必须重新推导。尤其不能用普通无梯度all_gather得到全局向量后宣称已经完成联合训练。保留远端feature梯度的数值控制，才能发现这种错误；仅比较loss相同是不够的。

分块方案需要把图像与文本全局ID、有效长度、正对/忽略mask一起传递。SigLIP按行块累加全局分母N；CLIP要跨块累计完整候选log-sum-exp，反向再使用全局归一化结果。ring交换还需验证每块送达、每对只算一次、远端梯度返回来源。Lab99已保存的CPU分块代数对照可作为数值参考，但没有验证网络通信或自动微分all_gather的实现；原公开SigLIP trainer也留有chunked TODO，不能把设计写成它已完成的功能。

N=7尾批另做一致性控制，rank0/1/...采用确定分配，保存b_r，并使用全局N分母而非各卡local mean的简单平均。不允许采样器补重复样本后仍声称7个独立pair。若跨卡收集需等长tensor，padding条目标无效，排除于正负关系、LSE与分母；零有效anchor的rank仍参与必要通信。

**梯度累积还有另一个陷阱。** `p × local_batch × accumulation_steps`描述一次参数更新看了多少样本，不保证这些样本互相作为负例。分别在microbatch内部算loss再累积，和一次global batch的N×N损失通常不同。若研究等价大负样本集合，需保留可微表示或采用有重算与梯度缓存的明确算法，保存完整候选集合和归约推导；不能只把loss除以累积步数。DDP的no_sync还需同时包住forward与backward。[DDP接口合同](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)

### 真正学习任务的三个层次

| 方案 | 可训练部分 | 要回答的问题 | 关键对照 |
|---|---|---|---|
| 冻结表示/线性探针 | 独立分类或匹配head | 现成表示里是否有任务信息 | 固定投影前或投影后出口，不能混用 |
| 联合微调 | 两塔、投影、倍率，SigLIP可含bias | 少量任务资料怎样改变检索 | 冻结视觉、冻结文本、两塔一起训分组 |
| 同条件从零对照 | 同结构随机初始化的两塔 | 更换损失本身带来什么 | 相同数据/划分/增强/初始化/预算，唯一改目标 |

正式数据另选有明确授权的图文对，在下载前写出源版本与许可、image/caption/group ID、去重方法、训练/验证/测试划分、词表与清洗、正对关系、假负处理和未知关系策略。按原始图像或来源组划分，不能同图不同caption跨集合泄漏。12张几何图不承担这份泛化评测。单正对训练采用第6节的目标；若资料明确给出多正对，则另立实验ID：CLIP固定采用Lab99的`clip_mean`（每个正对CE平均，再按两个方向平均），SigLIP将所有已确认正对标为+1。待定关系从有效候选中排除，报告排除数量；没有有效正对的anchor在采样时拒绝并留记录。不能继续用只生成对角标签的内置loss。

为一个可执行小规模微调计划，预登记3个seed、224输入、上面的固定77/64文本、无随机增强基线、全局有效batch32、AdamW(lr=1e−5,betas=(0.9,0.999),eps=1e−8,weight_decay=0.01)、2000步、前100步线性warmup后cosine到0、每100步在完整验证集评测。bias/LayerNorm/log倍率不做weight decay；明确允许学习的参数名单。验证集R@1双向均值选最佳checkpoint，保存最后checkpoint；若并列取较早step，测试集只在最终选定后评一次。3个seed全部报告，不挑最好一次。预算不足就预先减步数并改实验ID，不能把未跑的2000步补成记录。

这是待执行的比较方案，不是对所有数据最优的超参数，也不是对原论文训练的复现。训练时保存全局实际pair数、图文清单、温度/偏置轨迹、每步原始loss、验证指标、学习率、AMP/scaler状态（若启用）、优化器/RNG/采样器状态、恢复点和异常。恢复运行要核checkpoint与下一个batch ID，不能重新洗牌却声称严格续训。只有显存不足时再设计参数分片/模型切分，记录每卡参数和激活边界；不要把DDP复制说成单模型分散存放。

## 7．如何接收结果

每个run至少有`run.json`（完整软硬件环境、源SHA、条件、时间与状态）、输入/模型文件清单、tokens及长度、processor完整配置、原图和处理后tensor身份、原始/单位化特征与范数、学习到的倍率/偏置、余弦/logit/相应概率、ID排序与正对表、逐项比较结果、异常、产物manifest。性能组另有每次时间/同步边界、预热/重复数、allocated/reserved或RSS口径；多卡另有rank分配、通信/归约合同、无重漏合并证明。训练组保存第6节所列轨迹和可恢复状态。

读取npz时用`allow_pickle=False`；所有JSON禁止NaN/Infinity，缺测用null并附`not_run`/`unsupported`/`error`，不要填0。只有某组必需文件、身份和检查齐全，才将它记成completed。结果分为四层：输入合同通过、数值机制通过、设备性能有实测、任务质量有独立评测；完成前一层不自动得到后一层。

## 一手来源与范围

- [CLIP固定检查点](https://huggingface.co/openai/clip-vit-base-patch32/tree/3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268)、[SigLIP固定检查点](https://huggingface.co/google/siglip-base-patch16-224/tree/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed)：采用的模型卡、配置、分词文件和权重身份；不引用模型卡训练耗时作为这份权重的复现成本。
- [CLIP模型源码](https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/clip/modeling_clip.py)、[SigLIP模型源码](https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/siglip/modeling_siglip.py)：本文采用Transformers4.57.3的结构/入口合同。
- [CLIP原论文](https://proceedings.mlr.press/v139/radford21a.html)、[SigLIP v4](https://arxiv.org/abs/2303.15343v4)：目标、实验与版本范围。本文的多正关系、原创输入和资源控制是教学实验设计，不冒充原论文训练配置。
- [ftfy6.3.1](https://pypi.org/project/ftfy/6.3.1/)、[SentencePiece0.2.1](https://pypi.org/project/sentencepiece/0.2.1/)、[protobuf6.33.2](https://pypi.org/project/protobuf/6.33.2/)：选定依赖版本。保留各软件与模型原有许可；本协议未复制上游实现代码。
