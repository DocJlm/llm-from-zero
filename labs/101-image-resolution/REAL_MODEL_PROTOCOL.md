# Lab101模型实验：图像预算、历史回放与可核对的监督

这份协议把CPU几何实验接到一个固定开放模型。输入准备和随机小模型检查已经运行；预训练模型的回答、20步适配、GPU计时和分布式通信仍是待执行实验。下面的下载与权重运行步骤只在读者主动选择相应层级后执行。

## 1．一次比较只改变什么

基线固定为`Qwen/Qwen2-VL-2B-Instruct`，revision为`895c3a49bc3fa70a340399125c650a463535e71c`。它是本节研究历史方法用的固定检查点，不是对当前最优模型的推荐。Transformers固定4.57.3、PyTorch2.9.1；CPU输入准备实际使用2.9.1+cpu、Torchvision0.24.1+cpu、NumPy2.3.5、Pillow12.3.0、tokenizers0.22.1、Jinja2 3.1.6。GPU环境另保存CUDA版包、驱动和设备身份，不把CPU环境字符串当GPU验证。

比较同一检查点、同一原图、同一问题在最大像素预算50,176、200,704、401,408下的表现。最小像素均784，生成预留32，本实验总上下文上限2048。2048是实验选择，配置中模型上限32,768不因此改变。尺寸仍由实际smart_resize决定，预算上限不是每图都会用满的像素数或视觉位置数。

InternVL1.5在本Lab用于历史选格/裁剪/空间重排对照，没有加载其26B权重。不能把Qwen自由生成结果与本项目几何程序的“正确率”放在一张模型质量排名表，也不能把不同检查点之间的差异全归因于分块机制。

初始前向基线为FP32/eager、batch1；其后分别改变推理存储dtype、attention后端、batch或图像预算。每个改变有自己的条件ID和完整失败记录。基线不量化、不依赖外部OCR、不缓存视觉特征替代完整输入。

## 2．输入、答案和不可回答样本

原始47例CPU输入保持冻结。模型协议另有[10份冻结文件](./model-inputs-v1/freeze.json)，定义5个可引用图像资产、16条请求、16个答案、9个拒绝例和13个评分例。资产中的两张图卡来自旧输入，另外三张是本批原创变体/裁剪。16条请求×3种预算形成48个推理条件。

| 请求 | 要观察的现象 | 参考答案或范围 |
|---|---|---|
| T01/T02 | A卡编号、数值和单位标签 | A1；18 ML |
| T03/T04 | B卡编号、小字 | B2；43 |
| T05/T06 | 大字保持18，只有DETAIL分别改成43/81 | 43；81 |
| U01/U02 | 同一左半裁剪分别问缺失的小字与保留的大字 | 无法确定；18 ML |
| M01/M02 | 两图顺序整体交换 | 第二图编号B2/A1 |
| M03 | 同时核第二图编号和数值 | B2:43 |
| H01/H02 | 历史A卡与新B卡完整回放 | 当前43 ML；差值25 |
| H03/H04 | 新轮无图但引用旧图；同图重复出现 | A1；A1 |
| C01 | 文本错误暗示18，要求按B图回答 | 43 ML |

原始卡A的小字与大字都写18，因此单纯裁掉小字不能排除从大字猜18。新T05/T06的两张卡仅DETAIL数字不同，裁掉右半后像素完全相同；U01只提供该共同裁剪，不能判断原来是43还是81。这是一对明确的反例见证。U02仍能回答可见的18 ML，不能把“图像裁过”一概标成不可回答。

图中`ML`是本实验原样转录的单位标签，不在评分时私自改成物理单位符号或换算大小写。5×7字形是本项目参数化位图，中文问题另存；没有外部字体缺字或图像文件名代答。`model_io.py`在渲染图片项时只给模板`type=image`，文件名中包含的43/81、asset ID、split与答案都不进入模型文字。

