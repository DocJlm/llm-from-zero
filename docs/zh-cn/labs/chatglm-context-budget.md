---
id: lab-chatglm-context-budget
title: 先认清发布版本，再数KV缓存
description: 用标准库CPU小数组验证KV分组与存储字节，区分长度声明、输出预留和实际模型资源，再设计单卡及四卡测量。
kind: lab
part: 开放模型与研究实验
hardware: "CPU，KV 数组和存储核算；单卡、四卡为测量设计"
order: 142
prerequisites:
  - id: course-inference-kv-cache
    title: 留下K/V以后，哪些计算可以省下来
    link: /zh-cn/course/13-inference-deployment/kv-cache
related:
  - model-chatglm-glm4
  - paper-chatglm
  - course-rotary-long-context
  - course-multi-head-attention
  - resource-memory-ledger
goals:
  - 按固定配置核算缓存元素，而不误称显存峰值
  - 区分共同长度比较与各自上限比较
  - 把完整提示、输出预留和实际已处理token分开
  - 设计保留版本、失败和并行布局的系统测量
code: labs/128-chatglm-context-budget/README.md
sources:
  - title: ChatGLM家族报告
    url: https://arxiv.org/abs/2406.12793v2
    version: v2，2024-07-30；方法背景，不是本实验的模型测量
  - title: 固定128K发布配置
    url: https://huggingface.co/zai-org/glm-4-9b-chat/blob/bd8234fe5e0c09c48637a92abb0c797cb5fa0e73/config.json
    version: 模型配置；另核同revision tokenizer长度声明
  - title: 固定1M发布配置
    url: https://huggingface.co/zai-org/glm-4-9b-chat-1m/blob/f8579ac096986e44ba24a5060d2fb79bedb56ef3/config.json
    version: 模型配置；另核同revision tokenizer长度声明
---

<script setup>
import GlmWindows from '../../.vitepress/theme/components/GlmWindows.vue'
</script>

# 先认清发布版本，再数KV缓存

两个模型都叫9B，一个写128K，一个写1M。能否只把前者资源乘8？先把版本里的整数读出来：两者的KV组数也不同，因此完整窗口的缓存元素差16倍。这个结果依然不能告诉你需要哪张显卡，因为缓存只是总资源的一部分。

第一份程序使用 Python 标准库，在 CPU 上数整数和很小的 uint16 占位缓冲。第 3 节的补充实验用 PyTorch 比较缓存续接和完整重算。两者都不下载模型或词表。先保存可复核结果，再用网页交互改变条件。

## 1 下载、运行并保留输入

下载[Lab128完整练习包](/labs/128-chatglm-context-budget/chatglm-context-budget-v1.zip)，解压后保留目录结构。Python3.10或更新版本即可，已有结果使用3.13.7。包内含源码、输入、v1/v2历史结果、完整研究设计、三篇说明、来源记录与许可；Vue交互需完整网站，Python程序可独立运行。

从包根目录运行：

```sh
python -B -X utf8 labs/128-chatglm-context-budget/inspect_cache.py --out labs/runs/my-cache-check
```

输出目录必须尚不存在。程序保存当次输入、脚本和`report.json`，带代码/输入SHA-256。来源字段仅帮助定位配置；CLI不联网验证读者改写的来源，制作记录另用固定原文件核回。

单独查看[输入表](/labs/128-chatglm-context-budget/case-v1.json)、[程序文本](/labs/128-chatglm-context-budget/inspect_cache.py.txt)、[已保存CPU报告](/labs/128-chatglm-context-budget/cpu-report-v2.json)、[完整系统设计](/labs/128-chatglm-context-budget/research-design-v1.txt)和[下载校验值](/labs/128-chatglm-context-budget/SHA256SUMS.txt)。v1原件保留；v2补V摘要、明确小端uint16摘要表示并收紧预算ID，共同数值不变。

## 2 缓存里到底存了多少数

L层、批量B、已经处理T个token、G组KV、每组宽D、每元素s字节，K和V各存一份，载荷是`2×L×B×T×G×D×s`。注意力的查询Q、权重、临时计算、视觉输入和分配器都不在这个乘法里。

