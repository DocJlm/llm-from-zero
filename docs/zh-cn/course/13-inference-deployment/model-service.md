---
id: course-inference-model-service
title: 让学习助手接住别的程序发来的问题
description: 从一个常驻模型进程开始，读懂HTTP请求与流式返回，再处理并发、等待、取消和服务记录。
kind: course
part: 第十三编 · 推理与端侧部署
order: 1310
prerequisites:
  - id: course-inference-local-deployment
    title: 把学习助手放到自己的电脑上
    link: /zh-cn/course/13-inference-deployment/local-deployment
  - id: course-inference-request-lifecycle
    title: 发出一个问题以后，模型程序依次做什么
    link: /zh-cn/course/13-inference-deployment/request-lifecycle
  - id: course-inference-serving-schedule
    title: 一个人还没答完，下一位能进来吗
    link: /zh-cn/course/13-inference-deployment/serving-schedule
related:
  - course-application-client
  - course-inference-benchmark
  - model-qwen3
  - lab-qwen3
  - course-inference-prefill-decode
  - course-inference-kv-cache
goals:
  - 区分模型进程、客户端、地址、端口和一次请求
  - 固定模型与服务环境，并分层检查是否就绪
  - 解释普通JSON和SSE流的不同边界
  - 保留部分输出、停止原因、错误及原始响应
  - 区分调度容量、请求接纳、超时和资源回收
code: labs/80-model-service/client.py
sources:
  - title: vLLM固定服务实现
    url: https://github.com/vllm-project/vllm/tree/98dff2a81d747d1dba01a47f939f48c3526d4206
    version: v0.29.0；2026-09-21核查
  - title: Qwen3-0.6B原模型文件
    url: https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca
    version: 与1309原模型下载设计相同
  - title: WHATWG SSE事件格式
    url: https://html.spec.whatwg.org/multipage/server-sent-events.html#parsing-an-event-stream
    version: 2026-09-21快照，9.2.5与9.2.6
  - title: CPython HTTP客户端
    url: https://github.com/python/cpython/blob/v3.12.10/Lib/http/client.py
    version: v3.12.10选定方法与同版本socket说明
  - title: HTTP/1.1 消息不完整时如何处理
    url: https://www.rfc-editor.org/rfc/rfc9112.html#section-8
    version: RFC 9112 第 8 节，2026-12-10 核对
---

<script setup>
import StreamEnding from '../../../.vitepress/theme/components/StreamEnding.vue'
</script>

# 让学习助手接住别的程序发来的问题

上一章，你在终端里输入问题，模型把答案写回终端。现在，你和同学各有一个小程序，都想向这个学习助手提问。

可以让一个程序一直运行：它先把模型加载好，等别人发来问题，再把结果送回去。提问的小程序负责提交消息和显示答案，常驻的程序负责模型计算。前者叫**客户端**，后者叫**服务端**。它们可以在同一台电脑上，也可以隔着网络；本章先放在同一台电脑上，把每一步看清楚。

任务仍然是这个问题：

> 梯度是不是每次都指向最低点？请用一元函数的例子解释，最多写三句话。

模型文件、问题和采样条件固定以后，我们要观察的变化是：请求怎样送到模型那里，结果怎样分段回来，等不下去时又该留下什么记录。

下载[第十三编推理实验包](/labs/inference-experiments/inference-experiments.zip)，从解压后包含 `labs` 的目录运行。Lab80 的标准库客户端会分别保存发出的请求、原始响应体和结束原因。

## 1．“启动服务”到底启动了什么

先打开两个终端。终端A运行模型服务，终端B运行提问脚本。终端B退出以后，A还可以继续接下一条请求；模型不用因为每个新问题都重新加载一遍。

```text
终端B：客户端
    │  POST /v1/chat/completions，正文为JSON
    ▼
127.0.0.1:8000上的服务入口
    │  校验消息 → 应用聊天模板 → 分词 → 等待调度
    ▼
模型引擎：处理提示、生成token、维护KV
    │  token转文字 → 组织响应
    ▼
终端B：保存响应、拼接文字、显示答案
```

这张图里的几样东西不要混在一起：

| 写法 | 表示什么 |
|---|---|
| `127.0.0.1` | 本机回环地址。本例中客户端直接连接同一台电脑上的服务 |
| `8000` | 端口号，帮助操作系统把连接交给对应的服务入口 |
| `/v1/chat/completions` | 服务提供的一条接口路径 |
| `POST` | 这次HTTP请求的方法；消息放在请求体里 |
| `llm0-qwen3-06b` | 本章给已加载模型起的服务别名 |
| 请求ID | 用来关联一次请求的记录；不是模型名称或对话记忆 |

地址写对了，不代表端口已有程序监听；端口能连通，也不代表那是我们想找的模型。后面会分开检查。

<details class="check-question"><summary>地址栏是本机地址，模型一定在这台电脑上吗？</summary>

小林在笔记本上访问 `127.0.0.1:18000`，另一台工作站上的模型也能收到问题。中间多了一个负责转交请求的程序。先看这条路径。

| 在哪里看 | 看到的入口 | 谁接住连接 |
|---|---|---|
| 笔记本 | `127.0.0.1:18000` | 本地转发程序 |
| 工作站 | `127.0.0.1:8000` | 模型服务 |

