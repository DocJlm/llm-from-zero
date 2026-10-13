# 让视觉连接器接上真正的模型：CPU至多GPU实验协议

打开`real-model-inputs/images/red_circle_center.png`：白底上只有一个红圆。上一节的双塔可以给“红圆”和“蓝方块”打匹配分；这里要让语言模型按顺序生成`A red circle.`。要检查的不只是最后一句话，还包括图片变成了多少个位置、哪些位置产生损失，以及冻结语言模型后连接器有没有收到梯度。

本协议采用一个固定的LLaVA-1.5转换检查点，把问题落到具体文件和输入上。Lab100的Q-Former、Resampler和双门算例继续用于解释另外两类连接方式；它们不与本协议的LLaVA运行混成“同条件架构排名”。原始Flamingo作者实现并未公开，不能用另一个实现替它填写结果。

## 1．先固定比较的对象

| 项目 | 本协议的固定值 |
|---|---|
| 检查点 | `llava-hf/llava-1.5-7b-hf` |
| revision | `b234b804b114d9e37bb655e11cbbb5f5e971b7a9` |
| 模型类 | `LlavaForConditionalGeneration` |
| 采用运行库 | PyTorch2.9.1、Transformers4.57.3 |
| HF源码 | `47b0e478f324b54f177ea7998a0791870fdd0324` |
| 视觉侧 | CLIP ViT-L/14-336，宽1024，24层，取倒数第二层，去CLS |
| 连接器 | 1024→4096→4096，两层带bias线性层，中间GELU |
| 语言侧 | 32层、宽4096、32个Q头与32个KV头、上下文4096 |
| 每张图的位置 | 24×24=576个；这不是1.5-HD切块流程 |
| 词表边界 | 分词器32002项，模型32064行；不resize |
| 特殊位置 | BOS=1，EOS=2，image=32000，pad=32001，忽略label=−100 |

`real-model-spec.json`列出13个小文件和3个权重分片的大小、SHA256、版本及完整实验条件。小文件已经本地校验；权重身份来自远端LFS声明，下载后仍须逐文件核对。三分片共14,126,946,048字节，不能将“约14GB文件”解释为“14GB显存足够”。模型卡声明的Llama2许可与代码Apache许可分别适用，使用权重前应阅读该固定模型卡及适用条款。

这份转换版与作者2023年代码有实质差别。作者通过−200哨兵在模型内部插入向量；本协议先把一个`<image>`展开成576个词表内占位token，再由模型替换embedding。作者的指令微调脚本先填方形，转换版processor默认中心裁剪。历史慢分词器、对话模板和训练掩码也不能直接换成这里的fast tokenizer。版本对照见[作者实现阅读](../../research/reading/multimodal-connector-sources-v1.md)和[1.5论文阅读](../../research/reading/multimodal-llava15-paper-v1.md)。

## 2．素材、分组与预先确定的评价

`real-model-inputs/dataset.json`有12幅原创PNG：红、蓝、绿分别配圆和方块，每个组合各有居中方图和左侧横图。图片原件与Lab99逐字节相同；文件SHA和解码RGB的SHA都在清单中。每幅图配两个问题改写和一个答案，共24个单图样本。目标答案来自绘图程序的设定，不是从模型输出反推。

| 分组 | 组合 | 图数 | 问答数 |
|---|---|---:|---:|
| train | 红圆、红方、蓝圆、绿方 | 8 | 16 |
| validation | 蓝方 | 2 | 4 |
| test | 绿圆 | 2 | 4 |

同一`source_group_id`的两个视图、两个问题改写始终同组。蓝色、绿色、圆、方均在训练侧出现，留出的组合不同；但所有素材都出自同一绘图程序，只有六个概念。可以称为“这个小任务的组合留出检查”，不能称作现实照片的泛化基准。推理基线可以记录全24例；训练中的参数和checkpoint选择只看train/validation，test只在选定后使用。

另有4个诊断输入：两张图正序与倒序、没有图片却询问图像、红圆配“蓝方为什么蓝”的错误前提。单图24例与诊断4例分栏。LLaVA-1.5论文明确缺少多图训练支持，processor能接两张图并不补上这种能力；正反序结果只用于观察边界。

