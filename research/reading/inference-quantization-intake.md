# 1306 / 1307 量化资料接续清单

2026-09-21。本文件是写作前的入读与排重清单，不是新论文全文阅读记录。仅盘点已有课程、研究台账、来源manifest和Lab53交接；没有下载或阅读新论文、打开旧论文原页、执行源码/旧Lab或新增量化计算。原阅读者与本次盘点分开登记。

## 先保留已有证据，不重做NF4一章

第十三编规划的1306要补的是一般量化中的尺度、零点、舍入/裁剪、量化轴与实际载荷；1307要补的是离群特征、变换与校准目标。第1005章和Lab53已经把NF4、双量化及冻结底座讲到很细，不应再安排一轮相同实验。

本次完整读`research/curriculum-inference.md`，重点17、56–66、102、114行；检索现行`docs/zh-cn/course/10-finetuning/qlora-quantized-base.md`标题与相关术语，未重新全文审稿。后者已有NF4编号、4bit存储与计算精度、双量化、两级误差、重新合并量化、内存与分页、六题，1306可用短回顾和链接承接。

父级补充：root本轮另完整读正式1005（1–150及151–末尾）与Lab53 README全文，确认1306侧重uniform affine、粒度及W/A/KV对象；只读文本，无报告重算。这是root的接续阅读，不计为本人上游全文阅读。

### QLoRA原论文：已有充分全文阅读