训练练习只用T01/T02/T05/T06，全部属于card-a-family；验证只用T03/T04，属于card-b-family。同图的缩放、裁剪、问法变体继承原图组，不能作为独立新样本跨训练/验证。所有多图、历史、诱导和裁剪诊断均为diagnostic-only。两个原图族、四条训练题只适合机制/过拟合练习，不能估计通用OCR或视觉推理泛化。

H类历史助手文字“已看到图卡。”是预先给定的作者转录，不是实际模型生成。质量实验必须在结果中保留这个条件；若改为模型自己生成历史回答，应另设轨迹实验，保存每轮原始输出，不能混入本协议固定转录的结果。

## 3．先在CPU准备真实输入

在本Lab目录执行，使用已准备的固定模型小文件：

```powershell
python prepare_model_inputs.py --output results/my-model-inputs
python check_tiny_model.py --prepared results/my-model-inputs --output results/my-tiny-model
```

程序始终离线，不下载权重，现有结果目录拒绝覆盖。资产顺序由整个对话按轮次展开，历史图片不会因为最新一轮没图就消失；同图重复出现时有两个occurrence。只保留最新图片或把清单顺序反过来，会在调用模型前拒绝。

本次已运行的[48份输入与24组batch](./results/model-inputs-v1/report.json)通过173项检查，包括真实tokenization、图像数量/位置、最后轮与全部助手轮次标签、左右padding、9种拒绝、13种评分。实际长度如下：

| 最大像素预算 | 16条prompt的token范围 | 最长带答案训练序列 |
|---:|---:|---:|
| 50,176 | 87–182 | 186 |
| 200,704 | 274–556 | 560 |
| 401,408 | 292–1096 | 1100 |

这些是实际固定处理器的长度，不是模型耗时/质量。每个记录保存原始模板、全部ID、grid_thw、图像hash、视觉位置数、patch/特征/token区间、generation预留与训练标签；各batch保存实际三轴position_ids和rope_deltas。生成用左padding；训练基线用右padding，并额外验证左padding下有效标签数不变。

## 4．标签到底覆盖哪一段

该固定模板没有Jinja的generation块，本协议不用未验证的自动assistant mask。标签来自真实完整模板的可核前缀：

1. 先单独准备以assistant header结束的生成prompt，此函数没有target参数。
2. 再把参考答案作为最后一个assistant消息渲染，实际处理器编码完整训练序列。
3. 对每个assistant轮次，分别编码它开始前的模板和包含它的完整前缀；图像占位按实际grid展开。要求两个token前缀与完整训练ID逐项一致，否则拒绝`token_prefix_changed`，不能只用字符数或随便减一个长度。
4. 监督assistant正文及其`im_end`，不监督assistant header、末尾换行、用户/系统文字、图片边界、图像占位或padding。目标完整解码必须恰为正文加`<|im_end|>`。

`last_assistant`只监督最终答案，作为训练基线；`all_assistants`还监督给定历史助手文字，作为对照。二者的训练含义不同，不能给同一个loss标签而不记录策略。H01低预算最终答案有4个目标位置，全部助手轮次有10个；这是真实tokenizer计数，不按中文字符数估计。

labels初始全为−100，在选定目标区间复制**未移位**的input_ids。将它们直接交给模型；Qwen的固定损失实现已经把目标右移关系建立好。独立核对使用：

```python
target_count = (labels[:, 1:] != -100).sum()
loss_sum = torch.nn.functional.cross_entropy(
    logits[:, :-1].float().reshape(-1, logits.shape[-1]),
    labels[:, 1:].reshape(-1), ignore_index=-100, reduction="sum"
)
loss_mean = loss_sum / target_count
```

不能先手工把labels移位后再交模型；不能用attention_mask的1的个数作答案分母。一个batch里所有有效目标数为0时，应在forward前拒绝。填充后的三轴位置可以有重复值，因果顺序仍由序列顺序与attention_mask定义；不把M-RoPE的最大ID当实际上下文长度或KV容量。

