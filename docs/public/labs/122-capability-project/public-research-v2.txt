# Lab122公开研究：训练、选模与确认怎样接起来

本实验比较固定基座、全量SFT与LoRA。先用新任务训练，再看开发题上的新任务表现、旧任务变化和证据不足判断，最后对预先选定的模型做一次确认测量。程序已经提供这条链路的入口；完整预训练模型的GPU研究仍是待执行实验设计，不能用下面的小模型检查替代它的结果。

模型、原始题目、tokenizer和标签边界见[前置说明](PUBLIC-FOUNDATIONS-v1.md)，已有原创小decoder的真实结果见[CPU说明](CPU-README-v1.md)。这里使用的另一套22720参数随机Qwen，只检查训练循环和恢复机制，二者也不能混作同一个实验。

## 一次研究需要哪些固定材料

`contract-v1.json`冻结题目、三seed、学习率候选、训练预算与选择次序；`public-contract-v1.json`说明实际软件实现；`public-pipeline-contract-v1.json`补充保存、验证与确认规则。新增入口均不下载权重，不调用远程模型。

| 材料 | 固定身份或要求 |
|---|---|
| 基座 | Qwen/Qwen3-0.6B，提交`c1899de289a04d12100db370d81485cdf75e47ca` |
| 权重 | 单文件model.safetensors，1503300328字节，SHA见public-source-lock-v1.json |
| 软件 | Torch2.9.1、Transformers4.57.3、tokenizers0.22.1；原创LoRA，无PEFT |
| 参数精度 | FP32参数及Adam状态，CUDA BF16 autocast，关闭TF32 |
| 准备数据 | 当前参考清单`d0c014a7bec1f7bc6cc8e24e660c0fb983f5ea7b8a478f155d5165ddfcac4f90` |
| 新任务 | 800训练、200开发、200确认；每个父组的关联题保持在同一分区 |
| 旧任务 | 开发80、确认80；原始320条旧训练题不进入公开适配 |

本地模型目录须有四份固定配置/tokenizer文件和上述权重。程序逐字节核SHA，使用`local_files_only=True`、`trust_remote_code=False`。作者只取得过四份小文件，尚未取得或加载1.5GB权重。发布者提供的文件身份与本地权重验证是两件事。

准备数据可以使用仓库内已有结果，也可以按前置说明重新准备。后一种情况须传入实际manifest的SHA：六份逐题JSONL必须与冻结参考完全相同，原数据身份、tokenizer资产和生产代码也必须一致。运行环境来源元数据允许反映实际CPU/CUDA构建差别，不能由此改变题目。训练入口会读所有文件字节核身份，但只解析训练和开发题；确认题在后面的冻结步骤之后才解析评分。

一次比较的所有run须使用同一代码、数据、world size、设备名称列表、软件版本与精度。训练身份记录Python、完整Torch版本、CUDA/cuDNN。恢复时这些字段全部一致；换GPU类型、进程数、依赖或源码应另立研究，不能接着原记录计算连续结果。选择阶段可以在CPU读取产物，确认阶段使用同版本、同设备类型的单GPU。

## 训练预算与多卡计算

全量学习率候选是`1e-5、5e-5`，LoRA是`1e-4、5e-4`。两方法各使用17081、17082、17083三个seed，共12个run。每个run走三遍800题，全局每次更新16题，共150次更新；完整矩阵计划1800次更新。每run会呈现2400条样例、26328个有效答案目标。这些是预算算式，不是已经完成的公开研究。

LoRA在每层q/k/v/o、gate/up/down七个矩阵上使用r8、alpha16、零B初始化，基座冻结，训练5046272个A/B参数。全量训练596049920个唯一参数，共享词嵌入只计一次。两方法使用同一组AdamW规则、常数学习率、全局梯度范数裁剪1.0，未做额外调参。

world size可为1、2、4、8，每rank的microbatch都是1，分别累积16、8、4、2题。所有rank从相同全局排列取交错分片。先all-reduce本次有效答案目标数N，再将每rank的损失总和乘world size/N；DDP自身平均梯度之后，得到全局目标均值。累积时`no_sync()`同时包住forward和backward，最后一题才同步。标签只覆盖答案和结束符，并且在模型外只shift一次。