| 固定发布项 | 层数 | 查询头 / KV组 | 配置长度 | B=1、两字节满长KV |
| --- | ---: | ---: | ---: | ---: |
| ChatGLM-6B | 28 | 32 / 32 | 2048 | 0.875GiB |
| ChatGLM2-6B | 28 | 32 / 2 | 32768 | 0.875GiB |
| ChatGLM3-6B默认 | 28 | 32 / 2 | 8192 | 0.21875GiB |
| GLM-4-9B Base | 40 | 32 / 2 | 8192 | 0.3125GiB |
| GLM-4-9B-Chat | 40 | 32 / 2 | 131072 | 5GiB |
| GLM-4-9B-Chat-1M | 40 | 32 / 4 | 1048576 | 80GiB |
| GLM-4V-9B语言部分 | 40 | 32 / 2 | 8192 | 0.3125GiB |

头宽都为128；1GiB是2³⁰字节。末行没有计算视觉编码器，更不能把0.3125GiB写成多模态推理总显存。两版Chat长度8倍、组数2倍，共同形成16倍；共同2048token时只差组数的2倍。到[带读页的分组交互](/zh-cn/papers/chatglm)切换这两种比较。

程序还实际构造八个命名的占位缓冲，不统计临时切片或其他Python对象：2层、批量1、8查询头、头宽4。7token/2组的紧凑K/V共448B；56token/4组共7168B。复制成每个查询头各有K/V后，分别1792B与14336B。用`memoryview.nbytes`检查实际缓冲，摘要统一为小端uint16；这没有执行浮点注意力或申请80GiB真实模型缓存。

## 3 提示放得下，还要给回答留位置

128K版模型声明131072，tokenizer声明128000；1M版分别1048576与1024000。这里明确取两者较小值作保守预算门。它不是对所有推理框架截断规则的描述，也不能由“通过”推出硬件或质量通过。

<ChatGlmContextLab mode="budget" />

默认127744个提示token再留256，恰为128000。多一个提示token，就会出现“模型声明通过、两声明门超出”。提示应是已经数好的完整输入，包含系统文本、角色前缀、历史和生成前缀；不能把粘贴的汉字数当token数。

输出预留也不等于实际已处理数量。预填充已给出第1个新token；产生总共256个新token时，通常再执行255次续接，最终缓存包含T+255个已处理token，最后生成的那个尚未送回。T+256是保守预留，测量时仍要核实际缓存长度。

### 生成三个符号，缓存为什么只多两个位置？ {#three-outputs}

给模型八个编号，让它接着写三个。每一步都把已经写出来的编号列在纸上，再圈出真正送进过模型的那几个。最后一行纸上有 11 个编号，圈却只有 10 个。