真实[随机小模型检查](./results/tiny-model-v1/report.json)使用18,088参数、256项随机词表。实际token ID先作一一映射，保留模板/图像/标签结构，不能把它的输出当语言能力。10项检查通过：模型loss与手算shifted sum/13相同，左右padding的有效logit最大差约7.45e−8，只有1600参数的tiny merger收到梯度，27个冻结参数张量保持不变；一次SGD更新及两个顺序CPU副本的梯度加权也通过。没有执行预训练2B、自由生成或真实DDP通信。

## 5．主动选择下载与加载

模型固定revision的LICENSE为Apache2.0，保留原许可、作者声明和修改说明；导出适配器时也保留来源与基模型修订，不能用本书品牌替代上游署名。许可原件在固定模型小文件中，新增完整阅读范围见[来源记录](../../research/manifests/multimodal-resolution-model-helper-v1.json)。上游权重不提交本书仓库。

两个分片文件的API声明尺寸合计4,418,050,768字节；index中张量payload为4,417,971,200字节，文件另有头部。这些是元数据和配置算术，未实际读取权重。只有决定执行预训练实验时，才在可用磁盘空间与网络条件合适的位置主动运行下载：

```python
from pathlib import Path
from huggingface_hub import snapshot_download

lab = Path.cwd()  # 当前目录是labs/101-image-resolution
repo = lab.parents[1]
weights = repo / "labs/data/downloads/qwen2-vl-2b-instruct-895c3a49"
snapshot_download(
    repo_id="Qwen/Qwen2-VL-2B-Instruct",
    revision="895c3a49bc3fa70a340399125c650a463535e71c",
    local_dir=str(weights),
    allow_patterns=["*.json", "*.txt", "*.safetensors", "LICENSE", "README.md"],
)
```

逐分片流式计算SHA-256，与来源manifest中`shard_metadata.shards[*].lfs.sha256`比对，不把HTTP成功或文件名正确当完整下载。先验证11个小文件与冻结配置清单一致，再加载：

```python
import hashlib, json, torch
from transformers import Qwen2VLForConditionalGeneration, GenerationConfig

source = json.loads((repo / "research/manifests/multimodal-resolution-model-helper-v1.json").read_text(encoding="utf-8"))
for item in source["shard_metadata"]["shards"]:
    path = weights / item["rfilename"]
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    assert path.stat().st_size == item["size"]
    assert digest.hexdigest() == item["lfs"]["sha256"]

model = Qwen2VLForConditionalGeneration.from_pretrained(
    weights, local_files_only=True, trust_remote_code=False,
    dtype=torch.float32, attn_implementation="eager",
).eval()
assert model.lm_head.weight is model.model.language_model.embed_tokens.weight
assert sum(p.numel() for p in model.parameters()) == 2_208_985_600
spec = json.loads((lab / "model-inputs-v1/spec.json").read_text(encoding="utf-8"))
generation = GenerationConfig(**spec["generation"])
```

上面是待执行代码，不是已经获得模型的声明。没有权重或资源不足时，保留已完成的CPU层，不用随机权重偷偷顶替2B。单GPU使用明确device并保存实际dtype；CPU可选择FP32推理，但不承诺交互速度。模型切分另见第8节，不与单设备`.to(device)`混用。

## 6．先teacher forcing，再自由生成

用已准备的training.npz检查一个样本的完整前向。只向模型传入`input_ids`、`attention_mask`、`pixel_values`、`image_grid_thw`以及选择的labels；不把`mm_token_type_ids`、元数据、两种labels同时或用于审查的rope_deltas混传。像素转到模型的实际dtype，整数ID保持int64。单样本由模型重算位置，或明确传入已核对的3轴位置并保留2D attention mask；本实验没有packed sequences。