每个rank保留完整模型及优化器；这是普通DDP，**没有分片优化器或分片参数**。增加卡数不会把全量Adam状态均分到几张卡上。rank0在第0、50、100、150步使用未包DDP的模型逐题验证，其余rank等待，再共同取得验证记录；不能让rank0单独调用DDP wrapper进行验证。

## 先确认资源，再显式启动

下表是FP32数组的下界，不是显存或耗时实测。P=596049920，A=5046272。

| 项目 | 全量 | LoRA |
|---|---:|---:|
| 常驻基座权重 | 4P≈2.38GB | 4P≈2.38GB |
| 新增适配器权重 | 无独立适配器 | 4A=20185088B≈20.19MB |
| 梯度与两份Adam矩 | 12P≈7.15GB | 12A≈60.56MB |
| 上述常驻数组合计 | 16P=9536798720B≈9.54GB | 4P+16A=2464940032B≈2.46GB |
| 每个正步检查点的权重及Adam矩 | 12P=7152599040B | 12A=60555264B |

适配器权重单列为4A，不能只加基座4P与梯度/Adam的12A；两者都用FP32参数，不另加一份FP32主副本。正步检查点不保存梯度，因此该行是12P或12A，不能直接当训练常驻数组总量。

设备还要容纳激活、词表logits、临时cast、通信bucket和分配器余量，不能用表中下界承诺“某容量必定能跑”。保存和恢复还会在CPU中创建模型及优化器状态副本，系统RAM也要留余量。

完整矩阵默认保留所有检查点，不自动删除旧点。六个全量run各保存三个正步，单是18份权重及Adam数组合计128746782720B，约128.75GB（119.9GiB）；还没算LoRA检查点、额外中断点、序列化开销和逐题日志。第0步全量检查点引用固定基座，不重复存完整权重。LoRA只保存A/B及必要状态，通过身份引用基座；它不是PEFT适配器包。

原始大权重建议放已有忽略目录`labs/data/downloads/`，研究运行放`labs/runs/`。不要把这些数GB产物放普通Git提交。可提交去除权重的研究报告、逐题记录、身份清单和资源日志；离线恢复仍需要原始检查点及固定基座。

以下从完整仓库根目录运行，`python`应指向自己已核对的CUDA环境。多GPU使用支持NCCL的Linux/CUDA环境；没有把Windows CPU或旧实验中失败的Gloo初始化视为本实验的多卡验证。依赖安装、GPU租用和模型下载均不由这些命令自动代办。

先运行一个已在冻结网格中的单GPU条件。输出目录必须不存在：

```powershell
python -B -X utf8 labs/122-capability-project/public_train_v1.py --model-dir labs/data/downloads/qwen3-0.6b-fixed --prepared labs/122-capability-project/results/public-foundations-v2/prepared --prepared-sha d0c014a7bec1f7bc6cc8e24e660c0fb983f5ea7b8a478f155d5165ddfcac4f90 --method full --learning-rate 1e-5 --seed 17081 --output labs/runs/capability-public/full-1e-5-17081
```

同一条件用四GPU启动时，命令改成下面这样；完整比较矩阵也都要使用world size4，不能与world size1的run混在同一选择文件中：

```bash
python -m torch.distributed.run --standalone --nproc_per_node=4 labs/122-capability-project/public_train_v1.py --model-dir labs/data/downloads/qwen3-0.6b-fixed --prepared labs/122-capability-project/results/public-foundations-v2/prepared --prepared-sha d0c014a7bec1f7bc6cc8e24e660c0fb983f5ea7b8a478f155d5165ddfcac4f90 --method full --learning-rate 1e-5 --seed 17081 --output labs/runs/capability-public-ddp4/full-1e-5-17081
```

其余11个条件按两方法、两学习率、三seed的笛卡尔积运行，保持相同启动方式。已有完整条件可复用，不必为了凑目录再训练一次。每个run独立，任一失败都不能被隐去或伪装成完整矩阵。