[下载缓存与补空共用的实验包](/labs/glm-windows/glm-windows.zip)。在解压根目录用第一条命令看已存结果。后两条命令可以用 CPU 版 PyTorch 和 NumPy 重新生成并检查缓存报告。包中另有[双进程的环境与梯度对照](./glm130b-gradient-shrink#uneven-targets)，这两条缓存命令不需要启动第二个进程。

```sh
python -B -I -S labs/126-glm-blank-infilling/short_cpu/read_runs.py
python -B -X utf8 labs/128-chatglm-context-budget/cache_steps.py --out my-cache.json
python -B -I -S labs/126-glm-blank-infilling/short_cpu/read_runs.py --cache my-cache.json
```

这次用两层很小的注意力网络实际做续接。每层有 8 个查询头，每个头宽 4。模型用固定的随机权重，词表只有 32 个编号。程序每步都选分数最高的编号。一条路径保留 K 和 V，另一条丢掉缓存，从第一个位置重新算。两条路径逐层对照 K 和 V，还比较全部 32 个候选分数。

<GlmWindows mode="cache" />

<details class="check-question"><summary>提示长 8、用两组 K/V，选出 18 时缓存里有 18 吗？</summary>

这里问刚选出的那个 18 是否已经回送。八个输入先给出 4，回送 4 后给出 18。此刻缓存有 9 个位置。要再得到 24，才把 18 送回去。此时已处理 10 个位置，24 仍在缓存外。

</details>

<details class="check-question"><summary>同样十个位置，为什么这里要 2,560 字节？</summary>

K 和 V 各一份，2 层，10 个位置，2 组，每组 4 个数。为了仔细核对差异，小网络用 8 字节的双精度数。乘起来是 2×2×10×2×4×8＝2,560 字节。上面那份发布配置账按每个数 2 字节计算，两处用的精度不同。

</details>

<details class="check-question"><summary>新送入的符号只有一行，为什么不能只让它读第零列？</summary>

本次输入的第 0 行，可能已经是整段的第 8 号位置。前面有 8 个旧位置，再加上自己，应能读第 0 至 8 列。故意忘记旧长度后，程序仍会给出 32 个分数。看八输入、两组时的第二个输出，最大分数差约为 0.63824。正确续接时最大差约为 1.67×10⁻¹⁶。只看形状会错过这个问题。

</details>

<details class="check-question"><summary>八个查询头分给四张卡，两组 K/V 会怎样分？</summary>

按连续编号分，每张卡拿两个查询头。若 0 至 3 号查询头共用第 0 组，4 至 7 号共用第 1 组，而且每张卡都在本地保存自己要用的组，四张卡就分别保存 0、0、1、1。每组各有两份，每卡保存原来两组中的一组。改成四个组，每组供两个头用，才刚好一张卡一组且无重复。这是指定分法的算术。读回真实后端的布局后，才能填写[资源账](../resources/memory-ledger)。

</details>

## 4 只改变一个条件，结果应该怎样变

复制`labs/128-chatglm-context-budget/case-v1.json`到包根，改名`case-short.json`，只将`comparison_tokens`从2048改为1024：

```sh
python -B -X utf8 labs/128-chatglm-context-budget/inspect_cache.py --case case-short.json --out labs/runs/my-short-comparison
```

共同长度载荷应减半，各发布项完整窗口载荷保持不变。两份结果都有输入身份，所以能核对你改变的是T还是G。若顺手改了组数，就不再是一次单条件比较。

程序拒绝已有输出目录、布尔值冒充整数、重复JSON键、非有限值、不整除查询头的组数、超过小缓冲边界的输入、预算案例引用不存在的发布项和输出文件名冲突。拒绝时不覆盖原结果；超出长度的教学案例则正常写报告并显示false，它没有启动真实模型请求。

把两份报告留下，写清“16倍来自哪两个变化”“哪个量减半、哪个量不动”以及“通过预算仍缺哪几项证据”。再到[资源账](/zh-cn/resources/memory-ledger)补上权重、激活、运行库和服务池。

## 5 真实测量要固定哪些条件

完整协议固定两个Chat模型revision、两个原创重复文本流和三条执行轨道：单卡原实现、单卡服务引擎、四卡同引擎。共同输入512、2048、8192、32768、65536、126976token；1M另增262144、524288、1000000，统一生成256个。

15个模型/长度组合×2输入×3轨道，最多90格；每格1次预热、3次计量。90预热/270计量全为设计，当前真实模型执行器与运行环境锁尚未产生。重复文本是系统工作量，不是长文理解测验。

执行前要锁实际Python/Torch/Transformers/vLLM、CUDA/NCCL、驱动、GPU和内核，核权重、词表、输入ID和处理规则。每格新worker只加载一次，冷启动单列，权重驻留后做请求测量；服务运行上限设为该格T+256，固定0.90服务池，明确BF16和无前缀共享。短请求不应仅因默认预留整段1M而被提前误拒。

先用8/32token短程核真实K/V布局、缓存续接、mask和位置，再从短到长测量。明显容量不足或实际OOM的格保留失败阶段和原条件，不悄悄截短、量化或卸载。分别记录加载、预填充、255步解码和清理时间，以及元素载荷、框架已分配/预留、驱动占用和CPU RSS；三次原数、中位数与范围都保留。

## 6 四张卡为什么不能直接把缓存除四

四卡轨道要求Linux/CUDA/NCCL、同型号设备、TP=4、PP=1、单请求。128K模型只有2组KV，后端可能复制KV组以匹配四路张量并行；1M有4组也仍需看实际分配。权重分片、KV复制、服务池和通信缓冲各自核对，不能把5GiB或80GiB直接除4当实测每卡峰值。

每rank保存布局与资源，计时前后同步；吞吐按一个全局请求和墙钟时间计算，不把四份相同请求日志重复累加。协议还规定数值预检、完整格原子保存和中断恢复；缺失或失败格不插值成漂亮曲线。

当前 CPU 证据涵盖固定整数、小型存储布局和两层自写网络的续接结果。未来系统测量最多支持指定模型、输入、软件和设备的资源/时延；长文理解需要另有答案、证据位置、干扰和缺失条件的质量实验。沿[历史家族专题](/zh-cn/models/chatglm-glm4)与[原报告带读](/zh-cn/papers/chatglm)继续检查不同发布物和评测对象。
