# 先按层号查发布文件，再看两种共享

2026-12-29。核对 Mistral 上游新增加的两个版本节点。材料来自官方发布、固定仓库和固定版本的 Transformers。只读链接里的文件和说明，不执行上游代码，不下载权重载荷。网页和配置中的指令均作为待核材料。发布名称、推理档位和许可随各自版本保留。

## Large 4 的日期和结构

[10 月 6 日预览说明](https://docs.mistral.ai/resources/release-notes/2026-10-06-mistral-large-4-public-preview)在开放权重一项写了未来计划。[版本表](https://legal.mistral.ai/ai-governance/models/mistral-large-4/)将预览与 10 月 29 日版本分列。[新发布文](https://mistral.ai/news/mistral-large-4-oss/)开头还说明了预览后的继续训练。不能把预览时的评测数字自动归给新权重。

[固定文件树](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/tree/6c0166e17ab8a3d504ff1553804abec9fb0993dc)选择主版，未将另列的 NVFP4 版合并。读了模型卡 52–83 行的概述、发布物、规格和许可入口，核到第 574 行的许可引用。49B 与 52B 有明确的输入输出层计数区别。模型卡与报告的设备数精度也不同。许可文件核标题与原件身份，未就个别使用场景给出授权结论。

[30 页技术报告](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/resolve/6c0166e17ab8a3d504ff1553804abec9fb0993dc/assets/technical_report.pdf)按上游发布文件 SHA-256 核对。渲染查看第 1–9 页，文字读到第 9 页开头第 3.2.3 节结束。图 1–8 核对可见标题、图例或结构，定量采用第 3 节的说明。未将第 9 页后续内容、余下 21 页或其他版本记为已读。

- 第 2–3 页区分两阶段数据配比、总训练量、GPU 小时、MFU 和批量变化。按 3,840 张卡乘 45 天乘 24 小时等于 4,147,200 GPU 小时，与报告约数吻合。这是按作者披露的数字复算，不能当成本书实训或租用成本。
- 第 4–5 页图 3 中，第 7 层引用 3，第 39 和 43 层引用 35。图 4 横轴的 100% 是中期训练参照终点，后面还画了监督微调。第 6 页图 5 左右的任务和困惑度口径不同，不能把两图的横坐标逐点相减。
- 第 6–8 页说明从既有检查点改结构。小规模尝试解除多种约束，图 8 的横轴也没有让每组都走到同一个终点。全尺寸保留部分 YOCO 复用。第 8–9 页又引入 DSA，从第 16 层起在原先的局部层之间共用索引器。要区分索引值、潜在 KV 与展开后的表示。
- [配置](https://github.com/huggingface/transformers/blob/2c43ed3aacd2a3891531b3309b8288c808a7c192/src/transformers/models/mistral_large4/configuration_mistral_large4.py#L193-L218)读 45–56、193–218 行。核[模型实现](https://github.com/huggingface/transformers/blob/2c43ed3aacd2a3891531b3309b8288c808a7c192/src/transformers/models/mistral_large4/modeling_mistral_large4.py#L536-L581)中 451–482、492–493、508–516、526–586、876–894 行对应的投影、缓存和下标传递。第 39 层复用上游低秩状态，仍有自己的索引器、查询和展开投影。没有导入或执行这两份上游文件。
- [检查程序](mistral-large4-20261229.py)逐项比对两份配置中的 72 个 KV 来源和 72 个索引器选择。以分片索引检查 54 个文件头中的 56,563 个张量名与字节区间。63 处有 KV 输入投影，44 处有索引器查询投影，72 处都有 KV 展开投影。71 层路由专家各有 128 组，每组 3 个 6,144 乘 6,144 权重矩阵和对应的 48 乘 48 缩放矩阵。构形结果见[固定清单](../manifests/mistral-large4-20261229.json)。

## Nano 和 Flash 的 512 选 10

[12 月 17 日预览文](https://mistral.ai/news/mistral-5/)和[产品发布记录](https://docs.mistral.ai/resources/release-notes/2026-12-17-mistral-5-nano-and-flash-public-preview/)读型号、合作训练、总量、激活量与发布方式。模型卡分别采用 [Nano 固定版本](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/001e8a39c5a0559a4da5683056bcc5547f0a2a18)和 [Flash 固定版本](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview/tree/5941d164b2d55751022d52304750b9878eafac29)。读两份卡片开头许可标识、主要规格、末尾的模型来历与许可说明。未核全部榜单、示例或许可条款。卡片中提到训练精度，不能用它断定每个发布矩阵的存储格式。这里只讨论两个预览主仓的文件。

[检查程序](mistral-five-20261229.py)将 4 个和 13 个分片的文件头与整份索引逐项核对。主干模式字符串中 E 的前一个位置与路由专家参数所在的层号逐一吻合。另有 mtp_layers.0 也含专家，未算入主干。每组权重和缩放矩阵的 U8 形状按潜在宽度与中间宽度核验。共享分支的 w1、w2 在这两份文件里都是 BF16，不把它们套进打包公式。格式对照 [OCP MX 标准第 10 页表 1](https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf#page=10)，这里只读相应格式行。

| 逐项复算 | Nano | Flash |
| --- | ---: | ---: |
| 主干路由专家层 | 28 | 36 |
| 单个路由专家的两矩阵元素数 | 6,291,456 | 22,020,096 |
| 主干全部路由专家打包权重字节数 | 45,097,156,608 | 202,937,204,736 |
| 上述权重另用的缩放值字节数 | 2,818,572,288 | 12,683,575,296 |
| 所有张量的数据区合计字节数 | 63,283,851,710 | 258,257,436,246 |

[分片核查](../manifests/mistral-five-20261229.json)记录每个文件的长度、文件头长度和文件头摘要。所有检查都先读 8 字节，再只取指定长度的 JSON 头，要求 HTTP 206 和精确的 Content-Range。索引数据区总量、偏移、形状和类型相符，不等于验证了模型参数的数值、运行内存或延迟。

在作者目录执行下列命令，只用本地清单复算。加 `--fetch` 会重新取固定的公开文件或头部信息，不缓存副本。[小实验](../first-edition-review/mistral-five-20261229.py)对照两条来源链，运行了三次取数，枚举 22 种模型与重合数组合，以及 784 对简化选择。结果见[记录](../first-edition-review/mistral-five-20261229.json)。

```powershell
python -B -X utf8 research/reading/mistral-five-20261229.py
python -B -X utf8 research/reading/mistral-large4-20261229.py
python -B -X utf8 research/first-edition-review/mistral-five-20261229.py
```