加载模型前先创建本次专属目录和`entry.json`，实际加载/搬移时长写入`entry-events.jsonl`。训练中保留每次更新、验证、保存的耗时，`run.json`给本进程实际更新/样例/目标次数、各rank CUDA峰值allocated/reserved、整体循环耗时和检查点字节数。加载阶段在循环耗时之外单独记录；第0步验证和保存计入整体循环，后续阶段另有事件。货币成本为null，需要执行者依据账单补充，不能从时长猜价格。

预检未通过时错误直接输出到stderr，尚不创建研究目录；调用者应保留该命令和stderr。模型加载或循环开始后的失败另写entry-failure/failure文件。多rank出现错误由torchrun终止同组其余进程；不要把超时或残留进程视为成功结束。

## 中断后从哪里继续

程序只在一次optimizer更新全部完成后保存。先写`.pt.part`，flush/fsync后改名为`.pt`，最后写`.identity.json`，记录字节数、SHA和步数。只出现`.part`、只有`.pt`而没有身份文件，或者与外部SHA不一致，都不能作为可恢复记录。

例如给某个新run加`--until 60`，它会保留0、50、60步。第60步不额外调用开发集，仍保存完整训练状态。再给新输出目录传入第60步文件及其实际SHA，恢复剩余90步：

```powershell
$resumeFile = 'labs/runs/capability-public-prefix/step-060.pt'
$resumeSha = (Get-FileHash -LiteralPath $resumeFile -Algorithm SHA256).Hash.ToLowerInvariant()
python -B -X utf8 labs/122-capability-project/public_train_v1.py --model-dir labs/data/downloads/qwen3-0.6b-fixed --prepared labs/122-capability-project/results/public-foundations-v2/prepared --prepared-sha d0c014a7bec1f7bc6cc8e24e660c0fb983f5ea7b8a478f155d5165ddfcac4f90 --method full --learning-rate 1e-5 --seed 17081 --resume $resumeFile --resume-sha $resumeSha --output labs/runs/capability-public-resumed
```

这里假定前缀确实使用同样的method/LR/seed、软件、设备和world size运行。多GPU恢复仍用同样的torchrun启动方式。不要把上面不同目录名当成已经存在的产物。

检查点包含共同model/Adam、全局排列及其独立generator、累计样例/目标、训练和验证历史、每rank的CPU与当前CUDA RNG。恢复核对参数顺序、形状、精度、有限值、Adam步数、验证时间线、排列游标和rank摘要。第0步也可恢复，已有的第0步验证不会重复追加。

连续与恢复运行的逻辑状态可以比较；文件路径、墙钟时间、来源路径及序列化文件SHA自然可能不同。身份中包含绝对产物路径，单独移动检查点后可用同名身份文件核其字节，但历史引用仍须能解析。本版没有自动重写整套研究目录路径的迁移工具。

## 先选共同条件，再打开确认结果

开发集每点测200新题和80旧题。每题保存完整生成ID、每步未过滤log概率、停止原因、原始字节、严格评分；同时单独记录正文与EOS的teacher-forced NLL。逐题生成最多64token、不使用cache、不屏蔽协议或未映射ID，只由im_end结束。输出不完整、编码或格式错误都保留，不作JSON修复。

选择器必须收到12个完整150步run，并要求0/50/100/150的验证与检查点齐全。它核文件身份，按原始ID重新解码判分、从逐题记录重算摘要，检查12份第0步是否对应同一基座结果。它不声称重新独立推理了一遍模型。

同一方法的每个学习率/步数先对三seed取平均。旧查找、旧复制相对基座的准确率下降都不超过0.05；新可回答题错误拒答率、新证据不足题无依据作答率都不超过0.05。先过这些门，再依次按新任务五情形宏平均准确率最高、正文NLL最低、步数最早、学习率最低选一个共同条件。不能给三个seed各挑自己的最好步。

将12个run路径放进PowerShell数组后执行：

