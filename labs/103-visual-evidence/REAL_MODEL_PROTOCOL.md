# Lab103：从固定输入到一次可复查的视觉模型评测

本协议给出CPU、单GPU及多GPU的执行设计。默认只做已经完成的素材/评分/processor检查；预训练权重、真实生成、GPU性能和模型质量没有运行。读者主动准备权重后再执行下述生成步骤，结果不能预填。

## 1. 固定任务和基线

材料为inputs-v1/freeze.json绑定的六族90条任务、18个完整问题组、72条边。已知boolean金标38行，其他整数或unknown各有自己的语法与分母；不是90道二分类题。原件族公开且用于解释，不是保密测试集，不用它选择提示后再声称获得独立泛化成绩。

基线为`Qwen/Qwen2-VL-2B-Instruct@895c3a49bc3fa70a340399125c650a463535e71c`，Transformers4.57.3、tokenizers0.22.1。原模板、慢速图像处理器、每条新对话；min_pixels3136、max_pixels50176、batch1、上下文2048。贪心、beam1、max_new_tokens64、repetition_penalty1、pad151643、EOS151645/151643，使用本Lab显式generation配置，不继承模型目录中的采样默认值。

全部90条默认输入已由真实processor检查，长度92—232；最长预留64后为296。每张图缩为168×252，grid[1,12,18]、216个patch、54个视觉token。S06两图108个视觉token；无图输入没有图片占位与视觉参数。默认输入不是把640×480原像素直接交给视觉塔。

medium/high只完成S01/S04/S05各一道原图题的processor机制对照，共6项，不能当作另一个完整90题模型评测。若要比较更高预算模型质量，应先用`Processor.encode`为全部90条建立新准备目录、保存相同注册ID与新的实际数组，再按独立运行头声明预算；不能用6条子集对比默认90条总分。

18个no_image条件要求依据“当前图片”回答，金标为unknown。它们用于检查无证据时的任务行为；不是将模型对原件的猜测与隐藏真值直接比较的文本先验基准。若研究后一问题，必须另写任务指令和金标政策，不能偷换这18条的含义。

## 2. 离线processor入口与已有证据

在项目根目录的固定环境中，用新的输出目录运行：

```powershell
.\.venv-resolution\Scripts\python.exe -X utf8 labs/103-visual-evidence/verify_processor.py --output labs/103-visual-evidence/results/processor-local
```

制作环境的该入口实际复用.venv-dense中的包，版本由运行报告记录并严格核对。CPU审查封装固定Torch2.9.1+cpu/Torchvision0.24.1+cpu、NumPy2.3.5、Pillow12.3.0、Jinja2 3.1.6；不同于素材首次渲染的Pillow12.0.0。图像原字节与解码像素身份仍一致，渲染器没有重跑。

[processor-v1报告](results/processor-v1/report.json)23项通过，覆盖90条默认solo、6条更高预算solo、一组四条混合左填充batch、图序/重复/无图/输入身份及11组作者输出截取。源码和小文件按既有固定清单核身份，强制离线；没有实例化随机或预训练模型。

四条batch长度93/163/223/223，统一宽223；五次图像出现共1080patch。输出截取必须从223开始。模板中看到Picture1/2等顺序标记，与把文件名或金标传入是两回事；新增处理器仍须检查实际模板，而不只看传给它的Python对象。

## 3. 权重、许可与运行环境

主动选择预训练层后，准备上述固定revision的本地目录，保留[官方Apache2.0许可](https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct/blob/895c3a49bc3fa70a340399125c650a463535e71c/LICENSE)。小文件须符合[11文件清单](../../research/manifests/multimodal-resolution-qwen2-vl-code-v1.json)。两权重分片按[已保存LFS身份](../../research/manifests/multimodal-resolution-model-helper-v1.json)逐文件验证：

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| model-00001-of-00002.safetensors | 3988609112 | 994ac2b03f97de8bc647d0fe5eba2e4b632b3e28dc03574c29bdfc36cf47e1b9 |
| model-00002-of-00002.safetensors | 429441656 | 92540d8353c8d226a589a3b179bdb33851c970ee2cc2ac7ba035f79425e7b833 |

这是已核对的文件元数据，不代表本轮下载或读取过权重张量。可用流式hash避免把整个分片一次装入RAM：

```python
import hashlib
def file_sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()
```