| 项目 | 已有证据与本次采用方式 |
|---|---|
| 固定原文 | [QLoRA v1，2305.14314v1](https://arxiv.org/abs/2305.14314v1)，26页；`.references/adaptation-primary/qlora-v1/source.pdf` |
| 原件身份 | `research/manifests/adaptation-primary-qlora-v1.json`；PDF 1,065,470B，SHA `33a4e757c19d6ea8d3cca8958fce8fe405e290272e135c99ee66065c775d5bd1`。此处引用原记录身份，不重新获取或全包验哈希。 |
| 真正阅读记录 | `research/reading/adaptation-primary-qlora.md:5`及`adaptation-primary-qlora-reading.jsonl`的26条逐页记录。原读者`/root/read_foundations`于2026-09-20读完26页全部文字、附录A–G与参考列表；看PNG 1–16、22–26，覆盖全部图1–6、表1–13。17–21只读参考文字，未称看图或读完被引论文。 |
| 本次实际范围 | 完整读QLoRA中文笔记；逐页台账结构化提取全部26条path/read_scope/status，初次长输出截断的中段没有计成全文显示。没有重读论文正文或图。 |
| 后续处理 | 直接继承既有全文阅读。需要引用时定位p3–5、p24附录E、p26条件账即可，不再把整篇列为待全文读。 |

获取manifest仍保留`acquired_not_read`，描述获取时点；后来的逐页台账已经完成阅读。不能只读获取状态就判断全文尚未读，也不能反过来把别的论文出现在QLoRA参考列表里算成那些论文已读。

可直接复用的结论：

- `adaptation-primary-qlora.md:9–15`：NF4是16个非均匀码本代表值，4bit保存编号；附录E有精确0。分组absmax会影响分布，不能把作者正态最优表述泛化到所有实际权重与指标。冻结底座仍参与输入梯度，存储4bit不等于所有乘法、梯度和状态都4bit。
- 同记录15行：64个权重共享FP32尺度的摊销；双量化64/256条件下0.126953125 bit/参数的额外尺度账，必须另计offset、尾部、未量化层等。不是把原4bit权重再变成2bit。
- 同记录17、39–43行：paging改变驻留位置，不减少总状态；论文图6是指定batch/长度/checkpoint条件的分解，未计attention，不能据此承诺真实显存峰值。

### 固定实现：已经读过的只是采用范围

`research/reading/adaptation-primary-code.md`和`adaptation-primary-code-reading.jsonl`给实际行范围；`research/manifests/adaptation-primary-<owner>--<repo>.json`给原件URL/字节/SHA。此次完整读代码笔记，并提取QLoRA/bnb相关台账；未打开或执行这些上游源码。

| 来源 | 固定版本与原已读范围 | 1306可复用点 |
|---|---|---|
| artidoro/qlora | `7f4e95a68dc076bea9b3a413d2b512eca6d004e5`，取得时HEAD，不能冒充论文发表时提交；README、LICENSE、requirements、qlora.py、7B/65B两个脚本共6文件全文。 | 模块选择、量化存储与compute dtype分开；旧脚本不作为当前安装/推理方案。 |
| bitsandbytes 0.40.0 | `817bdf632529329bb5ba73260e8bdbe22bb9e9d2`；functional.py 169–188、236–353、570–924、1454–1514；nn/modules.py 141–233；autograd/_functions.py 494–579；kernels.cu 223–337、727–900；optimizer.py 242–324、373–445、adamw.py全文属旧分页阅读。 | NF4常量/分组/半字节存放；scale减均值后以dynamic map量化；反量化后的浮点计算与受条件限制的gemv4bit分支不同。 |
| PEFT 0.4.0 | `0769587a3cd80ad2ae508cc06efbf54ddca821b3`；旧台账为tuners/lora.py 46–117、183–318、639–834、1092–1146及utils/other.py 62–108等局部阅读。 | 只在承接冻结底座/adapter时复用；不为推理基础量化扩审PEFT。 |

bnb functional原件SHA为`3cd45d8bc9cfb049bf5d69dfc24151ae6343a43bc39f042f8c5117ff615dff57`。`adaptation-primary-code.md:69–73`明确NF4编号7是零、码打包与CUDA路径限制，以及双量化默认dynamic map不是E4M3/E5M2。不要把现有4bit局部源读登记为LLM.int8全实现已审，更不应为1306重审所有CUDA kernel。

### Lab53：有现成机制证据，保持旧结果

实际阅读全文：`labs/53-low-rank-adaptation/README.md`、`research/reading/adaptation-lab-handoff.md`、`adaptation-primary-root-review.md`、`adaptation-root-review.md`；`adaptation-editor-review-independent.md`只读1–90行相关独立复核与修订说明。读取`sources.json`全文及`adaptation-lab-freeze.json`结构/相关文件身份，不读取1.6MB报告全数组，不执行验证器。

| 原产物 | 原freeze记录的身份 |
|---|---|
| `labs/53-low-rank-adaptation/outputs/cpu-formal/report.json` | 1,599,068B；SHA `34d5d0e39d1b059c9cd1b920de3aa6a1a7458d799596263e5c32742ef66cf00f` |
| `labs/53-low-rank-adaptation/quantization.py` | SHA `5c29330bc8ed2aeb1ebb23fb90a538375b29cab870f8382012e3f58e2c6804ea` |
| `labs/53-low-rank-adaptation/sources.json` | SHA `d9042f0d39c27247d3ec658a4ec18d1de2da57a996ab94aa7b3a8bcf37563926` |

可直接继承README76–101行所述NF4/DQ机制：自定义float64最近码本、等距低编号、高/低半字节、奇数零码补位和真实count；16数小例及16,449数/258尺度/256+2尾组；两级误差的交叉项。小网络每矩阵只有一个scale，导致NF4与DQ结果相同的退化条件已明确，不能重新包装成“双量化无损”。

原实验使用CPU float64，不运行PEFT/bnb；自己的JSON格式不兼容其checkpoint。条件资源场景未实例化真实LM，不含activation/反量化暂存/allocator，非峰值。root曾另做131数及独立方向检查，属于既存结果，本轮也不重跑。1005独立审校已删不受支持的“IEEE E4M3”定语，接续时勿重新带回。

## 1306：最多三个首要问题

1. **4位代码怎样还原为数？** 明确整数码的范围、scale/zero point、舍入与裁剪规则；对称/非对称与逐tensor/通道/group各按哪根轴共享信息。用显式给定约定推导，不能把NF4码本编号当有符号INT4或FP4。
2. **究竟省了哪些字节、在哪一步计算？** 同一矩阵分别数packed码、尺度/零点、尾组、未量化模块及临时解码；W4A16/W8A8/KV改变的对象分开，存储/输入/累加dtype分开。复用Lab53尾项，不再造第二套NF4实验。
3. **数更接近，是否足以证明回答更好、更快？** 参数误差、给定输入下的输出误差、任务质量与实际kernel速度是不同证据。静态载荷不等于文件大小、加载占用或峰值，不以“4bit”代替质量和性能测量条件。

最小来源队列：

- **复用项，无新增全文阅读：** 上述QLoRA v1、固定bnb片段和Lab53记录已够支撑NF4/DQ承接。只在引用具体公式时回定位旧页/旧记录，不新计全文。
- **唯一基础定义缺口：** 若正文采用一般affine整数量化接口，接续研究时固定PyTorch2.8的observer/qparam定义，完整读取实际采用的scale/zero-point计算函数及必要调用点；优先核`torch/ao/quantization/observer.py`在既定提交`ba56102387ef21a3b04b357e5b183d48f0afefc7`的官方原件。这个文件是待读定位建议，本轮未获取、未确认其函数行号/全部边界，不能先写“已核”。无需为此读完整QAT/后端库。
- **共用项：** 1307首批LLM.int8/SmoothQuant一手阅读可提供weight/activation位置与误差目标的对照，不为1306再开另一批格式论文。

## 1307现有阅读缺口与最小队列

本轮先请`torch_mode_source`只读检索现有记录，本人接收其定位后亲读下列crosscheck全文和所列5条Datawhale台账。没有打开这些教程原文件或新原论文。大范围首轮rg输出有截断，只用于发现路径；后续定点记录才作为本清单证据。

| 方法 | 现有一手证据 | 仍缺什么 |
|---|---|---|
| LLM.int8 | [2208.07339v2](https://arxiv.org/abs/2208.07339v2)；`systems-quantization-crosscheck.md:3,7,9,18`明确仅摘要/书目信息。摘要核到vector-wise量化与离群特征16位分支。 | 正文公式、图表、实验条件、附录和所采用算法实现均未精读；本次未找到独立论文PDF/HTML manifest及SHA。 |
| SmoothQuant | [2211.10438v7](https://arxiv.org/abs/2211.10438v7)；同记录5行及范围说明。摘要核到无需训练、等价变换迁移激活量化难度。 | 正文/附录/图表、缩放选择与量化部署路径待读；不能拿摘要证明所有舍入后仍等价或速度承诺。未找到原论文缓存身份。 |
| GPTQ | [2210.17323v2](https://arxiv.org/abs/2210.17323v2)；同记录6行及范围说明。摘要核到一次性近似二阶权重量化。 | 正文/附录/图表、重建目标、阻尼/顺序/分块与实际实现待读；不是已经完成GPTQ算法审计。未找到原论文缓存身份。 |
| AWQ | 此次相关research/reading与manifest检索中，未找到固定原论文版本、全文记录或原件SHA。已有内容主要是下表二手解释/调用示例。 | 先核官方作者入口和选定arXiv版本，再读完整正文、附录及全部图表。当前不虚设原文版本或将工具教程标成原算法已读。 |

### 二手材料的已有阅读，不能替代上述缺口

| 实际记录 | 原固定版本与原已读范围 | 应保留的具体区别 |
|---|---|---|
| `systems-batch07-deploy01.jsonl:2` | llm-deploy `55b79afdbc72508f2d19086809a4289ffee59a3c`，`docs/chapter1/chapter1_2.md`全部1–288行文字/公式/代码；图及外链未算全文。 | CNN静态量化代码不实现LLM.int8；SmoothQuant不是平滑损失正则/微调；GPTQ不是QAT。已有纠错足够继承，勿再做整篇教程审计。 |
| `language-batch10c.jsonl:3` | base-llm `b46efecd456cde9b3b0a572d289996dd106a1425`，`docs/chapter13/01_quantization.md`581行全文；当时6图/7外链未读。 | 有四方法讲解，但保留GB/GiB、无条件显存比例、误差目标与校准泛化等原台账限制。 |
| `language-batch10c.jsonl:4` | 同base-llm提交，`code/C13/01_qwen2.5_llmcompressor.ipynb`15 cells及保存文本输出已读，重复日志按记录规则规整后读；未运行。 | GPTQ/AWQ W4A16的工具调用不等于原论文实现通读；不同问题/缺基座及统一评测、缺完整硬件条件，不是两方法优劣证据。 |
| `language-batch14e.jsonl:2` | llm-algo-leetcode `518cc451c51a1e86d6e17f304147135d2a8cb379`，`40_GPTQ_and_AWQ_Weight_Quantization.ipynb`17 cells含TODO/答案/测试/可选实验全读；SVG仅图注，外链未读。 | 标作GPTQ的路径是RTN分组absmax，未实现二阶顺序补偿；AWQ用高精度列保护替代真实缩放/搜索。不能继承“已复现GPTQ/AWQ”的标签。 |
| `language-base-pdf-segments.jsonl:33` | 同base-llm版本，PDF物理394–400页文字与逐页图已读，含图13-1至13-5/表13-1。 | 后续PDF视觉补读仍是二手教材，并非四篇原论文正文或其全部图表；不自动抹去另一版Markdown全部媒体缺口。 |

对应原件身份保留在既有manifest；下列均为记录引用，不是本轮重新验全部缓存：

- `research/manifests/datawhalechina--llm-deploy.json:97–102`：chapter1_2.md SHA `4c31a649d17cfe0c604e7578471d9f0aeac85fcfc20a2cc497559ff7a953bbfc`。
- `research/manifests/datawhalechina--base-llm.json:1670–1675`：量化Markdown SHA `fff5bb4a36cbe769fa5a80245e486b05ef932518b444e7f9c55171fde66be05a`；同manifest179–184行Notebook SHA `f8134ba5634326b862de64cb803d64009a247a896889e277b55f965d2052d65b`。
- `research/manifests/datawhalechina--llm-algo-leetcode.json:987–992`：上述17单元Notebook SHA `8732e9e84e1bb257d5af1196090ad3a0678ac935992b3ce521f1ac80f4a233c8`。
- Qwen3 `7a2f61ffc7a20d47efcd2bf97f6f2bf52729042e`的`docs/source/quantization/awq.md`和`gptq.md`已有缓存，`research/manifests/QwenLM--Qwen3.json:492–505`分别记SHA `3e93f30bf6a06f277da17c7bd6e94a09ff64c97143bc551358d8ee500e94bb14`、`5d23419793ec9f6226ae39ff855594bbb8d2c20905d29106c53037b85e0811f1`。本次没找到对应补充已读记录，不把manifest中的缓存当已读，更不当原论文。只有未来采用Qwen工具路径时再读，不列为1307核心首批。

### 1307：最多三个首要问题

1. **离群发生在哪里，方法改变了什么？** 对齐LLM.int8与SmoothQuant中的激活/权重轴、混合精度分解与等价缩放；厘清离群特征比例不是权重比例，浮点变换等价不是量化后严格无误差。
2. **用什么输入、最小化什么误差？** 为GPTQ/AWQ分别写清实际重建/搜索目标、校准统计、分组与顺序，以及稳定性条件；不能把权重MSE、局部层输出误差和整个语言模型任务损失视为同一目标，也不能把RTN或浮点保护列冒充原方法。
3. **校准之后，怎样判断保留了能力、且真的省资源？** 校准集与评测分开，任务/长度/分布和取样条件明确；比较同基座、同协议与预算。保存格式、未量化模块、反量化与kernel布局决定执行成本，不能从位数或一问流畅直接推出压缩/速度/质量结论。

最小来源读取队列分三项，每次最多先接2篇核心论文，不同时扩库：

1. **第一批：LLM.int8 v2 + SmoothQuant v7。** 沿上表已核版本获取固定原件，全文读正文、所有附录、图/表及实验范围；本轮不是已读。优先解决问题1与1306的W/A对象衔接。只在教材实际引用某个操作实现时，再固定官方代码commit并读所采用完整函数，暂不扩bnb全部后端。
2. **第二批之一：GPTQ v2。** 全文含附录/图表；重点矩阵重建目标、二阶近似、顺序补偿、分块与数值条件。先核原算法，再决定是否需要一个完整必要函数的代码证据；不把缓存的AutoGPTQ整库或用户调用Notebook作为替代，不要求复现大模型量化。
3. **第二批之二：AWQ。** 先从官方作者原入口确定题名/版本/原件身份，再完整读正文、附录与图表；重点激活感知的权重缩放/搜索、分组影响、校准与报告指标。与GPTQ共用同一组讲解张量和比较条件，不再另开一套模型或多个随机fixture。

三项是四篇方法原论文的最小补齐安排，不是四种工具生态的全库审计。精读结果可能缩小教材采用范围；若源论文没有某项保证，就保留条件或未知，不能由二手教程补造结论。

## 本轮交接边界

已完成盘点与两章各3个首要问题。仅新增本文件，没有额外freeze，也没有改旧manifest的历史状态。QLoRA/NF4证据直接继承；前三篇方法当前只到旧摘要阅读，AWQ尚待确定一手版本，均不冒称新全文。

本轮仅文本检索、读取研究记录和JSON元数据；原件PDF/图、上游源码、模型、量化器、Lab53报告计算和验证器调用全部为0。源身份多数引用既有清单，未重跑冻结验证。后续先安排上述有限一手阅读，待结论明确后才决定INF-C唯一矩阵/校准fixture；此清单不启动实验、下载模型或实现工具。