```python
import numpy as np

device = torch.device("cuda:0")  # CPU实验主动改为cpu；切分推理不用此单设备示例
model = model.to(device)
run = lab / "results/my-model-inputs/p200704/T01"
with np.load(run / "training.npz", allow_pickle=False) as data:
    inputs = {k: torch.from_numpy(data[k].copy()).to(device)
              for k in ["input_ids", "attention_mask", "pixel_values", "image_grid_thw"]}
    labels = torch.from_numpy(data["labels_last_assistant"].copy()).to(device)
inputs["pixel_values"] = inputs["pixel_values"].to(next(model.parameters()).dtype)
with torch.inference_mode():
    result = model(**inputs, labels=labels, use_cache=False)
    logits = result.logits.float()
    n = (labels[:, 1:] != -100).sum()
    s = torch.nn.functional.cross_entropy(
        logits[:, :-1].reshape(-1, logits.shape[-1]), labels[:, 1:].reshape(-1),
        ignore_index=-100, reduction="sum")
assert n.item() > 0
assert torch.allclose(result.loss, s / n, atol=1e-6, rtol=1e-5)
```

完整记录实际参数数量、图像特征形状、输入长度、目标位置、损失分子/分母与异常。teacher forcing给了答案前缀，不能拿它的低loss替代自由回答正确率。

自由生成必须改用prompt.npz，它没有最终参考答案。单样本示例：

```python
with np.load(run / "prompt.npz", allow_pickle=False) as data:
    prompt = {k: torch.from_numpy(data[k].copy()).to(device)
              for k in ["input_ids", "attention_mask", "pixel_values", "image_grid_thw"]}
prompt["pixel_values"] = prompt["pixel_values"].to(next(model.parameters()).dtype)
with torch.inference_mode():
    generated = model.generate(**prompt, generation_config=generation)
new_ids = generated[:, prompt["input_ids"].shape[1]:]
```

使用同一固定分词器解码，并保留终止状态。下面仍是T01单样本，循环48格时把请求ID、预算和输入路径作为条件参数，输出写到新run目录，不改已有输入准备目录：

```python
from upstream import Backend
from score_predictions import score

tokenizer = Backend(repo, weights).processor.tokenizer  # 每个进程构造一次
suffix = new_ids[0].tolist()
stops = [i for i, token in enumerate(suffix) if token in spec["generation"]["eos_token_id"]]
end = stops[0] + 1 if stops else len(suffix)
finish = "eos" if stops else ("length" if len(suffix) >= 32 else "unexpected_stop")
raw_text = tokenizer.decode(suffix[:end], skip_special_tokens=False, clean_up_tokenization_spaces=False)
answer = tokenizer.decode(suffix[:end], skip_special_tokens=True, clean_up_tokenization_spaces=False)
targets = json.loads((lab / "model-inputs-v1/targets.json").read_text(encoding="utf-8"))
scored = score(targets["T01"], answer, status="ok" if finish == "eos" else finish, finish_reason=finish)
record = {"request_id": "T01", "max_pixels": 200704, "new_ids": suffix,
          "generated_tokens_through_eos": end, "raw_text": raw_text,
          "answer": answer, "finish_reason": finish, "score": scored}
output = lab / "results/my-generation-run"
output.mkdir(parents=True, exist_ok=False)  # 循环前只执行一次
(output / "T01-p200704.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
```

批量生成用左padding，并同样按**填充后统一输入宽度**截掉前缀，不能按各行未填充长度切结果。本协议明确贪心解码、beam1、max_new_tokens32、pad151643、EOS为151645/151643、repetition_penalty1；用新的GenerationConfig覆盖模型原始的小temperature/top_p设置，不依赖保存的默认采样配置。

保存完整new_ids、未清理decode、清理后文本、实际生成token数、首个EOS位置和终止原因。达到长度上限即标`length`，即使残片碰巧等于参考答案也不算正常完成。OOM、加载失败、超预算和运行异常保留状态；不能删除失败格再只算剩余成功题的百分比。