单图报告保留原始生成ID、未清洗文本、停止原因和完整输入ID。预先确定两种评分：

- **严格短句匹配**：Unicode NFKC、首尾空白去除、大小写折叠、连续空白合一、只去掉末尾一个句号后比较。额外解释、同时提两个颜色或两个形状、空输出都不算严格匹配。保存归一化后的字符串，不只报分数。
- **属性核对**：另外由人工逐例记录颜色、形状是否正确，以及是否有矛盾或无依据内容。保留判定文字和原回答，不用“只要包含red/circle就算对”的子串规则。四条诊断分别按dataset中的人工预期记录，不混入单图准确率。

声明分母固定为该组的全部样本数。运行失败、超时、达到32个新token上限都保留状态；缺失输出不能从分母悄悄消失。报告严格正确数、已完成数、失败数和总数。达到长度上限的回答同时标记截断，即使已出现正确短句也须可见。

## 3．不用权重也能先核完整输入

固定CPU输入环境：Python3.13.7、NumPy2.3.5、Pillow12.3.0、tokenizers0.22.1、Jinja2 3.1.6、huggingface_hub0.36.0、safetensors0.7.0及上述Torch/Transformers。fast tokenizer使用已有`tokenizer.json`，本路径不需要SentencePiece/protobuf。保留`pip freeze --all`及`pip check`；GPU另建环境，登记2.9.1的实际CUDA构建、驱动和设备。

从项目根目录运行输入检查，不下载权重、不构造7B模型：

```powershell
python labs/100-visual-language-connectors/prepare_real_inputs.py --model-dir .references/multimodal-connector/model-intake-v1/model --output labs/100-visual-language-connectors/results/my-input-check
```

`--output`必须是本Lab的全新results子目录。使用发布源码时，若忽略目录尚无小文件，可先按第4节仅下载清单中`provenance=locally_verified_small_file`的13项。模型目录可放到其他位置，再传实际路径。脚本将两种几何条件分别记录：

1. `native_center_crop`：短边缩到336，再中心裁剪336平方，按固定CLIP均值/标准差归一化。
2. `author_pad_then_native`：先按RGB(122,116,104)填到正方形，再执行同一原生processor。这里只借用作者填充规则，不声称恢复了作者全部训练分布。

原图、预处理数组、问题、模板文字、全部ID和offset、label区间均保留。横图可能在中心裁剪中丢掉左侧图案，不能把输入已丢失的信息归因于连接器。两种处理结果分开计分和训练，不在一个batch里随意混用。

`real_model_io.py`明确支持“一轮用户文字与0/1/2张顺序图片，以及一个可选答案”。普通文本不允许带保留token或角色标记；超出范围应另立合同。它检查每例的图片数、解码身份、576倍位置数、像素数，再合batch。只比较全batch的视觉元素总数，会漏掉图片跨样本错配。

训练把固定模板加在答案后的一个额外空格排除，再把答案字符区间映射到图片展开后的坐标。一个token可以跨到相邻空白，但不能带入角色文字；答案区间单独解码必须等于原答案。每例末尾显式加且只加一个EOS目标。图像、BOS、问题、角色及padding不计损失。labels不预先移位，由模型因果loss执行一次。

这是有实际失败依据的选择：固定库的内置助手mask在已查0/1/2图样本上全0；第一版自有规则又因尾空格合并选入下一轮`USER`的`US`。两份失败证据均保留，采用的修订版不把“旧测试全绿”当作正确性证明。详见[处理器和标签检查](../../research/connector-processor-validation-v1.md)。

训练右padding，推理左padding，attention_mask与labels分别处理。单图大约新增576个位置，限制必须在图片展开之后检查。推理要求`实际输入长度+32<=4096`；训练含答案/EOS总长不超过4096。拒绝静默截断图片或答案。批量图片按“样本顺序，再样本内图片顺序”展平；纯文字样本不塞一张语义黑图。

## 4．单独下载与离线加载

以下代码块是供实施模型实验的片段，按说明顺序放入新脚本执行。其来源和语法检查记录在维护台账；模型结果必须由实际运行产生。下载与推理分成两个脚本，避免重跑推理时触发联网。

