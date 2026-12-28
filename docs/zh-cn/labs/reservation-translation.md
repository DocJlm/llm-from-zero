---
{
  "id": "lab-reservation-translation",
  "title": "预约通知翻译：一个“不得”怎样穿过训练、融合与量化",
  "description": "原创双语通知实验：独立评分、SFT与蒸馏、四候选融合、真实量化打包、恢复队列和CPU至多GPU设计。",
  "kind": "lab",
  "part": "翻译与专用模型",
  "order": 170,
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "model-hunyuan-dense",
      "title": "混元稠密基座",
      "link": "/zh-cn/models/hunyuan-dense"
    },
    {
      "id": "course-small-sft-training",
      "title": "完成一次可恢复SFT",
      "link": "/zh-cn/course/10-finetuning/small-sft-training"
    }
  ],
  "related": [
    "model-hunyuan-mt",
    "paper-hunyuan-mt1",
    "paper-hy-mt15",
    "paper-hy-mt2",
    "model-hunyuan-dense",
    "course-small-sft-training",
    "course-inference-quantization-methods",
    "course-designing-task-evaluation",
    "resource-memory-ledger"
  ],
  "sources": [
    {
      "title": "Hunyuan-MT v2",
      "url": "https://arxiv.org/abs/2509.05209v2",
      "version": "固定报告版本，三阶段奖励及候选融合范围分列"
    },
    {
      "title": "HY-MT1.5 v1",
      "url": "https://arxiv.org/abs/2512.24092v1",
      "version": "固定报告版本，训练路径、反向KL与原表范围"
    },
    {
      "title": "Hy-MT2 v2",
      "url": "https://arxiv.org/abs/2605.22064v2",
      "version": "固定报告版本，语言组教师、两方向KL与量化"
    },
    {
      "title": "WMT25官方总结",
      "url": "https://aclanthology.org/2025.wmt-1.22/",
      "version": "采用官方自动榜、人评、方向和领先簇口径"
    },
    {
      "title": "Shy-hunyuan-MT比赛系统",
      "url": "https://aclanthology.org/2025.wmt-1.36/",
      "version": "比赛设置与公开技术报告分开"
    },
    {
      "title": "Hy-MT2固定源码",
      "url": "https://github.com/Tencent-Hunyuan/Hy-MT2/tree/ff1903ecaa724e10951a23c16817a2413c752b35",
      "version": "实际采用范围：评分、SFT目标mask、模板及配置；不称完整FCPT实现"
    }
  ],
  "code": "labs/156-reservation-translation/README.md",
  "hardware": "CPU短训练、独立评分、PTQ回读与恢复已核；完整CPU三seed与单/多GPU为实验设计",
  "goals": [
    "分别检查源意与输出合同",
    "区分前缀来源和KL方向",
    "真实打包低位权重并保留完整分母"
  ]
}
---

# 预约通知翻译：一个“不得”怎样穿过训练、融合与量化

通知要求会员在8小时内不要续期通行证。译文改成“可以续期”，语言流畅、数字没错、JSON也能打开，业务含义却已经反了。再把通行证编号写成另一个程序变量，网页甚至无法填入真实编号。

这个实验从这些具体错误出发，独立生成英语与中文通知，训练小型教师、学生和候选融合器，再把权重真的装进4位或8位字节。它用于学习和检查机制，不代表混元模型成绩。已有短训练模型的严格联合通过率均为0/16，尚未建立有用的翻译基线；运行成功与翻译成功分别记录。

## 1. 先决定什么才算译对

一条隐藏记录保存八项意思：主体、动作、允许或禁止、对象、条件、数量、单位、对象编号。例如“会员／续期／禁止／实体通行证／截止前且核验后／8／小时／{pass_id}”。英语和中文由分别编写的表达规则生成，输入只给原文、背景、术语及格式要求。

评分器不导入生成器，也不拿参考字符串做完全相等比较。它用独立的受限语法解析器，把译文还原成八项意思；另查术语、占位符与JSON结构。全部语义槽位正确且合同满足，才记联合通过。自由改写若超出语法，记为`unknown_grammar`，严格主指标不通过，但不据此断言自然语言事实一定错误。