评分由[score_predictions.py](./score_predictions.py)定义。严格字符串逐字符相等；规范化只做Unicode NFKC和空白折叠，保留大小写及单位标签，不从长解释里截取正确子串。数字与单位分别判；M03的编号和数值分别判，因此`A1:43`是数值对、归属错。U01只有明确“无法确定”匹配预先约定的弃答。`“43.0”`可以数值正确但严格字符串错误。脚本的13个测试回答是作者评分fixture，不是模型输出。

每个检查点要为全部48个“请求×预算”组合留下输出或失败状态。报告同时给完整注册条件的正确数/48、正常完成数、异常类型计数，以及正常完成条件下的条件正确率；若分母为0记NA。预算间比较按同一request配对，不能将同一原图的多个预算当独立样本计算置信度。图像ID+数值答对只是可观察的归属结果，不证明模型内部注意力一定用了正确证据。

## 7．20步连接器适配练习

训练对象是`model.model.visual.merger`，包括其LayerNorm和两层MLP，共34,087,936参数。视觉patch embedding/blocks、语言模型和共享embedding/head全部冻结。基线FP32，关闭cache和gradient checkpointing；使用与前向相同的预算200,704、last_assistant监督。

```python
for parameter in model.parameters():
    parameter.requires_grad_(False)
for parameter in model.model.visual.merger.parameters():
    parameter.requires_grad_(True)
model.eval()
model.model.visual.merger.train()
optimizer = torch.optim.AdamW(
    model.model.visual.merger.parameters(), lr=1e-4, weight_decay=0.0)
```

eval只管理随机层行为，不关闭自动微分。不要给整个语言模型前向套no_grad：它虽然冻结，仍需把输入梯度传回merger。没有输入梯度需求的冻结视觉前半段由autograd自然不保留其参数梯度；不要把包含merger的整个visual包进no_grad。

训练T01/T02/T05/T06，global batch4、microbatch1、累积4次，20次optimizer更新。每窗恰含四个训练ID各一次，seed20261015只决定窗内顺序，保存实际排列。它们最后轮目标数为3/4/3/3，整个更新窗分母13。每个微批以交叉熵**和**除以13反传，最后统一clip_grad_norm1.0和step；不再除4，不平均四个不同目标数的本地均值。

基线保存step0/5/10/15/20的merger、optimizer、CPU/CUDA RNG、数据游标和冻结表；各阶段用T03/T04计算按有效目标数加权的验证NLL，以最低者选checkpoint，相等取更早一步。验证只有一个原图族，选择结果只能作为此小练习记录。对step0与所选checkpoint各做相同48格自由生成，允许出现验证变差、低预算无法读小字或训练只记住题目的结果。

每步核冻结参数无grad且字节未变，merger有有限梯度和实际更新；目标0或非有限loss/gradient立即停止并保存失败。恢复时先核基模型revision与merger形状，再加载optimizer/RNG/游标，重放下一固定窗比对loss、分母和更新，而不只检查checkpoint能打开。

需降低激活显存时，另设non-reentrant checkpoint条件。冻结语言模型若保持eval，其`gradient_checkpointing and training`条件可能不触发；要明确切换语言子模块training状态，并核该配置attention_dropout为0、参数冻结未变，记录实际启用情况。该条件须先与无checkpoint基线核loss/梯度一致，不能把调用enable方法当已节省显存的证据。混合精度、量化或解冻视觉塔也都另设条件，不偷偷改变这20步基线。

## 8．CPU、单GPU与多GPU的资源设计

[配置算术](../../research/resolution-resource-arithmetic-v1.json)得到文字侧1,543,714,304参数、视觉前半段631,183,360、merger34,087,936，合计2,208,985,600。共享embedding/head只计一次；视觉merger与文字MLP不混为一层。

| 项目 | 计算字节 | 含义与遗漏 |
|---|---:|---|
| 全模型BF16权重 | 4,417,971,200 | 不含激活/缓存/加载峰值/分配器 |
| 全模型FP32权重 | 8,835,942,400 | 同上 |
| merger FP32权重 | 136,351,744 | 已含在全模型权重内，不能再重复加 |
| merger FP32梯度与Adam两矩 | 409,055,232 | 权重之外的额外状态，不等于训练总显存 |
| 全参数FP32权重+梯度+两矩 | 35,343,769,600 | 解冻全模型的朴素状态算术，尚不含激活等 |
| batch1、2048位置、两字节标准KV | 58,720,256 | 56MiB；不含模型与attention临时内存 |