下载片段从项目根目录运行；`weights=False`时只取小文件。打算运行7B模型时才改为True，事先确认磁盘与适用条款。下载不会启动付费GPU服务：

```python
from pathlib import Path
import sys
import shutil
from huggingface_hub import hf_hub_download

root = Path.cwd()
lab = root / "labs/100-visual-language-connectors"
sys.path.insert(0, str(lab))
from real_model_io import read, verify_file
spec = read(lab / "real-model-spec.json")
cache = root / ".references/multimodal-connector/real-weights-v1"
cache.mkdir(parents=True, exist_ok=True)
weights = False
for entry in spec["files"]:
    if not weights and entry["provenance"] != "locally_verified_small_file":
        continue
    destination = cache / entry["name"]
    if not destination.exists():
        acquired = Path(hf_hub_download(repo_id=spec["repository"], revision=spec["revision"],
                        filename=entry["name"], cache_dir=cache / "hub"))
        verify_file(acquired, entry)
        shutil.copyfile(acquired, destination)
    verify_file(destination, entry)
```

离线脚本开头，先固定环境变量，再导入运行库。默认CPU float32/eager、一次一个样本。权重缓存文件及临时副本还需额外磁盘；加载时可能有额外RAM峰值，先核资源再执行。

```python
import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
from pathlib import Path
import sys
import json
import torch
from transformers import LlavaForConditionalGeneration

root = Path.cwd()
lab = root / "labs/100-visual-language-connectors"
sys.path.insert(0, str(lab))
from real_model_io import read, verify_file, load_local, prepare, collate
cache = root / ".references/multimodal-connector/real-weights-v1"
spec, processor = load_local(cache)
for entry in spec["files"]:
    verify_file(cache / entry["name"], entry)
output = lab / "results" / "my-pretrained-cpu-001"
output.mkdir(parents=True, exist_ok=False)
torch.set_num_threads(1)
torch.manual_seed(1604)
device, dtype = torch.device("cpu"), torch.float32
torch.backends.cuda.matmul.allow_tf32 = False
torch.backends.cudnn.allow_tf32 = False
model, loading = LlavaForConditionalGeneration.from_pretrained(
    cache, local_files_only=True, use_safetensors=True, weights_only=True,
    dtype=dtype, attn_implementation="eager", output_loading_info=True)
(output / "loading.json").write_text(json.dumps(loading, indent=2), encoding="utf-8")
if any(loading.get(k) for k in ["missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs"]):
    raise ValueError("loading mismatch; keep evidence and stop")
model.to(device).eval()
data = read(lab / "real-model-inputs/dataset.json")
images = {row["image_id"]: row for row in data["images"]}

def on_device(batch):
    return {k:v.to(device=device, dtype=dtype if v.is_floating_point() else v.dtype)
            for k,v in batch.items()}
```

不手改checkpoint键名，也不先resize embedding。固定HF版本有旧键兼容映射；若加载检查仍失败，保存错误后调查，不能设置忽略不匹配继续出结论。重试必须用新run目录，原日志保留。

## 5．先看前向，再看生成

先选一条训练格式样本做teacher forcing：答案作为历史输入的一部分，逐token预测下一个目标。它用于核损失，不算自由生成的答对率。只在诊断运行保存hidden states；性能测量要关掉这些大数组。

```python
import torch.nn.functional as F
example = data["examples"][0]
row = prepare(example, images, processor, training=True)
batch = on_device(collate([row], training=True))
with torch.inference_mode():
    result = model(**batch, use_cache=False)
    shifted = batch["labels"][:, 1:].reshape(-1)
    logits = result.logits[:, :-1].float().reshape(-1, model.config.text_config.vocab_size)
    n = int((shifted != -100).sum())
    summed = F.cross_entropy(logits, shifted, ignore_index=-100, reduction="sum")
    manual = summed / n
assert n > 0
if not torch.allclose(result.loss.float(), manual, atol=1e-6, rtol=1e-5):
    raise ValueError("causal loss mismatch")
torch.save({"logits": result.logits.cpu(), "labels": batch["labels"].cpu(),
            "target_count": n, "loss_sum": summed.cpu(), "loss_mean": manual.cpu()},
           output / "teacher-forcing.pt")
```

