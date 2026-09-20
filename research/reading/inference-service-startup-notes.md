# 1310：单个 vLLM 服务怎样启动，以及安装命令的适用条件

状态：限定来源阅读完成；以下是安装与启动设计，不是安装成功记录。核查日 2026-09-21（Asia/Shanghai）。本轮没有下载 wheel 本体或模型，没有安装包，没有 import Torch/vLLM，没有运行 CLI、resolver、服务、模型或 benchmark。

## 1. 采用身份与实际范围

采用 **vLLM v0.29.0，commit `98dff2a81d747d1dba01a47f939f48c3526d4206`**。先全文读本项目 `research/reading/inference-service-vllm-intake.md`，继承其中 tag 身份与旧源码读取记录；本轮不把继承记录计为自己再次全文读所有上游。新增源文件均取该完整 commit 的 raw URL。PyPI 发布元数据另按版本固定并保存原字节；PyPI wheel 身份不冒充 Git 源码身份。

全文实读五个小文件：CLI `main.py`、普通 API 启动 `entry.py`、`qwen3.py`、`requirements/common.txt`、`requirements/cuda.txt`。大文件只读实际采用字段、完整函数和必要调用点；精确范围在 reading.jsonl。四份 wheel 的 **METADATA 头部全部阅读**，包括所有 Requires-Dist；头部以后的项目长描述不计全文。PyPI JSON 只读版本、Requires-Python/Requires-Dist 和分发文件数组，不计项目介绍全文。没有审整个模型库、AsyncLLM 执行器、调度器或全部后端。

这份研究解决正常单 API 前端的命令合同。请求协议、健康检查、请求 ID、断连/取消、流式生成由并行来源研究负责；本文只核对应启动开关的定义，不把其完整行为归入本轮独立源码审验。

## 2. 首要发现：固定文档与发布依赖不能混成一种 CUDA 安装事实

固定源码的安装文档 `docs/getting_started/installation/gpu.cuda.inc.md:1–48` 写预构建二进制默认 CUDA 12.9，并给 cu129 extra index 的 pip 例子。但是，本轮实际取得的 vLLM 0.29.0 **x86_64 wheel METADATA** 与同提交 `requirements/cuda.txt` 要求 `torch==2.13.0`；选定 Linux CPython 3.12 的 PyTorch 2.13.0 wheel METADATA 又要求 `cuda-toolkit[...]==13.0.3`、cu13 的 cuDNN/NCCL 等依赖。vLLM 自己还声明 `nvidia-cutlass-dsl[cu13]==4.6.2` 和 `humming-kernels[cu13]==0.1.12`。

因此不能把“文档写 CUDA 12.9”改写成“这组发布 wheel 已核为 CUDA 12.9，可配任意 CUDA 12 驱动”。也不能仅由依赖元数据断言 vLLM wheel 内所有原生扩展的真实编译版本：本轮没下载/解包该 wheel。能确定的是**本轮选定发布依赖图的直接 CUDA 要求含 13.0.3**，与文档措辞有差异。保留原文和元数据，两者不互相覆盖。

三个直接 PyTorch 家族包的核对如下，未运行 resolver：

| 发布包 | 实际所读 METADATA | 可以确认的结论 |
| --- | --- | --- |
| vLLM 0.29.0 | torch 2.13.0、torchvision 0.28.0、torchaudio 2.11.0 均精确固定 | 不能继续沿用本书旧 PyTorch 2.8 环境安装它 |
| torch 2.13.0，Linux cp312 | Requires-Python ≥3.10；Linux CUDA toolkit 13.0.3；Triton 3.7.1 等 | 本节安装环境需独立；不是升级已有教学 Lab 环境 |
| torchvision 0.28.0，Linux cp312 | `torch==2.13.0`；Python ≥3.10 且排除 3.14.1 | 此已声明 torch 约束与 vLLM 一致 |
| torchaudio 2.11.0，Linux cp312 | 无 Requires-Dist 头；PyPI info 对该字段为 null | 不能凭版本号断言它声明了 `torch==2.11.0` 冲突；也不能由“无声明”推出二进制 ABI 已兼容 |

其他传递依赖没有递归锁定或逐包审计。没有声称整组可解析、ABI 可加载或模型可运行。特别是 `pip check` 只能检查安装后已声明的依赖，不能补上缺失的 ABI 验证。