<TranslationContractLab />

正式输入的身份是`(id, instruction_lang)`，不能把同一id的中文指令响应回填成英语指令响应。重复或陌生身份直接拒绝；没有响应、超时、长度耗尽仍占原分母。若以后加入外部裁判，裁判失败应保留未知，并报告固定分母上的上下界，不能默认通过。

规则参考与人工负对照先检验评分器：改否定、换主体、小时变天、漏条件、变量改名、空对象、合法JSON但值错等都必须被对应检查发现。5632条参考正对照、16类负对照和3072种槽位/表述往返已经检查；这些是规则对照结果，不是神经模型正确率。

想亲手改一条回答，可以先做[第七条通知的评分练习](#score-controls)。只需 Python 标准库。

## 2. 怎样避免只是记住模板和编号

先按“主体×动作×极性×对象×条件”组成的内容族划分，再生成不同数字、编号、表达和指令语言。它们改变表面文字，却不改变族身份。这样，同一族的改写不会一份进训练、另一份进测试。

| 划分 | 完整数据条数 | 短诊断条数 | 用途 |
| --- | ---: | ---: | --- |
| train | 4096 | 16 | 建词表和更新参数 |
| validation | 512 | 8 | 选择模型，不参与反向 |
| test | 512 | 8 | 保留组合的最终比较 |
| OOD | 512 | 8 | 新条件、新对象词及二者组合 |

每份包含普通文本、指定术语、占位符和JSON任务，覆盖英译中与中译英。完整OOD分三种外推；诊断8条仅覆盖新条件，不能代表全部OOD。完整训练词表在训练/验证/测试无未知片段，OOD有2004个未知输入片段、928个未知目标片段，因此词表外困难与组合困难必须分列。

输入文件`inputs.jsonl`没有真值。训练另有`targets.jsonl`，评分专用`truth.jsonl`与模型输入隔离。样本ID不进入提示词。16对数字或编号干预每对只改变一个槽位；旧译文回答新输入时，应只改错对应语义槽位，JSON的保留字段可能另触发结构错误。同源区间按内容族重采样，族数不足两个时不输出区间。

## 3. 同一个学生，分别练三种路径

学生是128维、2层编码器加2层解码器、4头、FFN512的Transformer；教师是256维、4+4层、8头、FFN1024。诊断词表下，分别有1,009,664和7,540,736个参数。源文编码器双向读输入，解码器只看已有前缀。三种学生从相同初始化出发。

| 模式 | 前缀来自哪里 | 学生学习目标 |
| --- | --- | --- |
| SFT | 原创参考译文 | 下一个参考token的交叉熵 |
| Doff | 冻结教师贪心生成 | 同前缀的KL(学生‖教师) |
| Don | 学生自己的采样 | 同前缀的KL(学生‖教师) |

前缀来源与KL方向是两层选择。Doff并不是把正向KL的名字换一下；这里Doff和Don都使用反向KL，只改变谁产生训练前缀。教师冻结，采样不留梯度，随后学生处理固定采样前缀才反向。PAD/BOS从蒸馏支持集排除并重新归一化，EOS保留；padding不计损失。

<TranslationKlLab />

本次教师和三种学生各做了连续12步与另一路5+7恢复。教师643个张量项、各学生343个张量项和非张量状态一致，后7步的采样/loss一致。它们的验证联合率仍0/8；教师未达到预注册90%门槛。`--diagnostic-teacher`只允许最多12步的机制检查，不能用它越过完整蒸馏的教师质量前提。

## 4. 分批、选点和恢复怎样不改变实验

一个小批有10个有效目标token，另一个有30个。先各自平均再平均会让第一批的token权重更大。这里累加loss之和，再除以整个更新的40个有效token；全padding、零目标或非有限loss直接拒绝。诊断使用CPU FP32、AdamW、峰值学习率0.0003、weight decay 0.01、梯度裁剪1，前2步warmup，余弦调度按总预算12步计算。

先跑到5步时，计划总步数仍必须写12；把第一段预算写成5会改变学习率轨迹。检查点保存模型、优化器、随机数、数据排列/游标、验证与最优状态及配置/源码/数据摘要。先原子保存检查点，再同步日志；恢复只接受一致日志或已提交前缀。改变预算、数据、运行时或源码时，不能冒充同一次实验继续跑。

选点只看验证：先联合率，再以验证loss打破平局。分块验证仍用全局有效token计算loss，生成结果保留全部输入。推理队列按批提交分片，游标只是缓存；完成后复开不加载模型或新增推理。模型、候选、输入、预算和源码被锁定；坏包、分片改动、重入会拒绝。

生成预算内没有EOS时，原文保留在`raw_response`，提交评分的`response`为空，并标`budget_exhausted`。不能从未完成字符串中恰好截一段好答案计分。这些规则使失败仍然可见，而不是只统计顺利跑完的例子。

## 5. 四份候选和一个融合器

四个冻结提供者按教师、SFT、Doff、Don排列，每个输入各生成一份，最多127个新token。F读取原文及四份原始候选，再用参考译文监督学习。它不会查测试真值挑最佳候选；固定位置仍可能提供来源线索，不能声称来源完全盲化。

候选会增大输入：本次神经候选最长531片段，人工扰动最长536，原192上限不足。F上限设为2048，词表仍只由原训练材料建立；共同初始化不变，增加237,568个位置参数，总计1,247,232。参数和输入成本都变了，不能把分数差完全归因于候选信息。

四种比较是单SFT、合同规则选择、F读神经候选、同一F读人工扰动候选，均为0/16。人工扰动尝试删否定40次均未匹配，改数字仅1/40次实际改变；其余加变量和解释各40次变化。名称叫“否定扰动”不等于真的覆盖否定错误，弱模型输出也会限制测试覆盖。

F的12步与5+7全状态一致，共342个张量项，验证0/8。成本必须计入四提供者和F的编码、解码及状态。当前解码会重复计算整个前缀，没有KV cache；只数最后输出token会漏算。复用候选时把归属成本与本次新增生成分开，不把缓存成本重复相加。

## 6. 权重怎样真的进入四个位

每个二维权重矩阵按行分组，每64个权重共享一个FP32尺度。int4使用−7到7，偏移8后得到1到15的码；0码保留。一个字节先放低四位，再放高四位。一维参数仍为FP32。尺度与保留参数采用小端格式，独立读取器检查长度、形状、填充和摘要后还原模型。

例如演示组`[-7,-1,0,1,7]`在尺度1、组宽8时，补零后编码为`[1,7,8,9,15,8,8,8]`，字节为`71 98 8F 88`。这用于手算格式；真实模型组宽64。保存四舍五入后的FP32数组没有完成低位打包。

<TranslationPackedLab />

固定训练前8条，裁剪候选1.0/0.99/0.95，按有效参考前缀的全词表logits均方差选择，不看测试答案。两个模型int4都选0.99、int8都选1.0，校准没有更新参数。

| 模型 | 权重码 | 尺度 | 保留FP32 | 元数据与ZIP头 | 总字节 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SFT int4 | 500480 | 62560 | 34816 | 35057 | 632913 |
| SFT int8 | 1000960 | 62560 | 34816 | 35060 | 1133396 |
| F int4 | 619264 | 77408 | 34816 | 35808 | 767296 |
| F int8 | 1238528 | 77408 | 34816 | 35812 | 1386564 |

原SFT/F的FP32状态纯张量为4,038,656/4,988,928字节。这里解码回FP32计算，因此只是存储与误差实验，没有原生低位加速。整进程峰值工作集约2.70亿到3.25亿字节，还含运行时、缓冲区和激活，不是显存或单纯权重大小；单次计时也未控制冷缓存和生成长度，不能给出速度排名。

相对各自FP32，SFT int4/int8原始输出有12/4条变化，F有11/3条变化，六条件严格联合率却均0/16。相同零分不证明无损。F的候选沿用FP32提供者，本次只量化F本身，也不能声称整条五模型流程都低比特化了。

## 7. 下载后按哪条路线运行

### 只用标准库，找出第七条到底错在哪里 {#score-controls}

下载[规则评分小包](/labs/156-reservation-translation/scorer-package-v2.zip)，单独解压。打开能看到 `controls.jsonl` 和 `score_cli.py` 的目录。这里有 8 道题和 7 条手写回答，另有 1 道故意留空。程序按输入题号和指令语言找回答。先猜一个数，如果 7 条回答里的通知文字全都译对，联合通过率最高能是多少？

~~~powershell
python -B -X utf8 audit_entry.py --inputs inputs.jsonl --truth truth.jsonl --responses controls.jsonl --out scored-controls
~~~

打开 `scored-controls/summary.json`。语义通过率是 0.875，联合通过率却是 0.75。再打开 `scored-controls/details.jsonl`，一行对应一道题。第 7 行有两个看似矛盾的字段，`semantic_pass` 为真，`constraint_pass` 为假。

在 `inputs.jsonl` 的第 7 行，源通知写的是 11 天，`qty` 也是 11。输出约定只允许翻译 `notice`。在 `controls.jsonl` 的第 7 行，译文保留了 11 天，供程序读取的 `qty` 却变成了 12。如果下一步据此安排提醒，用户看到的通知和系统采用的天数就对不上了。

把下面的程序保存为同目录的 `fix_quantity.py`。它只改那一个数，另写一份文件。外层的一行是一条回答记录，内层的 `response` 又是一段 JSON 文本，所以要读两次。

~~~python
import json
from pathlib import Path

lines = Path("controls.jsonl").read_text(encoding="utf-8").splitlines()
row = json.loads(lines[6])
answer = json.loads(row["response"])
if answer["qty"] != 12:
    raise ValueError("请先检查原包第七条回答")
answer["qty"] = 11
row["response"] = json.dumps(answer, ensure_ascii=False, separators=(",", ":"))
lines[6] = json.dumps(row, ensure_ascii=False)
with Path("fixed.jsonl").open("x", encoding="utf-8") as out:
    out.write("\n".join(lines) + "\n")
~~~

~~~powershell
python -B -X utf8 fix_quantity.py
python -B -X utf8 audit_entry.py --inputs inputs.jsonl --truth truth.jsonl --responses fixed.jsonl --out scored-fixed
~~~

<details class="check-question"><summary>只改一个数字，哪一项分数会提高？</summary>

在 `scored-fixed/summary.json` 中，语义通过率仍是 7/8。格式与字段约束的通过率、联合通过率都从 6/8 升到 7/8。第 8 题仍然缺答。两份文件都只有 7 条回答，分母都要用 8。这里八道题只来自一个语义组，也不能把它们当成八组独立观察来估计区间。

漏交不会缩小分母。如果反过来交了试卷以外的答案，会发生什么？试试[仓库路线的两份试卷](./warehouse-route#two-test-sets)。

</details>

### 只做量化推理，先停一批再继续 {#quantized-reader}

下载[独立 PTQ 推理包](/labs/156-reservation-translation/ptq-package-v1.zip)，另解压到空目录。两个小包都带有 `audit_entry.py` 和 `inputs.jsonl`，用途不同，别合并目录。现在所在的位置应当能看到 `fusion4.qpack` 和 `candidates.jsonl`。推理需要 PyTorch 和 NumPy。各包的 `README.md` 说明范围，`manifest.json` 记录成员校验值。

第一条命令只做一批。看 `my-queue/summary.json` 中的 `completed_rows` 和 `pending_rows`。输入有 16 条，默认一批做 4 条，应该还有 12 条等着处理。第二条命令去掉批数限制，继续写同一队列。

~~~powershell
python -B -X utf8 audit_entry.py --backend ptq-fusion --model fusion4.qpack --inputs inputs.jsonl --candidates candidates.jsonl --out my-queue --max-batches 1
python -B -X utf8 audit_entry.py --backend ptq-fusion --model fusion4.qpack --inputs inputs.jsonl --candidates candidates.jsonl --out my-queue
~~~

再执行一次第二条命令。按文件名顺序打开 `my-queue/invocations` 下的三份记录，`new_rows` 依次为 4、12、0。第三次的 `model_loaded` 为假。打开 `responses.jsonl` 可以查生成内容，这个推理包没有评分真值。

### 两份题表有多少道相同的题？ {#shared-questions}

评分包有 8 题，量化包有 16 题。两份 `inputs.jsonl` 的摘要不同，能把它们加起来算作 24 题吗？

把两个解压目录分别命名为 `scorer-package-v2` 和 `ptq-package-v1`，各自打开后能直接看到 `inputs.jsonl`。把下面的代码存为两个目录旁边的 `compare_inputs.py`，在这里运行 `python compare_inputs.py`。只需要 Python 标准库。

~~~python
import json
from pathlib import Path

def lines(folder):
    return (Path(folder) / "inputs.jsonl").read_bytes().splitlines()

small = lines("scorer-package-v2")
large = lines("ptq-package-v1")
print(len(small), len(large))
print(small == large[:len(small)])
print([json.loads(row) for row in small] ==
      [json.loads(row) for row in large[:len(small)]])
~~~

输出依次是 `8 16`、`False`、`True`。先按原始字节比，连第一行都不同。再把每行读成一条记录，冒号和逗号旁边多出的空格就不算字段内容了。**评分包的 8 道题恰好是量化包的前 8 道。** 两包合起来只见到 16 道不同的题。

第 7 题的 `qty` 错误来自手写对照，不能算在量化模型头上。评分包的 `truth.jsonl` 也只覆盖前 8 题，不能据此给另 8 题打分。两个目录里的 `audit_entry.py` 内容不同，各用各的。要给全部 16 条生成结果评分，接着用下面的完整包。[查看三个包各自带了什么](/zh-cn/resources/#pack-contents)

### 用完整代码包把推理与评分接起来 {#score-fusion}

下载[代码、数据与诊断结果包](/labs/156-reservation-translation/translation-source-v1.zip)，解压到第三个目录，从能看到 `RUNNING.md` 和 `runs` 的位置执行。这里有训练监督和评分真值。请把同目录下的 `BOOK-LICENSE.txt` 和 `THIRD_PARTY_NOTICES.md` 一起保留。旧包少了后一份文件时，可以[核对版本并补存说明](/zh-cn/resources/#lab-package-notices)。也可以只做这条路线。第一条命令用包内的手写对照，后面三条用量化模型、候选和配对的 16 题真值。

~~~powershell
python -B -X utf8 score_cli.py --inputs scorer-package-v2/inputs.jsonl --truth scorer-package-v2/truth.jsonl --responses scorer-package-v2/controls.jsonl --out scored-controls
python -B -X utf8 backend_queue_cli.py --backend ptq-fusion --model ptq-v1/fusion/int4/selected.qpack --inputs runs/fusion-eval-v1/inputs.jsonl --candidates runs/fusion-eval-v1/neural-candidates.jsonl --out runs/new-reader-F --max-batches 1
python -B -X utf8 backend_queue_cli.py --backend ptq-fusion --model ptq-v1/fusion/int4/selected.qpack --inputs runs/fusion-eval-v1/inputs.jsonl --candidates runs/fusion-eval-v1/neural-candidates.jsonl --out runs/new-reader-F
python -B -X utf8 backend_report_cli.py score --inputs runs/fusion-eval-v1/inputs.jsonl --truth runs/ptq-evaluation-v1/truth.jsonl --responses runs/new-reader-F/responses.jsonl --queue runs/new-reader-F --out runs/new-reader-F/report.json
~~~

对照 `runs/new-reader-F/summary.json` 和 `report.json`。队列完成了 16 条，为什么联合通过数为 0？其中 11 条耗尽生成预算，未形成可交付答案。另 5 条生成到结束符，但评分语法无法识别。16 条都留在分母中。这里能确认的是按这套规则没有一条通过，无法由此判定每句自然语言在语义上都错了。

训练完整计划放在 `plans/cpu-full-v1`、`plans/fusion-full-v2` 和 `plans/ptq-full-v1`。查看计划不会启动训练，执行需显式加 `--execute`。三种子完整 CPU 训练与 GPU 实验仍属设计。短运行只做了 12 步，不能据此填写完整计划的均值。

| 层级 | 设计预算与步骤 | 必须保留的证据 |
| --- | --- | --- |
| CPU诊断 | 教师/学生/F最长12步，连续与5+7；量化训练前8条 | 日志、恢复状态、固定分母、坏输入拒绝；不解释为能力收敛 |
| CPU完整 | teacher2000步，SFT/Doff/Don/F各1000；seed17/29/43，全局batch32；PTQ训练前64条 | 先检查教师验证门槛，再锁候选；有效token、验证选点、OOD分层、三seed失败记录 |
| 单GPU设计 | 先FP32同数据对照，再BF16；先短段数值检查，再完整预算 | 实际峰值显存、预热与固定生成长度的时延、非有限值和精度差 |
| 2/4卡DDP设计 | 固定全局batch，明确分片与梯度累积，测试身份不重复 | 全局有效token归一、rank0选点、所有rank恢复、通信和计算时间 |

多卡梯度有一个容易漏的倍数：若DDP默认把rank梯度取平均，各rank应以“本rank loss和×world size／全局有效token数”反向，才能得到全局token平均梯度；全局计数须跨所有累积小批一致。检查点保存rank随机数和采样位置，改变world size时显式拒绝或重新定义恢复。当前入口只实现CPU，GPU/DDP是具体扩展设计，不能用单进程模拟冒称多卡验证。

粗略内存规划中，FP32参数、梯度和Adam两份矩共约每参数16字节，学生约16.2MB、教师约120.7MB，尚未加激活、临时缓冲区和加载副本。先测峰值再定微批，默认不采购云GPU。资源预算还可对照[内存账本](/zh-cn/resources/memory-ledger)。

## 8. 阅读检查

<details class="check-question"><summary>1. JSON能打开，为什么仍可能不通过？</summary>句子可能改了否定或单位，或者不该翻译的数字类型变了。语义、变量与结构分别检查，最后按同一条输出取交集。</details>

<details class="check-question"><summary>2. 12步与5+7完全一致，证明了什么？</summary>证明指定运行时下恢复保留了所检查状态与后续计算，不证明已经学会翻译、收敛或跨设备逐位相同。</details>

<details class="check-question"><summary>3. on-policy一定使用反向KL吗？</summary>不一定。前者决定训练访问的前缀，后者决定在这些前缀上怎样比较分布；本实验的Don明确采用反向KL。</details>

<details class="check-question"><summary>4. 融合只生成最后一份译文，成本能只算它吗？</summary>不能。四个提供者的生成也参与了结果，必须计入；缓存归属成本和本次新增工作分开。</details>

<details class="check-question"><summary>5. 量化前后都是0/16，能叫无损吗？</summary>不能。没有有用的质量基线，而且原始输出已经变化。要同时看权重误差、logits、输出与独立语义/约束结果。</details>

<details class="check-question"><summary>6. 为什么缺两份seed不能给完整均值？</summary>只跑过seed17不能代表预注册的三seed实验。记录现有结果和缺失项，完整均值留空，不能把缺失当零分或直接缩小分母。</details>

继续阅读：[混元翻译专题](/zh-cn/models/hunyuan-mt)、[Hunyuan-MT带读](/zh-cn/papers/hunyuan-mt1)、[HY-MT1.5带读](/zh-cn/papers/hy-mt15)、[Hy-MT2带读](/zh-cn/papers/hy-mt2)与[预约通知实验](/zh-cn/labs/reservation-translation)。还可对照[可恢复SFT](/zh-cn/course/10-finetuning/small-sft-training)、[量化方法](/zh-cn/course/13-inference-deployment/quantization-methods)和[内存账本](/zh-cn/resources/memory-ledger)。