浮点容差用于核相同计算，不能把容差内解释为回答语义一致。进一步核视觉塔输出`[1,577,1024]`，所选去CLS特征`[1,576,1024]`，投影`[1,576,4096]`；在语言输入中恰好替换576个位置。冻结后的梯度检查另外执行，不能在inference_mode里训练。

生成从只含用户部分的输入开始，不能把正确答案也喂给模型。遍历24个单图及4个诊断、两种几何条件，共56次独立生成。这里逐例执行以免把batch补齐与图像配对混入初次诊断：

```python
records = []
for geometry in spec["geometry_policies"]:
    for example in data["examples"] + data["diagnostics"]:
        record = {"id": example["id"], "geometry": geometry}
        try:
            row = prepare(example, images, processor, training=False, geometry=geometry)
            batch = on_device(collate([row], training=False))
            prefix_length = batch["input_ids"].shape[1]
            with torch.inference_mode():
                generated = model.generate(**batch, do_sample=False, num_beams=1,
                    max_new_tokens=32, use_cache=True, repetition_penalty=1.0,
                    length_penalty=1.0, bos_token_id=1, eos_token_id=2, pad_token_id=32001)
            if not torch.equal(generated[:, :prefix_length], batch["input_ids"]):
                raise ValueError("generated sequence prefix mismatch")
            tail = generated[0, prefix_length:].tolist()
            record.update(status="completed", input_ids=row["input_ids"], output_ids=tail,
                raw_text=processor.tokenizer.decode(tail, skip_special_tokens=False),
                text=processor.tokenizer.decode(tail, skip_special_tokens=True),
                stop_reason="eos" if tail and tail[-1] == 2 else "length_limit")
        except Exception as exc:
            record.update(status="failed", error_type=type(exc).__name__, error=str(exc))
        records.append(record)
        (output / "outputs.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
```

遇OOM或设备故障时，终止该进程并登记尚未执行的样本；不要在残留状态里继续计时。上面异常保存用于保留证据，不是允许把故障后的性能数值继续汇总。其他样本级错误可逐项记录。最终记录必须覆盖56个预声明格子，未执行单列。

换图对照先保持问题不变，比较红圆与蓝方的原回答；再固定图改问题。双图正反序不要求输出字符串相等，而检查“第一张/第二张”的指代是否随图片顺序改变。没有图时“仍答红圆”不证明视觉能力；错误前提问题若直接解释蓝色，须保留这种迎合。推理结果没有预先编好的成功分数。

## 6．只训练连接器时，冻结什么

适配是在已经训练好的LLaVA-1.5上继续20个optimizer step，不能称为复现论文558K对齐或665K指令训练。固定原生几何作为主训练条件，pad作为独立条件；不因验证分数不好临时挑一种预处理替换主结果。

| 模块 | 参数梯度/更新 | 前向自动微分 |
|---|---|---|
| 视觉塔 | 冻结 | 输入像素不求梯度时无需保留视觉参数图；输出仍正常送projector |
| 两层projector | 开启，四个参数张量 | 开启 |
| 语言embedding、32层decoder、最终norm与head | 冻结 | 仍要保留对projector输出的导数 |

`eval()`控制dropout等行为，不是冻结；整个模型套`no_grad()`会切断需要的梯度。基线全部FP32，模型eval但自动微分开启，AdamW仅接收projector参数。这样训练目标是连接器参数，同时保持无dropout的受控比较。