CPU模型基线使用FP32/eager/eval/use_cache，保留全部权重；单GPU可先跑同一FP32基线，再将BF16作为独立条件，不在一次运行中混用dtype。CUDA环境固定Torch2.9.1基础版本并记录实际构建、驱动、设备、Torchvision配套版本和完整包表；不把CPU轮子的版本字符串当成CUDA兼容性证明。

本Lab的Processor类固定CPU包身份用于复现预处理；GPU进程可读取已核对的CPU准备数组，不必在GPU环境重新调用该CPU封装。实际模型源码、模板/分词器、小文件及输入数组仍逐项核身份。量化、FlashAttention、外部OCR、offload和不同模板都不是本基线；采用时另建条件与检查记录。

## 4. 生成连接与保存要求

以下连接代码在本Lab目录运行，前提是已完成权重、小文件、准备报告及其sources/outputs的hash核对。调用者提供本Lab路径`lab`、本地权重路径`model_dir`、准备目录`prepared`、`device`、`run_id`与实际`execution_settings`；单进程取rank=0/world_size=1，多进程分别提供自己的rank与共同world_size。它是待执行的预训练连接示例，本轮只验证了其中的输入及输出边界；没有执行from_pretrained权重加载或generate。

```python
import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
import numpy as np
import torch
from transformers import GenerationConfig, Qwen2VLForConditionalGeneration, Qwen2TokenizerFast
from evidence_eval import load_materials, read_json, make_header
from processor_inputs import model_arrays, decode_sequences

materials = load_materials()
spec = read_json(lab / "processor-spec-v1.json")
dtype = torch.float32  # BF16另建运行条件。
model = Qwen2VLForConditionalGeneration.from_pretrained(
    model_dir, local_files_only=True, trust_remote_code=False,
    dtype=dtype, attn_implementation="eager",
).to(device).eval()
tokenizer = Qwen2TokenizerFast.from_pretrained(model_dir, local_files_only=True)
generation = GenerationConfig(**spec["generation"])
generation.validate()

# 每个worker使用相同header；具体设备编号放运行侧车，避免同一条件各片不同。
header = make_header(materials, "model_predictions", run_id, {
    "producer": "Qwen/Qwen2-VL-2B-Instruct",
    "revision": spec["revision"],
    "settings": execution_settings,  # 填已核权重/数组/源码身份、dtype、预算和生成设置。
})
predictions = []
for position, registered in enumerate(materials["registry"]):
    if position % world_size != rank:
        continue
    record_id = registered["id"]
    with np.load(prepared / "low" / record_id / "arrays.npz", allow_pickle=False) as z:
        arrays = {k: z[k].copy() for k in z.files}
    selected = model_arrays(arrays)  # 无图时只有input_ids和attention_mask。
    inputs = {k: torch.from_numpy(v).to(device) for k, v in selected.items()}
    if "pixel_values" in inputs:
        inputs["pixel_values"] = inputs["pixel_values"].to(dtype)
    try:
        with torch.inference_mode():
            sequences = model.generate(**inputs, generation_config=generation)
        # 在实际执行程序中先持久保存sequences，再做解析，解析失败也能复查。
        decoded = decode_sequences(sequences.cpu().numpy(), arrays["input_ids"],
                                   tokenizer, spec["generation"])[0]
        result = {k: decoded[k] for k in ("status", "raw_text", "finish_reason", "error")}
    except Exception as exc:
        result = {"status": "error", "raw_text": None, "finish_reason": None,
                  "error": {"type": type(exc).__name__, "message": str(exc)}}
    predictions.append({**registered, "attempt": 1, **result})
package = {"header": header, "shard": {"index": rank, "count": world_size},
           "predictions": predictions}
```

`execution_settings`必须由执行者写入实际配置，不能留占位值。每题运行侧车还保存原始sequences/new_ids、含特殊token的decode、结束位置、实际输入与来源hash、异常和测量边界。不要只把最后package保存出来；若加载、设备转换、磁盘保存等步骤在示例try范围外失败，也要在运行日志中记明终态，不能假装该工作器已交付。

position_ids、rope_deltas、mm_token_type_ids是本次输入审查产物，不直接塞给generate；生成路径维护其新增位置。decode_sequences先核完整输入前缀，再按张量宽度截取，EOS后只允许pad；正文控制token不悄悄删除。达到64而无EOS保留length，即使残片碰巧等于金标也不成功。

输出目录必须新建，生成过程中逐题落原始证据，完整完成后才原子写最终分片文件。进程被中断时，部分日志不是完整分片；先查活进程和终态，不因观察超时就重复启动。v1不在原run中挑选重试结果，恢复采用新run_id并显式记录继承/重试关系。OOM后降低分辨率或改变dtype属于新条件。