两个地址都写着 `127.0.0.1`。前一个“本机”指笔记本，后一个指工作站。浏览器只告诉你第一站。要判定文字有没有离开电脑，还得看接住连接的程序做了什么。

再检查一个容易漏掉的区别。**我从哪个地址访问**和**程序在哪些地址上接收连接**是两个问题。只供自己练习时，把模型服务和本地转发入口都明确限制在各自的回环地址。不要照抄允许其他主机连接本地转发端口的选项。可对照 [OpenSSH 的本地转发说明](https://man.openbsd.org/ssh.1#L)和[客户端监听设置](https://man.openbsd.org/ssh_config.5#GatewayPorts)。

本章下面的练习在同一台电脑上直接连接测试服务，不需要工作站或转发程序。

</details>

### 先用一台电脑试出三种结果

假设你昨天启动了另一个模型，今天的服务因为端口被占用而启动失败。浏览器还能访问原来的端口，健康检查也返回 200。你会把今天的问题交给谁？

先做一次没有模型的练习。用 Python 3.12 从解压目录运行下面的命令。若平时用 `python3.12` 或 `py -3.12` 启动它，替换开头的 `python` 即可。

```bash
python -X utf8 -m unittest discover -s labs/80-model-service -p test_loopback.py -v
```

测试自己在 `127.0.0.1` 上申请临时端口，发送人工编写的响应，测完释放端口。它用不到 8000，也不下载权重。先在输出中找这三行。每行的 `ok` 表示客户端**作出了预期判断**，包括正确识别失败。

| 在测试名里找 | 让服务回什么 | 客户端应怎样判断 |
|---|---|---|
| `empty_health_and_matching_identity` | 版本和模型名都对，健康检查返回 200 和空正文 | 可以继续发试探性问题 |
| `three_200s_but_wrong_model` | 三次都是 200，模型列表里只有 `other` | 先停下，检查端口、启动日志和服务别名 |
| `done_but_one_byte_short` | 回答写到了结束标记，但比声明的长度少一个字节 | 留下文字，记录接收失败 |

第二行就能帮你识别昨天的服务。若两个服务恰好使用同一别名，还要查启动记录和模型文件校验值。第三行留到第 6 节拆开看。只做 CPU 练习的读者可以跳过第 2、3 节安装和启动，接着读第 4 节的判断方法。

服务长期运行，也不会自动记住你上次问过什么。普通Chat请求要把这次需要的`messages`一起发来。是否复用相同前缀的KV，是引擎的优化；它不替代你提供正确的对话历史。这个区别可以回看[请求执行链](/zh-cn/course/13-inference-deployment/request-lifecycle)与[KV缓存](/zh-cn/course/13-inference-deployment/kv-cache)。

## 2．先把模型文件与运行环境分开固定

本章使用vLLM v0.29.0，源码提交为：

```text
98dff2a81d747d1dba01a47f939f48c3526d4206
```

模型采用原始`Qwen/Qwen3-0.6B`目录，提交仍为：

```text
c1899de289a04d12100db370d81485cdf75e47ca
```

先按[上一章](/zh-cn/course/13-inference-deployment/local-deployment)第8节的前半段取得完整原模型文件，并完成十个文件的校验。到原目录准备好即可，本章不需要接着转换F16或Q4。目录包含权重、配置、分词文件和聊天模板；本章使用的位置是：

```text
labs/runs/local-deployment/models/qwen3-hf/
```

上一章主线下载的Q8_0 GGUF和这里的原模型目录是两份不同产物。把`.gguf`后缀改成`.safetensors`，不会变成另一种格式。服务别名也不能证明原始文件来自哪个提交，所以要连同上一章生成的校验报告保存模型身份。

### 一条明确的安装路径

下面的服务端命令针对Linux、x86_64、CPython 3.12和NVIDIA GPU。所选发布wheel标记为`manylinux_2_28_x86_64`，因此需要glibc 2.28或更新；固定安装资料的GPU入口最低计算能力为7.5，但所用算子、精度和后端还必须适配具体显卡。这不是Windows原生安装命令，也不能拿去安装Apple的Metal后端。

这里有一处值得学会核对的细节：固定vLLM仓库的安装文字仍写CUDA 12.9，实际PyPI发布包依赖的PyTorch 2.13.0，其Linux包元数据却采用CUDA 13.0.3相关依赖。照着旧文字另塞一组不相容的PyTorch，可能在真正启动前就出问题。本章采用这份发布包依赖，并按CUDA 13.0.3官方Linux配套条件准备580.126.20或更新兼容驱动；更低的同主版本兼容边界还附带限制，不作为这条入门路径的默认条件。这些条件来自[固定发布元数据](https://pypi.org/pypi/vllm/0.29.0/json)、[PyTorch依赖](https://pypi.org/pypi/torch/2.13.0/json)与[CUDA 13.0.3驱动表](https://docs.nvidia.com/cuda/archive/13.0.3/cuda-toolkit-release-notes/index.html#cuda-driver)，不能单凭它们推定所有原生扩展已经加载成功。

先在项目根目录创建单独环境。把下面内容保存为`prepare-service.sh`，用`bash prepare-service.sh`执行；脚本遇错就停。`SERVICE_RUN`是本次安装记录目录，第一次取`service-01`，已有同名目录时会拒绝覆盖。要重新准备时改成新名字，并在后面的启动命令中使用同一个名字。

```bash
#!/usr/bin/env bash
set -euo pipefail
set -C
SERVICE_RUN="labs/runs/model-service/service-01"
mkdir -p labs/runs/model-service
mkdir "$SERVICE_RUN"
python3.12 -m venv "$SERVICE_RUN/.venv"
"$SERVICE_RUN/.venv/bin/python" -m pip install \
  --index-url https://pypi.org/simple --only-binary=vllm \
  --report "$SERVICE_RUN/install-report.json" \
  "vllm==0.29.0" > "$SERVICE_RUN/install.log" 2>&1
"$SERVICE_RUN/.venv/bin/python" -m pip check > "$SERVICE_RUN/pip-check.txt" 2>&1
"$SERVICE_RUN/.venv/bin/python" -m pip freeze > "$SERVICE_RUN/environment.txt"
"$SERVICE_RUN/.venv/bin/python" -m pip --version > "$SERVICE_RUN/pip-version.txt"
python3.12 --version > "$SERVICE_RUN/python-version.txt"
ldd --version > "$SERVICE_RUN/libc-version.txt"
nvidia-smi > "$SERVICE_RUN/device.txt"
```

`set -C`让普通输出重定向拒绝覆盖已有文件。日志重定向以后，错误不一定出现在当前屏幕上，失败时先打开对应日志。`--only-binary=vllm`避免主包退回源码编译，并不保证所有间接依赖也都有wheel。固定顶层版本不意味着所有间接依赖都永远不变，`pip check`检查声明的包依赖，也不能替代GPU算子实际加载。若出现安装错误，先看Python、平台标签、驱动和包版本，别通过不断升级共享训练环境来碰运气。

没有这类GPU时，可以在CPU上运行下面的协议解析练习，理解请求和返回。它只用人工短数据和标准库，不建立网络连接或启动模型，不能拿它证明服务已运行、答案正确或速度更快。模型本地运行仍使用上一章的CPU或Metal路径。

```bash
python3.12 -X utf8 -m unittest discover -s labs/80-model-service -p test_client.py -v
```

## 3．让模型只加载一次，等请求过来

在终端A、项目根目录运行下面的Bash命令。首次服务日志为`server-01.log`；重启服务时换成`server-02.log`，继续使用已准备好的环境，不必重新安装。括号把拒绝覆盖的设置限制在这次命令内。

```bash
( set -C
labs/runs/model-service/service-01/.venv/bin/vllm serve ./labs/runs/local-deployment/models/qwen3-hf \
  --host 127.0.0.1 \
  --port 8000 \
  --served-model-name llm0-qwen3-06b \
  --dtype half \
  --max-model-len 2048 \
  --max-num-seqs 2 \
  --gpu-memory-utilization 0.5 \
  --generation-config vllm \
  --enable-request-id-headers \
  1> labs/runs/model-service/service-01/server-01.log 2>&1
)
```

这是前台服务；终端暂时不回到提示符是正常的。输出已重定向到日志，可以在另一个终端用`tail -f labs/runs/model-service/service-01/server-01.log`查看。结束`tail`只会停止看日志；结束终端A里的前台服务才会停止接单。服务可能还会创建引擎工作进程，一个服务入口不代表整个程序只含一个操作系统进程。实际停止步骤放在本章后面。

逐项看这条命令在约束什么：

| 参数 | 本章含义 | 它不代表什么 |
|---|---|---|
| 本地模型路径 | 读取已核对的原目录 | 别名不能替代文件校验 |
| `--host 127.0.0.1` | 显式绑定本机入口 | 省略host并不能保证只监听本机 |
| `--dtype half` | 采用FP16计算路径；原BF16参数可能发生精度转换 | 不是Q4量化，也不是原始数值逐位不变 |
| `--max-model-len 2048` | 限制本次服务采用的上下文长度 | 不是“输入2048再额外输出任意长度” |
| `--max-num-seqs 2` | 调度每轮最多处理的序列数 | 不是第三个HTTP请求自动被拒绝 |
| `--gpu-memory-utilization 0.5` | 给引擎设置显存预算比例 | 不是保证峰值恰好半张卡，也不是只占一半算力 |
| `--generation-config vllm` | 使用vLLM采样默认设置，再由请求显式给采样参数 | 不等于完全不读取模型generation_config中的其他信息 |
| `--enable-request-id-headers` | 返回可关联的请求ID响应头 | 不赋予请求重试幂等性 |

2048的预算要把模板也算进去。如果格式化后的输入用了1900个token，申请输出128个token，合计2028，尚在预算内；输入用了1950个token再申请128，就到了2078。不要只数用户问题里的汉字。固定实现还会检查过长输入或不合适的输出预算，具体错误参数可能来自不同校验阶段。

显存也不能只算权重。前面已经推过运行内存的大致组成：

$$
\begin{aligned}
M_{\mathrm{run}}\approx{}& M_{\mathrm{weights}}+M_{\mathrm{KV}}\\
&+M_{\mathrm{workspace}}+M_{\mathrm{other}}.
\end{aligned}
$$

权重精度、有效上下文、并发序列、图捕获和临时算子缓冲会改变不同部分。设置比例以后，引擎仍要检查实际可用空间并准备缓存。启动失败时先读日志指向的阶段；降低上下文或并发有时能降低需求，但不能修复不兼容的wheel或缺失的模型文件。

## 4．用四层检查确认它真的准备好了

确认终端 A 的启动日志没有报错，再在终端 B 运行实验包里的 `probe.py`。它依次向本机发三次 GET，不会重试或生成回答。

```bash
python3.12 -X utf8 labs/80-model-service/probe.py --out labs/runs/model-service/readiness-01
```

先读屏幕上的三行，再到输出目录打开 `records.json`。每一行按同样的顺序回答三个问题。查了哪条路径？收到了什么 HTTP 状态？返回的内容符合本章要求吗？

| 路径 | 通过条件 | 保存的响应体 |
|---|---|---|
| `/version` | 200，JSON 中的 `version` 等于 `0.29.0` | `body-0.bin` |
| `/health` | 200，允许空正文 | `body-1.bin` |
| `/v1/models` | 200，JSON 的 `data` 列表里有一项的 `id` 等于 `llm0-qwen3-06b` | `body-2.bin` |

如果最后一行显示 `/v1/models 200 missing model llm0-qwen3-06b`，打开第三条记录看 `ids`，再与终端 A 的 `--served-model-name` 比较。若端口已被别的程序使用，先弄清它是谁。可以给自己的服务另选一个空闲端口，同时修改启动命令、探针和提问客户端的 `--port`，避免误停别人的任务。

三条记录都为 `ok: true` 时脚本返回 0。任一路径连接失败、响应被截断、超过 1 MiB 或内容检查失败，都会记录错误并继续检查剩下的路径，最后返回 1。先处理失败项，再用新的目录名（如 `readiness-02`）复查。原有目录会被拒绝。

这几层各自提供一部分证据：

| 检查 | 说明了什么 | 下一步仍要检查 |
|---|---|---|
| 能建立连接 | 地址和端口存在可连接的程序 | 是哪个服务 |
| `/version` | 该入口报告的引擎版本 | 加载的模型身份 |
| `/health` | 引擎健康路径当前没有报告对应的致命错误 | 是否能完成目标请求 |
| `/v1/models` | 服务登记的模型ID | 实际原文件、模板与输出 |
| 一次完整Chat请求 | 这组条件下请求走完了生成与返回 | 答案是否正确、并发时是否仍符合需求 |

健康检查200不是“模型一定回答正确”。固定实现中，还存在不带完整生成引擎的render-only健康路径；因此我们继续发一次真实问题，而不是停在绿色的健康状态。

## 5．先读懂一封普通请求和响应

本章的[请求文件](https://github.com/DocJlm/llm-from-zero/blob/main/labs/80-model-service/request.json)已经写好。核心结构是：

```json
{
  "model": "llm0-qwen3-06b",
  "messages": [
    {"role": "system", "content": "你是一名中文学习助手。"},
    {"role": "user", "content": "梯度是不是每次都指向最低点？请用一元函数的例子解释，最多写三句话。"}
  ],
  "n": 1,
  "max_completion_tokens": 128,
  "temperature": 0.7,
  "top_p": 0.8,
  "top_k": 20,
  "min_p": 0.0,
  "presence_penalty": 1.5,
  "repetition_penalty": 1.0,
  "chat_template_kwargs": {"enable_thinking": false},
  "stream": false
}
```

`model`是向服务选择模型的名称，`messages`是这次完整提交的消息，`n=1`表示要一个候选回答。`max_completion_tokens`是输出预算；它与输入占用共同受上下文长度约束。温度、top-p、top-k等改变采样，含义接[生成与请求执行](/zh-cn/course/13-inference-deployment/request-lifecycle)；这里显式填写，方便与上一章对照。

`enable_thinking:false`交给聊天模板。在固定Qwen模板中，它会给assistant输入前缀补上一个已经闭合的空thinking段；这是送入模型的格式，不是模型先生成了一段隐藏思考。它也不是任意模型都认识的通用开关：模板不使用的变量，不能凭请求里的名字创造功能。

这里直接发HTTP JSON，所以`top_k`和`chat_template_kwargs`就在顶层。某些OpenAI SDK的调用方法让你通过`extra_body`传额外字段，那是SDK组装请求时的参数。不要把SDK调用外壳原样再套进HTTP正文。在这个固定vLLM版本中，未知键可以被schema允许而没有预期作用，错误套层不一定马上返回400，更可能让你误以为设置已经生效。

运行[本章客户端](https://github.com/DocJlm/llm-from-zero/blob/main/labs/80-model-service/client.py)：

```bash
python3.12 -X utf8 labs/80-model-service/client.py \
  --request labs/80-model-service/request.json \
  --out labs/runs/model-service/nonstream-01
```

输出文件与每种状态的完整说明见[Lab80实验说明](https://github.com/DocJlm/llm-from-zero/blob/main/labs/80-model-service/README.md)。它只向本机发一条请求，没有自动重试。每次尝试使用新输出目录；目录已存在就停止，避免把失败覆盖掉。

打开保存的文件，重点找这些字段，而不是期待与书中一段“标准回答”逐字一致：

| 字段或文件 | 怎样读 |
|---|---|
| `http_status` | HTTP是否返回正常状态；还不能单独判断生成成功 |
| 响应`id` | 本次生成响应的标识；本章带`chatcmpl-`前缀 |
| 响应`model` | 此服务返回的模型名；多别名时可能统一使用第一个注册名 |
| `choices[0].message.content` | 这次返回的完整可见文本 |
| `choices[0].finish_reason` | 为什么结束，如stop或length |
| `usage` | 服务报告的输入、输出等token计数 |
| `response.body` | 实际收到的HTTP响应体；发生错误时也保留 |

回答正确性另外检查。例如用$f(x)=x^2$解释梯度时，导数是$2x$；在$x=2$处，梯度为4，负梯度方向是减小$x$。步长为0.1的一步更新得到1.6，它没有一步跳到最低点0。回答若说“梯度永远指向全局最优点”，即便接口返回200，任务仍然没答对。

## 6．流式输出不是“一行等于一个token”

现在用同一份请求改成流式：

```bash
python3.12 -X utf8 labs/80-model-service/client.py \
  --request labs/80-model-service/request.json --stream \
  --out labs/runs/model-service/stream-01
```

客户端把`stream`改为true，并设置`stream_options.include_usage=true`。服务不用等整个回答写完才返回全部内容，而是陆续发送SSE事件。

下面只是**人工缩短的协议示意**，用来认识事件顺序；它不是模型生成记录，也省略了每个正常事件中的ID、model等字段：

```text
: keep-alive

data: {"choices":[{"index":0,"delta":{"role":"assistant","content":""},"finish_reason":null}]}

data: {"choices":[{"index":0,"delta":{"content":"先看一个例子"},"finish_reason":null}]}

data: {"choices":[{"index":0,"delta":{"content":"。"},"finish_reason":"stop"}]}

data: {"choices":[],"usage":{"prompt_tokens":9,"completion_tokens":3,"total_tokens":12}}

data: [DONE]

```

注意最后一行。把换行写成 `\n`，这段示意以 `data: [DONE]\n\n` 结尾。第一个换行结束字段，第二个换行结束事件。复制后如果编辑器自动删掉了末尾的空行，客户端看到的结果就会改变。

先看每层的边界：

1. 网络一次交来的bytes可能停在一个中文字符中间，也可能包含多个事件。
2. UTF-8解码器要先把字符接完整。
3. SSE用行组织字段，用空行结束一个事件；同一个事件的多条data行要用换行拼起来。
4. data中的JSON再给出delta、finish_reason或usage。
5. 最后才把非空`delta.content`加入用户看到的答案。

这些边界不能互相替代。开头只有role和空content时，没有新的可见文字；以冒号开头的保活行也不是token。终止事件却仍可能带最后一段content，所以要先收文字，再记结束原因。最终usage事件可能没有choices，直接访问`choices[0]`会出错。

本章客户端的主循环做的是这几件事，完整分片处理见源码：

```python
for event_name, data in sse_events(received_byte_chunks):
    new_text = state.accept(event_name, data)
    if new_text:
        print(new_text, end="", flush=True)
```

`sse_events`负责字节与事件边界，`state.accept`负责本章的文本Chat格式。把这两部分分开，排错时就能知道是没有收到完整事件，还是收到了一个错误JSON。

先看一份只有末尾缺空行的响应。假设 HTTP 正文按声明的长度收齐了，最后只写了 `data: [DONE]` 和一个换行。SSE 解析器还在等空行，读到正文末尾也不会自行补上。前面的文字仍然保留，结果为 `incomplete`。

再看开头那个少一个字节的测试。现在调换条件，SSE 的空行完整，已经读到了 `stop` 和 `[DONE]`。假设 HTTP 头写着 `Content-Length: 501`，实际只送来 500 字节就断开。此时 `done` 可以为真，整次请求却要记为 `client_error`。只看屏幕上的回答，很难发现少了什么。

所以循环读到 `[DONE]` 会记下标记，继续把 HTTP 正文读到结束。如果采用分块传输，还要让 HTTP 库读到表示结束的零长度块。如果后面又出现一个完整的数据事件，本章客户端也会报错。HTTP 没有给出长度、也没用分块时，正常关闭连接本身就能划定正文末尾，没有另一个长度可供比对。可对照 [HTTP/1.1 对不完整消息的规定](https://www.rfc-editor.org/rfc/rfc9112.html#section-8)。

## 7．把“结束了”拆成三件事

一个请求结束，可以同时涉及三个问题：网络是否关闭、生成为什么停止、用户的问题是否答好。

| 观察 | 能判断的事 |
|---|---|
| 收到HTTP200 | 服务开始以正常HTTP状态返回 |
| 收到`finish_reason:stop` | 生成到达所采用的停止条件 |
| 收到`finish_reason:length` | 生成达到了长度预算 |
| 收到`[DONE]` | 该流发出了结束标记 |
| 答案通过任务检查 | 这次输出完成了我们要求的内容 |

这些条件不是同义词。固定实现里，已经开始的流也可能先发送`error`对象，再发送`[DONE]`。因此客户端不能仅仅“看到了DONE就返回成功”。

本章的正常完成要求 HTTP 正文读完、文本响应格式符合约定、停止原因是 `stop` 或 `length`，且没有观察到错误。流式还要收到完整的 `[DONE]` 事件。`completed_length` 提醒你检查答案是否写完。usage 缺少时记 `missing_usage=true`，不拿字符数或收到的事件数补一个 token 计数。

这也是为什么要保留`request.json`、`response-headers.json`、`response.body`、`answer.txt`和`result.json`。只保存屏幕上的答案，会丢掉很多解释失败所需的信息。

## 8．不想继续等时，先停哪一层

可以先做一次有明确停止条件的练习：

```bash
python3.12 -X utf8 labs/80-model-service/client.py \
  --request labs/80-model-service/request.json --stream \
  --stop-after-content-events 1 \
  --out labs/runs/model-service/stopped-01
```

这次在客户端解析到第一个非空content事件后就关闭连接。不是收到一个token后停止，因为一个事件可能含多个字。先看`answer.txt`留下哪一段，再看`result.json`的`client_stopped`。

底层一次读取可能已经带回后续事件，因此`response.body`有时比已显示文字更长。也可能你发出停止时，服务器已经把短答案算完了。客户端的“我不再接收”和服务端的“计算已经取消”要分开记录。

请求已经登记、已取得输出队列，而且断连被前端传到生成器的取消分支时，固定vLLM实现会继续向引擎传递abort。请求正在登记、输出队列还没返回时，取消可能发生在另一段交错中；不能用这条正常路径承诺所有时机都已经完成清理。传递到引擎核心的消息发出，也不等于调度器已经发回“全部清完”的确认。已有GPU操作还在使用的KV块，可以进入延迟回收路径；释放块供引擎复用，也不意味着整块显存立即还给操作系统。具体条件见[生成与abort入口](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/engine/async_llm.py#L625)和[请求终止后的块释放](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/core/sched/scheduler.py#L2417)。

所以我们的记录写`server_cleanup_observed=false`。这不是说服务器没有取消，而是客户端没有获得足以证明清理完成的证据。对照服务日志、请求状态与指标时，也要允许它们发生在不同时间点。

### 几种超时各管一段等待

| 设置或动作 | 管什么 |
|---|---|
| 客户端`--timeout 30` | 阻塞socket操作的等待限额 |
| SSE保活注释 | 让连接上仍有数据经过；不是新的模型内容 |
| HTTP keep-alive | HTTP请求之间如何维持空闲连接，不是生成总时限 |
| 服务shutdown等待 | 停止整个服务时怎样处理在途任务 |
| 用户按Ctrl+C停止客户端 | 结束这次本地读取，保存已知状态 |

本章客户端的30秒不是完整请求从头到尾最多30秒。如果不断收到数据，一次次操作都没超时，整个请求仍可能更久。真正需要总截止时间的应用，要在应用层定义整条任务的deadline，并向下游传递取消；还要规定取消后多久仍未确认时怎样记录。不要随手把服务退出等待时间当成单请求生成限额。

### 收到了 [DONE]，传输就完整了吗？ {#stream-ending}

先看[CPU 原始问答与服务记录](/labs/inference-cpu-record/inference-cpu-record.zip)。采集时用的是早一版客户端和本地 llama.cpp 服务。一次 Qwen3 Q8_0 运行中，`nonstream` 和 `stream` 都达到了 128 个输出 token 的上限。`cancel` 在第二个非空内容事件后主动停读，记为 `client_stopped`。后面的 vLLM 指标需要在对应引擎上另行采集。

打开 `stream/response.body`，末尾可以找到 `[DONE]`。它告诉你服务发完了这一串事件。再看 `response-headers.json`，这里 HTTP 用分块方式传输，最后还应有一个长度为零的块。客户端保存的是去掉分块包装的正文，所以单看这个文件，找不到那个块也不能判定丢包。

把 `stream/result.json` 放到旁边。先猜一猜，这次的 **128 个输出 token**，对应多少次能在屏幕上看到新文字的事件？

逐个数 `stream/response.body` 里的完整事件，一共 130 个。第一个只交代角色，中间 126 个各带一段非空文字，最后三个依次交代停止原因、用量和流结束。也就是 $1+126+3=130$。这里 `content_events` 填 126，`usage.completion_tokens` 填 128。换份记录要重新数，有的服务会把最后的文字和停止原因放在一起。

下面用现用客户端重放这份正文。先只拿掉 SSE 最后的空行，再还原空行、只拿掉 HTTP 的零长度块。两次都能读到 `length`，你会把哪次记为传输错误？四种搭配都保留同一段回答，页面显示的是本地重放结果。

<StreamEnding />

再核对答案本身。流式记录举的例子是 $f(x)=-x^2+4$，却把 $f(1)$ 写成了 $-1$。代入得到 $-1+4=3$。而且 $x=0$ 是最高点，函数在实数范围内没有最低点。即使两处结尾都齐全，这个例子也得判错。再看 `cancel`，只收到了“当然可以”，既不能补一个 token 数，也不能据此说服务已经回收了资源。

用包里的 27 份正文在本地分别送给两版客户端，正常重放时两版的状态逐一相同。再单独拿出 25 份没有主动停读的流式响应，保留正文和 `[DONE]`，只故意省掉最后的零长度块。旧版仍把 24 份记为正常停止、1 份记为达到长度上限。现用版对这 25 份都报告读取不完整。

这是人为构造的对照。它说明**相同的回答文字可以对应不同的传输状态**。要判断原来那次调用，还要查当时的客户端和运行记录。下一课可以[亲手对比两个版本](./benchmark#record-client-version)。

## 9．两个人同时问，为什么还需要排队

现在想象同时来了8条请求，而启动参数`max-num-seqs=2`。这个2限制的是每轮调度中的序列数，不能据此断言第3条HTTP请求会收到“繁忙”。前端可以已经接下请求，调度器再让其中一些等待。

在本章n=1的情况下，可以先用下面这张逻辑表理解不同位置；它不是一次服务实测：

| 位置 | 要决定什么 |
|---|---|
| 客户端 | 每个用户是否允许同时发多条，停止后是否重发 |
| 应用接入层 | 最多接下多少个在途请求，等待队列多长 |
| 模型调度器 | 这一轮安排哪些序列、给多少token预算 |
| KV分配器 | 当前请求状态有没有可用位置 |

如果应用只允许2个正在服务、最多6个等候，第9个请求就需要明确的拒绝或稍后再试策略，而不是无限把任务堆进内存。这里的2和6是应用规则示例，不是vLLM上述flag自动设置的两个队列。

**背压**就是把下游处理不过来的事实传回上游：限制继续接单、让调用方等待，或返回约定的忙碌状态。它需要连同超时、队列长度、取消后的空位回收和客户端重试一起设计。所有客户端一看见忙碌就立即再发，反而可能让排队更严重。

可以在两个终端各发一次相同请求，使用不同的输出目录，观察它们的HTTP记录和服务器统计。只做这两次观察，不会测出系统的最大吞吐；输入长度、到达时间、前缀复用和输出长度都会影响结果。完整负载设计留给下一章，先把每个请求发生了什么记清楚。

## 10．日志和指标怎样一起看

客户端每次生成一个新的`X-Request-Id`，服务启用响应头选项后会把相关标识返回；Chat正文ID还带自己的前缀。都保存下来，别要求所有位置的字符串无条件完全相同。若不主动提供ID，不同层各自生成的ID更不能直接当成同一个。

探针加上 `--metrics` 后只请求一次 `/metrics`。在同一个服务进程上，先运行第一条命令，完成你想观察的请求后再运行第二条。

```bash
python3.12 -X utf8 labs/80-model-service/probe.py --metrics --out labs/runs/model-service/metrics-before-01
python3.12 -X utf8 labs/80-model-service/probe.py --metrics --out labs/runs/model-service/metrics-after-01
```

两次的 `records.json` 都会记录发起时刻。另记中间执行了哪些请求。先确认两份记录的 `ok` 都为真，再打开各自的 `body-0.bin` 对照指标名称、标签与数值。这里保存的是 Prometheus 文本。探针只检查 HTTP 状态、接收是否正常、能否解成非空 UTF-8 文本，指标格式和含义要自己核对。若中途重启了服务，累计值可能从头开始，不能直接相减。

服务日志和`/metrics`回答的问题也不同。日志有助于定位具体一次错误，指标更适合看一段时间的状态或累计量。先认识少数与本章有关的量：

| 指标类型 | 看法与限制 |
|---|---|
| running / waiting状态 | 看引擎当前正在运行及等待的请求；固定waiting还包含被跳过等待的部分 |
| `vllm:kv_cache_usage_perc` | KV块池占用比例，1表示100%；不是整张GPU显存百分数 |
| prompt / generation token Counter | 服务累计计数；要比较时间窗口的增量，留意重启 |
| `vllm:request_success_total` | 按`finished_reason`标签计终态；包括异常终态时，不能全部相加当任务成功数 |
| TTFT Histogram | 服务器定义的首输出时间样本分布；起点与客户端计时不同 |

例如Counter从$C_0$变成$C_1$，同一服务连续运行的观察窗口长$\Delta t$，才有这个窗口内的平均增量速率：

$$
r=\frac{C_1-C_0}{\Delta t}.
$$

如果中间服务重启导致Counter归零，这个直接相减就失去原来的意义。再如prompt token计数可能包含缓存贡献，而日志中的计算吞吐可能只计实际计算部分；字段名字看起来相近，也不能随意互换。

客户端记录的`client_first_content_seconds`，从该客户端发起流程计到解析出第一段非空content，包含网络和前端处理的影响。服务端TTFT来自自己的输入到首输出事件，不等待客户端看见文字。首个HTTP响应头、一个保活注释、只有角色的空块，都不等于第一段可见回答。

采用字段和统计起止点可对照[固定指标record实现](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/metrics/loggers.py#L1100)与[TTFT样本计算](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/v1/metrics/stats.py#L428)。

这些记录可以帮助发现“总在启动阶段慢”“排队变长”“输出到一半出错”。要比较硬件或服务配置，还需要同样的请求分布、缓存条件和计时范围，不能只截两行看起来更快的日志。

## 11．出错时，从发生的位置往回找

| 现象 | 先检查什么 |
|---|---|
| 连不上8000端口 | 终端A是否仍运行，日志是否启动失败，地址与端口是否写对 |
| 模型名报错 | 请求别名与`/v1/models`是否一致；普通模型名校验下未知名称会被拒绝 |
| HTTP400 | 保存error的type、param和message，看消息结构、采样范围、输入/输出预算 |
| 一部分采样设置似乎没起作用 | 是否错把`extra_body`嵌入了原始JSON，是否被模型/服务默认值覆盖 |
| thinking表现不同 | 固定模板是否正确，kwargs是否进入模板；别把解析器与模板开关混为一谈 |
| HTTP200却中途失败 | 查原始流里是否出现error、是否收到终止信息与完整DONE |
| 客户端停止后显存没下降 | 块复用、延迟回收和内存池常驻与归还操作系统是不同动作 |
| 重试记录看起来矛盾 | 是否复用了输出目录，是否把另一条请求的ID或日志混进来 |

错误格式也不要硬背一个万能字符串。这个固定版本不同校验路径的400可能写`Bad Request`或`BadRequestError`，参数位置还可能是`input_tokens`、`input_text`或输出预算字段。保留原始错误，再结合请求判断；不要让客户端只认一种message拼写。

本书采用vLLM做主服务路径，上一章的llama.cpp则展示另一种取舍：它使用GGUF与相应CPU/Metal/CUDA构建，模型格式、模板和参数接口都要各自核对。即使两个服务都有Chat兼容入口，扩展字段、默认值和取消实现也未必相同。学会这条完整路径以后，再换引擎时，逐项核对本章这些接口即可。

练习结束后，先停止新客户端请求。在终端A对前台服务按Ctrl+C，观察退出日志和提示符恢复；若还有在途请求，保留它们的客户端终态。不要把“我按了停止”记录成“所有请求成功完成”。本次的`server-01.log`、环境、设备和请求目录都在`labs/runs/`下，该目录不随本书Git提交；请给自己的实验记录另作备份。

## 12．练习

### 练习1：服务还在，为什么它忘记了上一句话

第一次请求问了一个数学问题，第二次只发“再讲具体一点”，服务已经连续运行十分钟。第二次是否必然知道“再讲”指什么？

<details><summary>查看解答</summary>

不必然。常驻引擎保留模型与可复用资源，普通Chat接口没有因此自动取得应用里的对话历史。第二次请求要包含相关messages。前缀缓存的存在，也不能补回客户端根本没提交的上下文。

</details>

### 练习2：200、空角色块、DONE分别证明什么

某次请求收到HTTP200，接着是只有role和空content的事件，最后收到一条error，再收到DONE。客户端应该记录成功吗？

<details><summary>查看解答</summary>

应该保留server_error。200只说明HTTP开始正常响应，空角色块没有新增可见文本，DONE是流结束标记。error没有因为后面出现DONE而消失；还应保留错误体以及是否曾收到部分文字。

</details>

### 练习3：末尾少了一个空行

HTTP 正文按声明的长度收齐了，最后是 `data: [DONE]` 和一个换行，缺少结束事件的空行。能否替服务器补齐空行再判完成？

<details><summary>查看解答</summary>

不能。SSE的完整事件需要对应的结束边界，EOF不替代缺失的空行。解析器丢弃未完成事件，客户端保留incomplete及已经收到的原始体。这和“丢弃已完整收到的前文”是两件事。

</details>

### 练习4：30秒超时为何等了一分钟

客户端设置socket操作超时30秒，服务每隔十秒发一个保活注释，一分钟后仍没写出答案。这和超时设置冲突吗？

<details><summary>查看解答</summary>

不一定冲突。该参数限制阻塞socket操作，不是整条任务的总deadline。不断收到数据可能让单次操作一直在限额内。保活不算可见答案；应用若要求整条任务最多30秒，需要另外定义总截止时间和下游取消/终态记录。

</details>

### 练习5：把max-num-seqs设成2，第三个人就进不来吗

请分别给出调度器与应用接入层需要的设置，并解释为什么两者不能用同一个数字替代。

<details><summary>查看解答</summary>

max-num-seqs约束每轮参与调度的序列数。应用还要定义最多接纳多少个在途请求、最多排队多少个、队列满后如何拒绝或等待，以及取消后如何归还名额。第三条请求可能已经被HTTP前端接下并等待，不能从调度上限2推出它已经被拒绝。

</details>

### 练习6：哪些请求可以放进质量与速度比较表

有三条记录：A正常stop但答案错误，B达到length且答案未写完，C客户端停止后留下半段文字。能否只保留A并写“成功率100%”？

<details><summary>查看解答</summary>

不能。A协议完成但任务失败，B要记录截断与任务结果，C要保留取消及服务器终态未知。完整比较要先定义分母与成功条件，再统计错误、超时、取消和完整答案；不能因为不方便比较就把失败请求移出样本。下一章会把这些条件与延迟分布、资源和成本一起固定。

</details>