```python
model.requires_grad_(False)
model.model.multi_modal_projector.requires_grad_(True)
model.eval()
model.config.use_cache = False
trainable = [(name, p) for name, p in model.named_parameters() if p.requires_grad]
assert len(trainable) == 4 and all("multi_modal_projector" in name for name, p in trainable)
optimizer = torch.optim.AdamW([p for name,p in trainable], lr=1e-5,
                            betas=(0.9,0.999), eps=1e-8, weight_decay=0.0)
train_rows = [prepare(e, images, processor, training=True) for e in data["examples"] if e["split"] == "train"]
generator = torch.Generator().manual_seed(1604)
order = []
for _ in range(5):  # 5 passes x16 examples /4 global examples =20 updates
    order.extend(torch.randperm(len(train_rows), generator=generator).tolist())
history = []
for step in range(20):
    chosen = [train_rows[i] for i in order[step*4:(step+1)*4]]
    total_targets = sum(row["target_count"] for row in chosen)
    if total_targets <= 0:
        raise ValueError("empty effective target window")
    optimizer.zero_grad(set_to_none=True)
    loss_sum = 0.0
    for row in chosen:  # microbatch1; accumulate to4 examples
        batch = on_device(collate([row], training=True))
        n = row["target_count"]
        loss = model(**batch, use_cache=False).loss
        (loss*n/total_targets).backward()
        loss_sum += float(loss.detach())*n
    if not all(p.grad is not None and torch.isfinite(p.grad).all() for name,p in trainable):
        raise ValueError("missing or nonfinite projector gradient")
    grad_norm = torch.nn.utils.clip_grad_norm_([p for name,p in trainable], max_norm=1.0,
                                              error_if_nonfinite=True)
    optimizer.step()
    history.append(dict(step=step+1, ids=[r["id"] for r in chosen], targets=total_targets,
                        loss_sum=loss_sum, loss_mean=loss_sum/total_targets, grad_norm=float(grad_norm)))
    (output / "train-history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
```

这是一个更新循环片段；完整实验同时执行下面的选择与保存约定，不能只跑循环就填写“训练验收通过”。每个种子1604/1605/1606都从同一原始checkpoint重新加载，不沿用上一种子的optimizer。batch顺序、参数SHA、优化器状态、全部RNG状态、步数和loss分子/分母一起保存。学习率固定，无warmup、无schedule；这是一份小任务设计，不声称最优超参数。

在step0/5/10/15/20对validation做teacher forcing，汇总所有有效目标的NLL；最低者入选，完全相同时取更早step。每次存projector四张量及SHA和基座revision；step0允许入选，训练失败不能被强行解释成改善。选定后在4个test例上生成并报告严格短句与人工属性，再列train/validation防止把记忆当泛化。三种子逐个列结果，小样本不造显著性结论。

需有三个对照：原始checkpoint零更新、只训练原有projector、固定种子重置两层projector后按同一20步训练。重置在CPU FP32下用对应种子的独立`torch.Generator`，依次对linear_1、linear_2权重采样均值0、标准差0.02的正态分布，两个bias置0，保存初始化数组和SHA，再搬到目标设备；语言/视觉权重保持原件。重置失败不证明这种连接方式不能学，只说明本任务这点训练不足。若加LoRA或解冻LM，另立组、记录参数数量与预算，不能仍叫“只训练连接器”。

第一步及末步逐参数核冻结权重不变，四个训练张量的grad存在性、范数、参数差分别记录。`grad=None`、精确0、小浮点值不是同一种状态。激活检查点另开条件：非重入`use_reentrant=False`，`use_cache=False`，语言模块进入训练路径但dropout保持0，并对照同输入梯度和更新。仅调用enable却一直eval，可能没有真正重算。

## 7．资源算术与单GPU矩阵

参数数由固定配置和层定义推导，未读取权重payload逐张量验证：

- 语言侧（含独立embedding/head）：6,738,939,904。
- 视觉塔：303,507,456。
- 连接器：`1024×4096+4096+4096×4096+4096=20,979,712`。
- 合计7,063,427,072；乘2字节恰与远端index声明的14,126,854,144字节张量payload一致，分片文件另有头部开销。

| 存储项 | 计算值 | 还没有包含什么 |
|---|---:|---|
| 全参数FP16/BF16 | 13.157GiB | 激活、缓存、临时张量、加载峰值、运行库 |
| 全参数FP32 | 26.313GiB | 同上 |
| projector FP32权重 | 0.0782GiB | 它已在全模型权重中，不再重复加 |
| projector FP32梯度+Adam两份矩 | 0.2345GiB | 已存权重以外的额外量；非全部训练显存 |
| 全参数FP32+FP32梯度+两矩 | 105.253GiB | 是解冻全模型的朴素状态算术，未含激活等 |
| 本模型B1、4096位置FP16标准KV | 2GiB | 其他缓存格式、batch、临时attention另算 |