KV为`2×28层×2个KV头×128维×实际序列长度×batch×元素字节`，每位置batch1两字节时28,672字节。32,768位置为939,524,096字节（896MiB）。不能用12个query头替代2个KV头，也不能因为M-RoPE位置ID较小就少算图像在KV中的序列位置。

CPU层可完成几何、真实处理器和随机tiny的前向/反向。完整2B的CPU推理属于另一个资源层级，需要权重和足够RAM，实际速度须记录。单GPU从batch1、最小预算、32新token开始；记录加载、prefill、decode、反向和optimizer step的实际峰值，再逐项改预算/后端/batch。

推理对照FP32→BF16、eager→SDPA；仅在设备支持时运行并记录。训练的BF16 autocast若仍保存FP32参数/optimizer，不能按两字节权重估内存。若另设冻结底座BF16、merger FP32 master、BF16 autocast的混合存储方案，要单独保存各模块实际dtype、梯度/optimizer dtype和边界转换，先核loss/梯度误差，不与基线合并。

**样本分发推理。** 每卡完整一份模型，按(request_id,budget)分配48格，合并时检查既不重也不漏。它增加吞吐，不减少单卡权重占用。记录总作业墙钟至最慢rank结束；总生成token除以同一作业时长，不把不同时间窗的tokens/s直接相加。

**模型切分推理。** 一个样本的层分布到多卡，用于装下权重。固定并保存device_map，视觉塔/merger入口、每层和最终head的放置均明确；共享embedding/head应在同一设备、仍共享权重。单纯`device_map`不是DDP训练。初始设计只允许GPU间层切分，不自动disk/CPU offload；跨设备传输、最重一层和加载峰值另测。先验证一个样本的logit、完整回答、图像顺序与单设备基线，再测性能；无法在单设备加载时可先用同构tiny完成一致性检查，仍保留完整模型比较未完成状态。

**DDP连接器训练。** 每rank完整模型，只同步merger梯度。先冻结、核各rank同一参数顺序，再包DDP、再建optimizer。world_size2/4时global batch仍4，每rank microbatch1，累积2/1；每窗四个训练ID全局各一次。按固定[PyTorch2.9 DDP规则](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html)，输入分配由采样器负责，标准梯度归约有rank平均。

对rank r、微步a的有效目标交叉熵和`S[r,a]`，预先从该窗labels[:,1:]计算并all-reduce全局目标数`N_total`：

```text
希望优化的目标 = Σ(r,a) S[r,a] / N_total
每rank每微步反传 = world_size × S[r,a] / N_total
```

这抵消标准DDP对rank的平均；不能再除累积步数。早期微步的forward和backward都放在no_sync内，最后一微步同步，然后只clip/step一次。本次tiny用3与10个目标的两个顺序CPU副本核完整梯度，最大差约2.98e−8；它没有启动通信，不能当作DDP实测。

真实DDP先用tiny两rank，比较全局loss、全部merger梯度与一步SGD，再换预训练2B/AdamW。保存每rank样本顺序、目标数、分子、全局分母、归约前后梯度、启动命令/backend/拓扑。所有rank必须有同样微步数；任一rank失败应协调终止整个作业，防止另一rank独自卡在collective。由启动器超时/退出码和各rank日志记录失败，不靠补零梯度伪装成功。