来源：[固定安装文档](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/docs/getting_started/installation/gpu.cuda.inc.md)、[固定 CUDA requirements](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/requirements/cuda.txt)、[vLLM 发布元数据](https://pypi.org/pypi/vllm/0.29.0/json)、[torch 发布元数据](https://pypi.org/pypi/torch/2.13.0/json)。实际 wheel METADATA URL 与 SHA 在 manifest 中。

## 3. Linux 安装设计的准确边界

本轮选定的 vLLM 文件是 `vllm-0.29.0-cp38-abi3-manylinux_2_28_x86_64.whl`。PyPI 报告 **315,961,042 字节**，SHA-256 为 `09d48617fc2be9c6cdcd5db480651ab0d84817b257204f2cc2e3ecbb70bbb635`。这些是**远端 wheel 身份字段**，不是本地下载校验结果；本地只取得 11,466 字节的 `.whl.metadata`。

采用条件为 Linux x86_64、glibc ≥2.28、CPython 3.12 的独立虚拟环境。`cp38-abi3` 中的 abi3 表示 CPython 稳定 ABI；它不取消包自己的 `Requires-Python: >=3.10,<3.15`，不能写成支持 Python 3.8。manylinux 标签是 glibc 平台条件，不是 Alpine/musl 通用兼容声明。[PyPA ABI 与 manylinux 定义](https://packaging.python.org/en/latest/specifications/platform-compatibility-tags/)

NVIDIA 驱动要与真实依赖相配。固定 CUDA 13.0.3 发布说明表 2 给 13.x 的 minor compatibility 下界 R580；表 3 给该 Update 3 对应 Linux 驱动 **≥580.126.20**。本设计采用 **580.126.20 或更新、且支持所选 GPU 的兼容驱动**，不把 R580 的大版本下界当作所有 PTX/JIT/新功能均可工作的保证。官方 minor compatibility 页明确存在新功能与 PTX 的限制。固定 vLLM 安装文档给 NVIDIA compute capability ≥7.5 的入口要求；该入口要求仍不是每个 attention/kernel/精度组合的可运行证明。[固定 CUDA 13.0.3 驱动表](https://docs.nvidia.com/cuda/archive/13.0.3/cuda-toolkit-release-notes/index.html#cuda-driver)、[minor compatibility 限制](https://docs.nvidia.com/deploy/cuda-compatibility/minor-version-compatibility.html)

可交给正文的安装步骤如下。假设 shell 已位于仓库的 `labs/runs/local-deployment`，并准备了一个**新的**记录目录；若同名目录存在应改用新名字，保留旧文件。以下命令本轮均未执行。

```bash
mkdir service-startup-01
python3.12 -m venv .venv-service
./.venv-service/bin/python -m pip install \
  --index-url https://pypi.org/simple --only-binary=vllm \
  --report service-startup-01/install-report.json \
  "vllm==0.29.0" > service-startup-01/install.log 2>&1
./.venv-service/bin/python -m pip check \
  > service-startup-01/pip-check.txt 2>&1
./.venv-service/bin/python -m pip freeze \
  > service-startup-01/packages.txt
```

逐条检查退出状态，安装失败后不要继续把服务启动当作已准备好。`--only-binary=vllm` 只阻止 vLLM 退回源码构建，不保证其他依赖都有 wheel；这里没有锁住所有递归依赖，也没有指定 `--no-deps` 来绕过真实要求。单纯固定主包不是完整环境锁。执行者还需保存 Linux/glibc、Python 与 pip 完整版本、GPU/驱动清单和实际安装报告；这些是后续验收所需的实测身份，本轮不代填。

这里故意不拼接旧文档的 cu129 extra index，也不预装一份不同版本的 Torch。安装设计未修改 vLLM 版本；只是按照当前已核发布元数据明确条件。若实际 resolver 或导入失败，保留失败日志并重新核同一分发路径，不能将失败改写成成功，也不应自动用未审新版本替换。

## 4. 可以采用的一条完整启动命令

模型输入是 1309 已固定的 **原始 Hugging Face 模型目录** `./models/qwen3-hf`，继承 `Qwen/Qwen3-0.6B@c1899de289a04d12100db370d81485cdf75e47ca` 的十文件校验设计。不是 GGUF，目录名也不是 API 中的模型名称。实际文件完整性、安装与加载仍需后续验收。

保持上节工作目录，前台启动：

```bash
./.venv-service/bin/vllm serve ./models/qwen3-hf \
  --host 127.0.0.1 --port 8000 \
  --served-model-name llm0-qwen3-06b \
  --dtype half --max-model-len 2048 --max-num-seqs 2 \
  --gpu-memory-utilization 0.5 --generation-config vllm \
  --enable-request-id-headers \
  > service-startup-01/server.log 2>&1
```

该命令没有 `&`，日志虽重定向到文件，进程仍在前台；正常停止可在此终端按 Ctrl+C。它没有开启 `--enable-log-requests`。客户端另外保存实际请求 JSON、自己生成的请求 ID、响应头和响应体 ID；这里不推导它们必然是同一字符串，也不声称请求 ID 提供幂等。

`127.0.0.1` 只供该主机访问；未显式 host 的默认值为 None，源码 `args.host or ""` 会交给监听 socket，不能把默认服务写成仅本机可达。本文选择 loopback，不展开认证、反向代理或公网部署。

这条命令采用一个普通 API 前端、未配置多卡/多机并行。**单个 API 前端不等于整个引擎只有一个 OS 进程**；引擎内部工作进程不在本文源码审计范围。请求层建议 `n=1`、显式采样参数与非思考模板参数，由协议研究核准后放入请求 JSON，不能塞成上述命令的无依据 CLI 选项。

## 5. 参数怎样流入配置

| 参数/默认 | 本章显式选择 | 实际定义与限制 |
| --- | --- | --- |
| 位置 model；ModelConfig 默认 `Qwen/Qwen3-0.6B` | `./models/qwen3-hf` | `serve.py:53–54` 将位置参数写入 args.model；路径相对启动 cwd。路径不存在、文件缺失等没有实跑验收 |
| `--served-model-name` 默认 None | `llm0-qwen3-06b` | 可以给多个服务别名；首个用作响应/metrics 名，未设置时退回 model；不是下载/权重版本开关 |
| `--dtype` 默认 auto | half | half/float16 映射 FP16；auto 依配置及平台选择。若原权重为 BF16，转 half 属运行精度选择，不是 4-bit 量化，也不保证所有 CUDA 后端可用 |
| `--max-model-len` 默认 None | 2048 | 总上下文长度包括 prompt 和 output，不是每个请求的新增 token 数；最终为正整数；显式超出模型推导上限一般拒绝，存在另行 override 条件，本设计不用 |
| `--max-num-seqs` CLI 默认 None | 2 | 每次调度处理的序列上限。运行默认由 engine args 推导，不能将 dataclass 测试用默认 128 当统一 CLI 默认；2 不是第 3 个 HTTP 请求必遭拒绝的阈值 |
| `--gpu-memory-utilization` 当前默认 **0.92** | 0.5 | `Field(gt=0,le=1)`；每实例 model executor 的 GPU 内存预算比例；不等于只给 KV、实际占用恰为一半、硬隔离或一定能启动。另设 kv_cache_memory_bytes 会覆盖相关 KV 预算推导，本设计不设 |
| `--generation-config` 默认 auto | vllm | 忽略模型文件提供的**默认采样参数**；仍可能读取模型 generation config 中的特殊 token 信息，见下节 |
| `--enable-request-id-headers` 默认 False | 打开 | FrontendArgs 字段经统一 CLI 注册，名称确为此拼写；响应具体行为归协议来源记录 |
| `--enable-log-requests` 默认 False | 不打开 | 是 AsyncEngineArgs 字段；源码说明 INFO 与 DEBUG 的请求日志内容不同，不把“没开”解读成完全没有服务器日志 |

关键调用点：`arg_utils.py:885–969,1264–1281,1585–1603` 登记参数；完整 `from_cli_args:1789–1797` 将 Namespace 中已知字段转成参数对象；完整 `create_model_config:1799–1878` 将模型/别名/dtype/maxlen/generation config 放入 ModelConfig；`create_engine_config` 中 `2089–2111` 构造 CacheConfig，`2409–2446` 构造 SchedulerConfig。这里没有声称全文审过大函数 `create_engine_config`。

SchedulerConfig 的完整 `__post_init__:262–282` 和 `verify_max_model_len:284–320` 还要求 batch token 上限至少为 max_num_seqs；关闭 chunked prefill 时若小于 max_model_len 会拒绝；batch token 超过 `max_num_seqs*max_model_len` 是 warning。默认 batch token 推导在 `arg_utils.py:2872–2961` 完整函数中受形状/usage context 影响，本设计没有伪造最终自动值。

来源：[ModelConfig](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/config/model.py)、[CacheConfig](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/config/cache.py)、[SchedulerConfig](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/config/scheduler.py)、[参数桥接](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/engine/arg_utils.py)。

## 6. generation-config=vllm 为什么仍可能读模型文件

完整读 `ModelConfig.try_get_generation_config:1680–1713` 和 `get_diff_sampling_param:1715–1768` 后可以把两件事分开：前者对 auto 和 vllm 都从模型来源尝试取得 generation config，源码解释需要其中的特殊 token 信息；后者遇到 vllm 时从空的采样差异字典开始，不采用模型的温度、top-p 等默认采样配置，再允许显式 override。

因此适合正文的说法是：“这次不用模型文件里的默认采样参数；请求里明确写本次采用的采样设置。”错误说法是：“设置后完全不会读取 generation_config.json，EOS 也不再来自模型。”本轮没有追踪所有请求字段合并链；该部分由并行 generation/protocol 研究核对，不能凭本函数代替完整请求行为审验。

## 7. 普通服务入口与 Qwen3 支持证据

固定 `pyproject.toml:43–44` 将可执行入口注册为 `vllm.entrypoints.cli.main:main`。全文读取的 main 注册 serve 子命令、解析并验证后调用其 dispatch。完整 `ServeSubcommand` 读取范围在 intake cache `serve.py:36–171`：普通单前端分支最终 `uvloop.run(run_server(args))`，不是旧兼容 `openai/api_server.py` 自身实现全部服务。

全文 `launchers/api_server/entry.py:1–230` 中正常链为：

1. `run_server` 调用 `setup_server`，先验证并绑定 socket，再启动 worker。
2. `build_async_engine_client` 构造 AsyncEngineArgs；`build_async_engine_client_from_engine_args` 创建 VllmConfig，调用 `AsyncLLM.from_vllm_config`，在 async context 中提供 engine client。
3. `build_and_serve` 获取支持任务，构建应用、初始化 app state，再交给 `serve_http`。
4. 正常离开 engine context 时调用其 shutdown；服务层另有 socket 关闭路径。这里没有将该正常路径扩大成任何初始化异常均已审过的清理保证。

完整 `launcher.setup_server:248–282` 明确先绑定 host/port，随后配置文件描述符限制；主命令使用 HTTP，未采用 UDS/SSL/plugin 分支。`serve_http`、app state 全部内部与引擎进程启动的完整实现没有在本轮重新通读；链条在调用点收口。

Qwen3 的证据是**原生类注册与所需类定义**：`registry.py:200` 将 `Qwen3ForCausalLM` 映射到 `qwen3.Qwen3ForCausalLM`；`1489–1497` 产生 lazy 注册。完整 `resolve_model_cls:1337–1389` 的正常注册路径经 `_try_load_model_cls`，最终 lazy load 按模块导入并取同名类。没有运行这些函数。

`qwen3.py:1–339` 全文包含 Qwen3 attention/decoder/model/CausalLM 类，Q/K norm 与 RoPE、Qwen2MLP/Qwen2Model 的复用、输出 head 与 tied embeddings 条件以及 AutoWeightsLoader 入口。该文件证明固定源码有对应实现；没有继续重审 Qwen2 基类、attention CUDA kernel 或全部权重转换。本轮补读 1309 已缓存的固定 Hugging Face API 元数据：`/sha` 与上述 revision 一致，`/config/architectures` 为 `["Qwen3ForCausalLM"]`，`/config/model_type` 为 `qwen3`。这是 API 配置字段，不冒充本轮下载并读取 config.json 文件；也不将“注册表里有此类”说成模型已成功加载、模板已跑过或输出质量已验证。

来源：[CLI 入口](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/cli/main.py)、[普通 API entry](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/launchers/api_server/entry.py)、[Qwen3 注册](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/model_executor/models/registry.py#L200)、[Qwen3 类](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/model_executor/models/qwen3.py)。

## 8. 交接与未完成验证

本轮三份可提交资料是本 notes、同前缀 reading.jsonl 和 `research/manifests/inference-service-startup.json`。上游小文本、metadata、获取日志只存 `.references/inference-service/startup/`，不提交。获取日志中的 `acquired_not_yet_read` 是取得文件时的历史状态，最终实际阅读范围以 reading.jsonl 为准，不修改历史成当时已经读过。

一次本地 metadata 摘取因默认 GBK 读取 UTF-8 JSON 失败，修正为显式 UTF-8 后只继续读取/获取 metadata；没有 wheel 或模型执行。一次旧缓存 launcher 路径漏了 `launchers` 目录，读取失败后用 rg 确定真实路径再读。兼容性页面获取批次遇到一次 HTTP 403 中断；先前已写入的 NVIDIA minor compatibility HTML 被保留，后续 CUDA 13.0.3 发布页获取成功，PyPA HTML 获取仍为 403。两份 NVIDIA HTML 均有实际字节 SHA；PyPA 只计 web 工具实际读过的 ABI/manylinux 段落，不捏造本地 HTML SHA。固定 CUDA 发布页只计驱动段落阅读，不计长库发布说明全文。

尚未完成的验证明确为：完整递归 dependency resolution、wheel 本体/编译 ABI 检验、Torch/vLLM 导入、原模型目录实际读取、GPU 可用性/内存、attention backend、服务 ready/HTTP 请求、取消或负载。正文可以给本文件的完整**条件化实验设计**，不可以写“已安装并运行”“已核 CUDA12.9”“半张卡必够”“两序列等于两个 HTTP 连接”。