KV公式为`2×层数×KV头数×head_dim×序列长度×batch×每元素字节`。此检查点是32个KV头，不按GQA小模型的KV数估。prefill中的576视觉位置也占序列和KV。单张图投影向量576×4096，进入每层语言计算；只训练约2100万参数仍需完整冻结底座和向它反传所需的激活。

不要由表给出“某显卡一定能跑”。先从一个样本、最短问题和32新token开始，实测加载、prefill、生成、反向、optimizer step各阶段峰值。显存不足先保存失败矩阵格，再另设batch/checkpoint/offload/精度条件；不静默量化或裁输入。4/8bit需要独立固定量化实现、配置、权重和误差检查，本协议基线不使用。

单GPU条件按一次只改一项设置：FP32/eager为计算基线；支持时比较BF16、再比较SDPA；batch=1/2/4逐档，实际展开序列约600与双图约1200；生成长度32与128另立延长组并重新检查4096上限。这里双图档为输入成本诊断，不作为能力基准。训练基线FP32；混合精度另用FP32参数和optimizer状态、BF16 autocast，先检查支持情况，记录实际算子/梯度dtype，不把BF16存储与autocast混称一种条件。

BF16与FP32比较预登记调查阈值`atol=1e-2, rtol=5e-2`，FP32同路径`atol=1e-6, rtol=1e-5`。同时报告logit误差、损失误差、argmax变化及完整回答。接近决策边界的logit小差也可能改变文本，阈值不作语义等价证据；超过阈值先调查，不事后放宽。

性能每格新进程，固定设备、电源状态、线程、dtype、后端和输入。拆分：文件解码/processor、视觉+projector、语言prefill、逐token decode、端到端；缓存视觉特征的速度另列，不能当完整系统速度。诊断hook、hidden states、output_scores关闭，预热5次，正式20次；GPU每轮计时边界同步，保存全部原始耗时。报告中位数、nearest-rank p95（20次排序第19个）、实际新token数/秒以及峰值allocated/reserved。CPU另记进程峰值RAM；CUDA峰值不是主机RAM。

## 8．多GPU：先分清复制与切分

**分片推理**：同一checkpoint各卡完整一份，按样本ID均匀分配，合并时核28例×2几何既不重也不漏。用于吞吐，不能降低单卡模型权重占用。各rank输出独立文件，计整个作业从同步起点到最慢rank结束的墙钟；总token除以作业时长，不能简单相加不同计时窗的tokens/s。

**DDP适配**：每卡仍有完整模型，只同步projector梯度；先设置冻结表，再包DDP，再创建optimizer。所有rank在包装前具有相同参数、顺序和配置，图片/文字输入由采样器分配，DDP不会自动切输入。选world_size=2或4，global batch仍4；每rank microbatch1，累积次数分别2或1，与单设备累积4作同一更新比较。不使用自定义通信hook或join缩放。相关约定依据固定[PyTorch2.9 DDP文档](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)。

设一个更新窗内rank r、微批a的交叉熵和为`S[r,a]`，有效目标数为`N[r,a]`。要优化的是：

```text
N_total = sum over r,a N[r,a]
L_global = (sum over r,a S[r,a]) / N_total
每个rank每个微批反传：world_size * S[r,a] / N_total
```

因为标准DDP最后平均各rank梯度，乘world_size正好抵消这次平均。N_total在前向前从已准备labels的`[:,1:]!=-100`计数，并对整个累积窗all-reduce一次；不是仅当前微批的分母。不再除累积次数。前几个微批把forward和backward一起放在`ddp.no_sync()`内，最后一个正常同步；同步之后再clip一次和step一次。

例如rank0有2个目标、损失和2，rank1有6个目标、损失和12，正确均值14/8=1.75；平均本地均值(1+2)/2=1.5。该算术适用于梯度的线性加权。实际单图集答案刚好都是5个目标，不能仅用它证明变长情况正确；校验必须另用2对3目标的tiny样本或Lab100的W路线。CPU tiny程序只模拟顺序计算的两个rank，不代表通信已经执行。