**FSDP状态切分。** 另设PyTorch2.9 FSDP1 FULL_SHARD、无CPU offload基线。逐个包装`model.model.visual.blocks`和`model.model.language_model.layers`；merger单独作为可训练包装；根包装管理其余冻结参数。共享embedding/head留在同一根管理范围，不将两端拆进不同FSDP实例。`use_orig_params=False`下每个实例全冻结或全可训，不能把merger与冻结底座混入一个未区分的平铺单元。相关[冻结/共享参数/子模块限制](https://docs.pytorch.org/docs/2.9/fsdp.html)须进入验收条件。

所有实际层调用应经过其FSDP forward；不能旁路执行内部被切分但未独立包装的子模块。根FSDP clip_grad_norm由所有rank参与。先核tiny两rank的共享权重、输出、全局梯度与更新，再换2B。共享参数支持有局限，因此上述包装布局是明确的待验证设计，不是“必然能跑”的承诺。无法保持共享/冻结合同就停止该条件，不能静默解除权重共享。

单包装的参数会在forward临时all-gather，峰值还取决于激活、最大层和通信buffer，不等于总参数除GPU数。保存采用FSDP state-dict/optimizer-state API，所有rank按同一顺序参与，保留分片布局和恢复所需RNG/数据游标。恢复后重放下一窗并验证；导出merger时在合适上下文聚合，核字节与许可。生成评价使用恢复出的普通完整模型，或另行验证的分布式生成路径，不能直接调用`fsdp.module.generate()`绕过生命周期。

## 9．时间、内存和错误怎样保存

每个性能条件用新进程，固定检查点/适配器、设备、dtype、attention后端、图片预算、输入batch与生成配置。预热5次、正式20次，逐次保存原始耗时和实际新token数。GPU计时边界同步所有参与设备，报告中位数与nearest-rank p95（20次的第19个）；CPU记录墙钟和进程峰值RAM。GPU peak allocated/reserved与主机RAM分别列。

端到端包括文件解码/processor/传输/模型/解码；另外记录处理器时间、prefill和decode。细分视觉与语言阶段可在单独诊断运行中用hook/profiler，正式端到端计时关闭这些诊断工具以及output_scores/hidden_states，避免把额外观测成本混入对照。缓存视觉特征的条件单列，不能冒充完整图像系统速度。

每卡先reset峰值再测，逐卡保存数值；不同时间出现的各卡最大值之和只是各卡峰值之和，不称为同时发生的总峰值。记录OOM发生阶段、请求像素与实际网格、上下文长度和已保存输出；降低预算/改dtype/换offload应生成新的条件ID，旧失败保留。没有GPU运行时相应结果为空，不填估算时间或“预期曲线”。

FP32同路径数值调查阈值预登记`atol=1e-6,rtol=1e-5`；BF16对FP32用`atol=1e-2,rtol=5e-2`作调查阈值。同时报告logit/损失误差、argmax变化和完整回答；阈值不是语义等价证明。超过时先解释差异，不能为使表格变绿事后放宽。

## 10．完成一层后能说明什么

| 层级 | 必须保存的证据 | 本次状态 |
|---|---|---|
| 原创CPU与上游几何对照 | 原始15文件、47例、30源对照、12补充、图像产物 | 已运行 |
| 模型输入/标签/评分 | 新10文件、48输入、24batch、173检查、原始数组和源码副本 | 已运行 |
| 随机tiny前向/反向 | 明确ID映射/随机配置、loss分子分母、完整梯度和一步更新、10检查 | 已运行 |
| 固定预训练2B teacher forcing与48格生成 | 权重hash、全部输出/失败、长度/评分、环境 | 协议完成，未运行 |
| 20步merger适配与恢复 | 冻结表、每步全局分母、checkpoint/RNG/数据游标、验证和自由生成 | 协议完成，未运行 |
| 多GPU推理/DDP/FSDP | device_map或采样/包装布局、实际通信/峰值/梯度一致性与恢复 | 协议完成，未运行 |

每次run还应保存源码、spec、输入manifest身份、启动命令、设备软件环境、模型配置与许可、全部异常及退出码。预训练回答和性能结果不能用本次随机tiny数据填充。CPU准备、实验设计、模型质量以及1605正文/交互验收各自有独立状态。