## 5. CPU、单GPU与多GPU怎么比较

| 路线 | 实施范围 | 必须保持与记录的内容 |
|---|---|---|
| CPU材料/评分 | 已运行，默认入口 | 冻结原件、规范、作者反例，不声称模型能力 |
| CPU真实processor | 已运行，默认离线入口 | 模板、90条数组、geometry、位置、重复与无图 |
| CPU预训练生成 | 可选，batch1 FP32/eager | 同一90请求、完整输出、峰值RAM和逐题时间；不承诺速度 |
| 单GPU生成 | 可选，先FP32，BF16另条件 | 实际dtype/内核、输入预算、生成配置、每卡峰值和同步计时 |
| 多GPU独立样本 | 每进程一张GPU、一份完整模型 | 位置取模分片、相同运行头、完整ID合并；单卡权重不减少 |
| 单模型跨GPU | 独立设计条件 | 固定层到设备的映射、共享参数处理、跨设备传输与相对基线一致性 |

两卡独立样本各45题，四卡为23/23/22/22题；问题组可以跨片，合并时仍以完整18组评分。每卡一模型的独立推理不需要把模型包装成DDP；本批CPU三文件合并也不是DDP/NCCL实测。任一片失败或未交付，整体仍不完整，不能只报告成功工作器的平均分。

跨卡模型切分解决的是单卡容量问题，不等于上述样本分片。先列出实际视觉塔、merger、语言层及共享embedding/head名称、参数尺寸，再固定device_map；共享张量应按所用分发器要求放置并核是否重复存储。先用同一输入比较未切分/切分的logits和greedy输出，记录数值差异与dtype，再运行90题。不能仅以加载成功或device_map=auto就宣称整条切分路径已验证；这种配置需要单独的执行记录，不作为本轮通过项。

若扩展训练，数据划分和监督目标沿用1606对应Lab102另设实验。此处六族已经用于调试，不可在其上训练后把90题回放当未见数据能力。

## 6. 资源算术和真实测量表

固定配置的有效参数数为2,208,985,600，来源见[Lab102资源协议](../102-multimodal-instruction/REAL_MODEL_PROTOCOL.md)。以下只是状态量算术，不是整机或显存测量：

| 项目 | 字节 | 尚未包括 |
|---|---:|---|
| 全权重FP32 | 8,835,942,400 | 激活、视觉中间量、KV、临时张量与加载峰值 |
| 全权重BF16 | 4,417,971,200 | 同上，且需实际权重dtype确为BF16 |
| BF16标准KV，296位置/batch1 | 8,486,912 | 视觉塔中间量与实现分配开销 |
| FP32标准KV，同296位置 | 16,973,824 | 同上 |

KV按2×28层×2个KV头×128维×每元素字节×实际序列位置计算；296来自本批最长输入232加预留64。它不是输出一定生成64个token的断言。M-RoPE的坐标跨度较短，不会使54个视觉token只占9个KV位置。

实际运行先记录权重加载峰值，再单独测预处理、传输/生成和端到端。CPU记录RAM；GPU开始/结束同步所有参与设备，保存peak allocated/reserved、输入长度、生成token数、停止原因和逐题时长。运行器开销、IO和模型计算的边界写清楚，不将请求总耗时称为纯decode耗时。

默认逐题90次作为质量运行。另做性能条件时，固定预热5次、测量20次、同一请求和设置，保存所有重复而不是最佳一次；报告中位数、nearest-rank p95及真实生成token数。多GPU吞吐用共同作业时间分母，各卡不同时刻的峰值之和不叫同时总峰值。测试后不回填虚构性能；失败/OOM保留具体阶段与未完成项。

## 7. 接收标准

材料/请求/processor/预测身份能沿同一ID追溯；没有金标泄漏、错图序、图片去重或无图残留；结束状态、原始返回和所有注册项保留；评分输出行、组、边、条件分类覆盖及分层结果；改配置或重试形成独立运行。最终使用的模型结论只来自真实运行证据。

目前已完成CPU输入、有限评分与完整执行设计，预训练/硬件性能项保持未运行。本书不以实际消费GPU费用作为完成实验设计的条件。

[正式章节与七组交互](https://github.com/DocJlm/llm-from-zero/blob/main/docs/zh-cn/course/16-multimodal/visual-evidence-evaluation.md)已接入本地站点；[网页验收](../../research/reading/multimodal-evidence-course-browser-v1.md)与模型运行证据分别记录。