本数据16个训练例、global batch4可以整除；不得为凑batch重复采样却不登记。所有rank每窗都有非空目标和相同微步数；未来加入空样本要先排除并重新冻结计划，不让某rank跳过collective导致卡死。全局分母0、任一rank非有限loss/grad或OOM时，将错误同步给其他rank终止全作业，不只让一张卡继续更新。

DDP验收先用两rank随机tiny模型，对同一全局batch的loss和projector完整梯度与单设备参考比较，再比较一次SGD更新；通过后才换7B/AdamW。每rank记录样本ID、目标数、本地分子、全局分母、归约前后梯度摘要、参数SHA与退出码。真实通信测试要记录torchrun命令、backend、网卡/拓扑、设备映射与world_size。不能把两条单卡脚本叫DDP。

**FSDP切分**：要降低每卡权重和状态占用，另设PyTorch2.9 FSDP1 FULL_SHARD设计，明确不混用新版本FSDP2参数。对CLIP编码层、Llama decoder层从内向外包装；projector作为独立可训练包装，剩余embedding/head等由根包装管理。`use_orig_params=False`时每个包装管理的原始参数须全部冻结或全部可训，因此不能把冻结LM和可训projector平铺进同一单元。所有层的集合访问必须经过其FSDP forward，不能旁路调用内部未包装子模块；分布式clip使用根FSDP的`clip_grad_norm_`且所有rank参与。见[固定2.9 FSDP约束](https://docs.pytorch.org/docs/2.9/fsdp.html)。

先采用无CPU offload、FP32、每rank一个microbatch/每步的基线；N_total缩放与上面相同，待梯度一致性通过后再开BF16/checkpoint和累积。单个包装的全参数仍会在前向临时聚合，激活/通信buffer/最大层决定峰值，不能仅算`总参数/world_size`。加载必须先在CPU取得固定权重，再逐单元搬运和切分，记录加载峰值；若主机RAM也不足，需另设计并验证分片加载流程，不能偷偷退回随机权重。

FSDP验收同样先tiny两rank，再7B；比较全局loss、聚合后的projector梯度与一次更新，检查冻结参数和按rank切片覆盖。训练保存用FSDP的state-dict/optimizer-state API，所有rank按同一顺序参与；可保存分片状态加布局元数据，或受内存预算约束聚合到CPU。恢复同布局后重放下一固定batch，比对loss/step/optimizer矩/RNG；导出projector用于普通推理时显式聚合并核SHA。不能直接拿底层`module.generate()`绕过切分生命周期；生成评价在恢复出的普通完整模型或另验证的分布式生成路径上进行。

## 9．产物与通过标准

每次run至少保存：源码及spec/输入manifest身份；环境完整版本与设备；准确启动命令；各例prompt/ID/mask/图像顺序/像素身份；原始输出或异常；teacher-forcing分子分母；冻结表、参数数量、梯度与更新；训练顺序/seed/验证选择/checkpoint；计时原始数列与内存；退出状态及逐文件SHA。训练恢复还需要optimizer状态、CPU/CUDA RNG及数据游标。checkpoint文件保持私有、单独记录适用许可，不把上游权重提交到源码仓库。

通过标准分开写：

| 检查 | 通过意味着什么 | 不意味着什么 |
|---|---|---|
| 逐文件SHA及输入104记录 | 固定版本、图像/文字/label合同一致 | 模型回答正确 |
| tiny前向/反向/缓存 | 固定HF代码在该随机小配置上满足合同 | 7B质量或真实多GPU通信通过 |
| 预训练teacher forcing | 实际7B加载和目标loss一致 | 自由生成答对 |
| 56格生成及人工记录 | 所有预声明输入都有结果/失败状态 | 多图能力已经获得 |
| 20步适配和验证选择 | 固定实验可复核，包括不改善的结果 | 复现大规模论文训练 |
| DDP/FSDP对照与恢复 | 实际通信、切分及下一步恢复满足条件 | 单卡tiny能代替多卡验收 |

输入检查与tiny CPU实际结果在[维护验证记录](../../research/connector-model-protocol-validation-v1.md)中；GPU、预训练权重运行和模型质量有独立状态，未产生的数据保持空缺。读者可以按自己的资源选择层级，完成一个层级后只陈述该层级提供的证据。