```powershell
$runs = @(
  'labs/runs/capability-public/full-1e-5-17081',
  'labs/runs/capability-public/full-1e-5-17082',
  'labs/runs/capability-public/full-1e-5-17083',
  'labs/runs/capability-public/full-5e-5-17081',
  'labs/runs/capability-public/full-5e-5-17082',
  'labs/runs/capability-public/full-5e-5-17083',
  'labs/runs/capability-public/lora-1e-4-17081',
  'labs/runs/capability-public/lora-1e-4-17082',
  'labs/runs/capability-public/lora-1e-4-17083',
  'labs/runs/capability-public/lora-5e-4-17081',
  'labs/runs/capability-public/lora-5e-4-17082',
  'labs/runs/capability-public/lora-5e-4-17083'
)
python -B -X utf8 labs/122-capability-project/public_select_v1.py --runs @runs --tokenizer labs/data/downloads/qwen3-0.6b-fixed --output labs/runs/capability-public/selection.json
```

如使用恢复run，将对应数组项换成最终续跑目录；它的run.json会继续引用前缀产物。选模时要重新核检查点字节，大型研究会产生大量磁盘读取，不是只读几个摘要。

没有合格候选的方法不进入确认；保留其开发记录，不从确认题找新条件。如果选到第0步，它与基座合并评分一次，保留三seed别名，不宣称发生了适配增益。选择文件是后续测量的候选决定，不是部署批准。

确认使用单GPU，先提供选模文件的外部SHA：

```powershell
$selectionFile = 'labs/runs/capability-public/selection.json'
$selectionSha = (Get-FileHash -LiteralPath $selectionFile -Algorithm SHA256).Hash.ToLowerInvariant()
python -B -X utf8 labs/122-capability-project/public_confirm_v1.py --selection $selectionFile --selection-sha $selectionSha --model-dir labs/data/downloads/qwen3-0.6b-fixed --prepared labs/122-capability-project/results/public-foundations-v2/prepared --output labs/runs/capability-public-confirmation
```

确认程序复核开发报告身份、原选择算术和选中检查点的绑定。它将固定输入、基座和候选映射写入`binding-before-confirmation.json`，之后才解析确认题用于评分。基座一次、两个方法各三seed的正步候选至多六次，共至多七个模型；零步候选合并。程序不训练、不重选，保留所有输出。

旧题按同ID记录保留、丢失、新增正确、始终错误四格。基座一道都没答对时，“基座正确题保持率”为null；不能用0或100%掩盖分母为零。确认差异也只适用于这些规则题，不是通用语言能力、污染排除或有害请求安全结论。

## 当前检查能证明到哪里

随机模型fixture使用CPU、32条ASCII目标、三步预算，验证点只有七条机制样例和最多四个生成token。验证提示是合成标记，不承载完整语义题目，所以任何输出都不作为任务能力结果。它使用与公开入口相同的训练循环、保存恢复、逐题评估和LoRA实现。

连续3步与新进程1＋2步比较的目标包括权重、Adam、排列/RNG、计数、历史、验证摘要与下一批；另外检查缺rank、错误学习率、缺矩、错误形状、摘要不匹配、无身份文件、部分文件、外部SHA与被修改的选模绑定。合成的12格开发数字只检验选择算术。本地save_pretrained/from_pretrained检查使用随机小模型，不加载固定公开权重。

实际运行证据在`results/public-pipeline-checks-v1/`：12次更新、192次backward、192条样例呈现、5128目标、16份检查点、112份逐题验证、448次生成前向通过；两方法的11类逻辑字段、四个验证点和下一批相同。17个错误输入检查通过，已有输出目录和两个CPU公开入口也实际拒绝。

随后补充确认内部评分循环的耗时/资源/失败记录，将它抽成可复用函数。`results/public-confirmation-checks-v1/`用原有三个随机模型状态完成21题、84次生成前向、六组旧任务四格复算，基座别名没有重复推理；故意触发的加载失败单独留档，零次新优化。首轮源码快照仍保留，这次补充没有重跑或改写12次更新的训练矩阵。

以各目录的命令、audit及closure为准，失败尝试不删除。运行新训练循环检查应换新目录：

```powershell
python -B -X utf8 labs/122-capability-project/test_public_pipeline_v1.py --output labs/122-capability-project/results/my-public-pipeline-checks
```

这些有限检查不覆盖真实CUDA、BF16、NCCL通信、多rank故障退出、GPU恢复或完整预训练权重加载。原始CPU实验的148次更新和1120份生成也没有为本阶段重跑。完整公开研究的1800次更新仍未执行，不报告它的正确率、显存、吞吐或成本。
