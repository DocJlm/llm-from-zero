---
id: lab-capability-project
title: 比较一次能力适配，并保留旧题与原始失败
description: 从原创记录题、同一CPU基座和六个适配分支，走到恢复、严格评分、旧题四格和固定公开模型的单多GPU研究设计。
kind: lab
part: 独立研究实验
hardware: "CPU 基座与受限适配使用 PyTorch 和 NumPy，另含单卡与多卡设计"
order: 136
prerequisites:
  - id: course-capability-improvement-project
    title: 改进一种能力，同时检查付出了什么代价
    link: /zh-cn/course/17-independent-research/capability-improvement-project
  - id: course-small-sft-training
    title: 让小模型练习回答：完成一次可恢复的 SFT
    link: /zh-cn/course/10-finetuning/small-sft-training
related:
  - course-lora-low-rank-updates
  - course-checking-retained-abilities
  - course-chat-templates-labels
  - course-linking-results-runs-and-resources
  - model-qwen3
  - paper-qwen3
goals:
  - 从父组重建训练、开发与确认题并核严格参考答案
  - 从同一CPU基座比较全量与LoRA三seed的固定预算
  - 区分新阶段适配与完整状态恢复
  - 阅读全部原始错误和同题前后的保持四格
  - 在新目录完成有限解压检查，明确公开GPU研究尚未执行
code: labs/122-capability-project/README.md
sources:
  - title: 固定Qwen3-0.6B来源
    url: https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca
    version: 模型卡、配置、模板和tokenizer采用范围见课程；包不包含上游tokenizer或预训练权重
  - title: LoRA原始论文v2
    url: https://arxiv.org/abs/2106.09685v2
    version: 低秩增量原理；本实验使用原创实现，初始化和覆盖模块单独固定
  - title: PyTorch2.9.1 DDP
    url: https://github.com/pytorch/pytorch/blob/v2.9.1/torch/nn/parallel/distributed.py
    version: 既读梯度平均与no_sync范围；CPU算式检查不替代真实NCCL
---

<script setup>
import ProjectWalk from '../../.vitepress/theme/components/ProjectWalk.vue'
</script>

# 比较一次能力适配，并保留旧题与原始失败

本实验要求模型根据短记录求和：缺项和指定项冲突时说明不足，相同重复只算一份，无关冲突不影响答案。比较同一基座的全量SFT与LoRA，同时看旧查找和复制题，而不是只挑一条下降的loss曲线。

已有原创CPU结果中，七模型的新旧开发与确认题严格正确数全部为零。训练、恢复和评分的有限工程检查通过，但没有得到可用求和能力。公开Qwen轨道交付完整研究设计与入口，不默认下载大权重或租用GPU。

## 1 先读结果，再决定是否需要重做

下载[Lab122可运行练习包](/labs/122-capability-project/capability-project-v2.zip)，解压后保留根目录中的`labs`、`research`结构，先读`START.txt`。原decoder依赖位于`labs/121-small-lm-project/model_v1.py`，它是本项目原创源码的固定版本，不要只拷贝122目录。

包内包含原创数据、代码、小型CPU与随机Qwen检查点、原始错误、完整生成记录、公开模型来源锁和运行设计。**不包含上游tokenizer、预训练模型权重、虚拟环境或依赖**。历史日志中的制作端路径保留为原身份，不自动改写成你的解压目录；新运行应使用新目录。

也可单独下载[研究约定](/labs/122-capability-project/contract-v1.json)、[公开执行约定](/labs/122-capability-project/public-pipeline-contract-v1.json)、[综合报告](/labs/122-capability-project/project-report-v1.txt)、[公开运行说明](/labs/122-capability-project/public-research-v2.txt)和[校验值](/labs/122-capability-project/SHA256SUMS.txt)。这些小文件不能替代完整运行包。

数据制作只用 Python 标准库。CPU 推理和训练还要计算参数的字节摘要。第二版 ZIP 的 `START.txt` 只提到 Torch，运行时还需要 NumPy。后面的配对练习会逐字节核对第二版原包，请保留这个 ZIP。

下面用 64 位 Python 3.13 举例。请在独立环境内安装 PyTorch 和 NumPy。安装时需要联网。最后一行会做一次和实验相同的张量转数组操作，输出应含 `[0 1 2]`。

~~~powershell
python -m pip install numpy==2.3.5
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -c "import sys, torch, numpy; print(sys.version); print(torch.__version__, numpy.__version__); print(torch.arange(3).numpy())"
~~~

公开入口另固定Transformers4.57.3、tokenizers0.22.1及相应Torch2.9.1 CUDA构建。不要为阅读静态结果安装整套GPU环境，也不要把CPU与CUDA构建混成同一个恢复身份。

## 2 按父组重新生成题目

120个原创父组先分80/20/20，再派生五类求和题、两种旧任务和两种表达。公开新题800/200/200，旧探针320/80/80；CPU只取预定12/4/4父组。表达不同仍可能共享事实，不能逐行随机分区。

在解压根目录使用不存在的输出路径：

~~~powershell
python -X utf8 labs/122-capability-project/prepare_v1.py --output labs/122-capability-project/results/my-data
python -I -X utf8 labs/122-capability-project/audit_data_v1.py --prepared labs/122-capability-project/results/my-data --output labs/122-capability-project/results/my-data-audit.json
~~~

独立重建不导入生产task/prepare，从原父组重建分区、提示、参考答案及CPU计数。数据准备不运行模型，参考答案不是模型生成成绩。输出目录已存在、父组身份或参考答案类型不符时应保留错误，不覆盖原结果再继续。

## 3 在包外复查两份已有状态

若目的是确认解压后的源码、相对路径、检查点和生成器能连起来，不必重新训练148步或再生成全部1120份回答。下面只从既有base和lora-17081取相同的前8条旧训练题，各完整生成一次，与包内原ID、字节、停止状态和概率核对：

~~~powershell
python -X utf8 labs/122-capability-project/reader_check_v1.py --output labs/122-capability-project/results/my-reader-check
~~~

它实际做16次推理，零次优化，不是新的能力评测，也没有在确认集上挑选条件。推理成本仍有记录。检查失败时先看环境和错误字段；不能用删掉原始错误字节来取得通过。

报告里有些保持率写成 `null`。先查基座答对几道，再查有几道能保持。基座一道都没答对时，第二个数即使是零，也不能拿零去除以零。

### 重放时到底用了哪两个文件？ {#two-reader-states}

在这次输出的 `report.json` 里找到 `results` 下的 `base` 和 `lora-17081`。各有一个 `checkpoint_sha256`。回到包内 `labs/122-capability-project/results/cpu-stage-v1`，进入同名子目录，查看 `run.json` 中 `checkpoints` 的最后一项。把它的 `path` 接在这个子目录后，再核对那份文件的摘要。这样就能把 16 份回答追到具体的两个状态。

另一个目录 `public-pipeline-checks-v1` 用来测试公开训练流程。我们在两份解压副本里做了对照，第二份去掉了这个目录里的 17 个 `.pt` 文件和一批历史输出。两边仍分别完成 16 份重放，两个输出文件的内容逐字节一致。由此能确认上面这条命令没有依赖那 17 个文件。要复查公开流程本身，仍须保留相应的原件。[怎样读历史命令中的旧目录](/zh-cn/resources/#recorded-paths)

### 两份存档一模一样，为什么只有一份能交给加载器？ {#missing-marker}

假设训练进程刚把参数写好就断电了。磁盘上已经有 `.pt`，下次启动时，程序怎么知道写入是否完成？这个实验约定，写完存档后再写一张小小的收据，文件名以 `.identity.json` 结尾。

在主包解压后能看到 `labs` 的那一层，新建 `compare_files.py`，填入下面几行，运行 `python compare_files.py`。只用 Python 标准库，不需要安装训练环境。

~~~python
from pathlib import Path
from hashlib import sha256

folder = Path("labs/122-capability-project/results/public-pipeline-checks-v1")
a = folder / "full-continuous/step-003.pt"
b = folder / "unmarked.pt"
print("内容相同", a.read_bytes() == b.read_bytes())
for path in (a, b):
    data = path.read_bytes()
    marker = path.with_suffix(".identity.json")
    print(path.name, len(data), sha256(data).hexdigest()[:12], marker.is_file())
~~~

第一行输出 `内容相同 True`。接下来两行的长度都是 324093，摘要的前 12 位都是 `ef8672ab021b`。最后一列却是一个 `True`、一个 `False`。第一行比较了完整字节。这里缩短摘要只是为了方便阅读。

打开 `test_public_pipeline_v1.py`，搜 `unmarked.pt`。程序特意复制了第 3 步的存档，留下一个没有收据的例子。再看 `public_engine_v1.py` 的 `read_checkpoint`，它先打开同名收据，核对文件名、外部给出的完整摘要、长度和实际字节，才把文件交给加载器。加载后还会核对内部状态和步数。

**把原收据也复制过去，改名叫 `unmarked.identity.json`，能通过吗？** 打开原收据看 `file` 字段。里面写的是 `step-003.pt`，跟新文件名对不上。实际恢复时，回到保存完好的那一步，核对独立留存的摘要，别替半途留下的文件补签收据。[回到下载包查询](/zh-cn/resources/#count-files)

### 3.1 只读保存的答卷，换三种规则核对 {#pair-reader}

下载[配对练习补充包](/labs/answer-pairs/answer-pairs.zip)和[补充包校验值](/labs/answer-pairs/SHA256SUMS.txt)。把补充包解压到新目录，进入能看见 `START.txt`、`labs` 和 `research` 的那一层。先读 `labs/122-capability-project/PAIR_ANSWERS.md`，只查结果不需要装训练环境。

要从逐题记录重算，请把[第二版主包](/labs/122-capability-project/capability-project-v2.zip)的 **ZIP 文件本身** 放在这份 `START.txt` 旁边。已经解压过主包也没关系，找到下载时留下的 ZIP 即可。用 Python 标准库执行下面一行。

~~~powershell
python -B -X utf8 labs/122-capability-project/pair_answers.py capability-project-v2.zip
~~~

结果里的 `archive` 是程序实际读到的整个文件的摘要。当前下载的是**路径修订版**，摘要以 `c3c4fe4d2b9b` 开头。旧版以 `4eb6e72f5b55` 开头。两版的题目、回答和评分完全相同，修订版隐去了两份运行记录里的本机用户名，并更新了随包说明和清单。

已经有旧主包的读者可以沿用它。新版补充包里的程序会核对两版各自的完整摘要。若旧程序拒绝刚下载的主包，请重新下载上面的配对练习补充包。两份完整摘要都列在补充包的 `START.txt` 中。

默认比较基座与 LoRA-17081 在旧训练复制题上的作答。先在[课堂配对表](/zh-cn/course/17-independent-research/capability-improvement-project#answer-pairs)选一种规则，再对照同名结果中的 `before`、`after` 和 `retention`。

| 记录里的名字 | 一次算什么 | 基座答对 | 适配后答对 | 保持率 |
| --- | --- | ---: | ---: | ---: |
| `question` | 一种问法 | 2/24 | 2/24 | 1/2 |
| `at_least_one` | 一组里至少有一种答对 | 2/12 | 1/12 | 1/2 |
| `both` | 一组里两种都答对 | 0/12 | 1/12 | `null` |

在 `question` 的 `lost` 里找 `g000-copy-complete-a`，再在 `gained` 里找 `g011-copy-complete-a`。两个题号都以 a 结尾。看 `by_template` 里 a 和 b 各自的 `after`，两边同一份输出各出现了 12 次。这解释了为什么答对的总数相同，答对的题却变了。

### 3.2 哪个错误只看分数很难发现？

~~~powershell
python -B -X utf8 labs/122-capability-project/pair_answers.py capability-project-v2.zip --model lora-17082
python -B -X utf8 labs/122-capability-project/pair_answers.py capability-project-v2.zip --split validation
~~~

第一条只改模型。核对问法 b，输出的整数是 1110，格式完整但数值错了。第二条回到默认模型，换成旧开发题。在这里逐题和按组的保持率都无法计算。切换规则不会重新生成答案。

命令先检查主包摘要。若不匹配，请按[主包校验值](/labs/122-capability-project/SHA256SUMS.txt)检查文件名、版本和下载是否完整。自己解压后重新压缩，即便文件看起来一样，也可能得到不同的摘要。补充包用来核算已有作答，不能代替前面的模型推理检查。

## 4 自己训练时，从同一起点分叉

需要实际训练时，先建立新的CPU公共起点。它只用48条旧任务示范、64次更新，不能期待自动成为强模型。然后从该起点运行一个全量分支：

~~~powershell
python -X utf8 labs/122-capability-project/cpu_train_v1.py --prepared labs/122-capability-project/results/my-data --output labs/122-capability-project/results/my-base --method base --seed 1708001
$lab122Base = Get-Content -LiteralPath 'labs/122-capability-project/results/my-base/run.json' -Raw | ConvertFrom-Json
$lab122BaseSha = $lab122Base.checkpoints[-1].sha256
python -X utf8 labs/122-capability-project/cpu_train_v1.py --prepared labs/122-capability-project/results/my-data --output labs/122-capability-project/results/my-full-17081 --method full --seed 17081 --base labs/122-capability-project/results/my-base/step-064.pt --base-sha $lab122BaseSha
~~~

LoRA分支把method改为lora并更换输出目录；其余seed固定17082/17083。六分支各12步、batch8，full LR0.001、LoRA LR0.003，均从同一基座新建AdamW。CPU没有开发搜索，不能在本次确认结果上挑最好seed。

基座50144参数，LoRA额外4096参数。基座冻结仍需要向前面适配器传输入梯度；不应对整个网络套no_grad。原始代码中有限值、目标数、冻结与形状检查不是为了方便而可删除的装饰。

## 5 中断恢复和重新开始不是一回事

同一适配run要保存权重、Adam矩与步数、乱序排列和游标、随机状态、计数和历史。新建一个前5步分支后，再在新目录恢复到12步：

~~~powershell
python -X utf8 labs/122-capability-project/cpu_train_v1.py --prepared labs/122-capability-project/results/my-data --output labs/122-capability-project/results/my-prefix --method full --seed 17081 --base labs/122-capability-project/results/my-base/step-064.pt --base-sha $lab122BaseSha --until 5
$lab122Prefix = Get-Content -LiteralPath 'labs/122-capability-project/results/my-prefix/run.json' -Raw | ConvertFrom-Json
$lab122PrefixSha = $lab122Prefix.checkpoints[-1].sha256
python -X utf8 labs/122-capability-project/cpu_train_v1.py --prepared labs/122-capability-project/results/my-data --output labs/122-capability-project/results/my-resumed --method full --seed 17081 --base labs/122-capability-project/results/my-base/step-064.pt --base-sha $lab122BaseSha --resume labs/122-capability-project/results/my-prefix/step-005.pt --resume-sha $lab122PrefixSha
~~~

默认累计上限12，所以第二段新增7次更新。参考5/6/12步的完整状态和下一批相同；只读到相同权重不足以证明这点。CPU完整审计要求固定目录结构base、full-17081等以及prefix/resumed，具体组织见CPU-README，不要把任意分散目录直接传给它。

`cpu_generate_v1.py`的`--runs`也接收包含全部七模型的完整矩阵目录，按固定最终步全部评分。它不是单模型随意挑样例的接口。自己的试验先另立目录和完整矩阵，不直接重跑制作端research脚本覆盖参考目录。

## 6 公开研究先核身份，再决定运行资源

固定Qwen3-0.6B提交和四个小资产身份在source-lock中。完整tokenizer已用于1680题模板与标签核查，但未随包再分发；若要重新准备，先自行取得对应固定文件，使用PUBLIC-FOUNDATIONS说明的命令。预训练权重还需完整SHA校验，不从文件名推断正确版本。

PUBLIC-RESEARCH说明包含单GPU、torchrun、部分停止/恢复、12run选择和确认的完整命令。每run800新题三遍、全局16题一次更新、150次更新；全量两LR、LoRA两LR、各三seed，共1800计划更新。普通DDP world1/2/4/8每rank microbatch1，累积16/world次，并用全局有效目标分母修正DDP平均。

全量FP32状态数组下界约9.54GB，LoRA约2.46GB，均未计激活/临时量/通信与碎片，不是显存承诺。18份全量正步检查点仅权重和两Adam矩就约128.75GB，磁盘与RAM也要检查。OOM时保留失败；microbatch已为1，不能暗改长度、量化或数据仍沿用原研究身份。

真实CUDA/BF16/NCCL、完整预训练加载、多rank恢复和公开效果仍未执行。随机小Qwen的12次更新与21例确认内循环只提供有限机制证据，不得填进公开模型效果表。

## 7 冻结选择后，才做确认测量

开发阶段要求12个完整run，0/50/100/150记录齐全。每方法按三seed平均选一个共同LR与步数，先过旧探针下降和不足判断门槛，再按新题宏准确率、正文NLL、较早步和较小LR排序。没有合格候选就不为该方法评分确认题；零步候选与基座合并。

确认文件与外部SHA绑定候选、基座、代码、数据及全部开发试验。它允许确认结果否定开发判断，禁止看确认分数换模型。确认入口不提供逐模型自动续跑；中断后的原记录保留，若重做则在新目录使用相同绑定并计入额外资源。

交付时保留新旧任务分项、七类原始错误、全部seed、同题四格、无法定义的保持率、总搜索成本与失败。当前CPU结果只能支持“有限工程链路与负结果可复查”，不能支持可用求和、通用能力保持或安全性。自己的新预算、回放或奖励条件应另立协议，让下一次比较仍能回答一个具体问题。

## 8 两道题的交集在哪里 {#copy-overlap}

有人报告，适配前后都是 24 题里答对 2 题。你把答对的编号写在两张纸上，将相同的编号叠起来，真正重合的只有一个。

这里读的是旧训练集里的复制题。每件事实用 a、b 两种问法各问一次。原模型答对 g000 的 a 和 g011 的 b。适配后的 `lora-17081` 答对 g011 的 a 和 b。你可以先选 g000，再选 g011，核对每个位置。下半部分始终统计整批，换第一项只改变上方举例。

<ProjectWalk mode="groups" />

题目分别计分，有 1 道保留、1 道失去、1 道新增。把同一件事实的两种问法放回一组，结果就变了。如果只需要一种问法成功，原来涉及两件事实的正确回答集中到了一件。如果要求两种问法都答对，原先没有符合的事实，后来有了 g011。

这三条观察都来自同样的 24 道题。报告里得写清你检查的是原题保持、能否找到一种有效问法，还是两种问法都能答对。这里用的是见过的训练材料，不能拿它说明新事实上的表现。

下载[综合项目复算包](/labs/project-walk/project-walk.zip)，解压后在能看到 `labs` 的目录运行。只需 Python 3.12 或更新版本，重判存档后从逐题记录恢复两种问法的结果。

~~~powershell
python -B -X utf8 labs/124-research-reporting/project-walk/walk.py --part groups
~~~

<details class="check-question"><summary>只看问法 a，两边各对一题，原来那题还对吗？</summary>

原先对的是 g000，适配后换成了 g011。只看 a，原题保留 0/1。再把 b 放回来，g011 的 b 提供了那个一直答对的位置。

</details>

<details class="check-question"><summary>同一答案的两种问法都要对，保持率为什么空着？</summary>

原来没有一个事实的两种问法都对，分母是 0。后来 g011 两种都对，这算新增一件。不能把没法定义的保持率写成 0%。

</details>

<details class="check-question"><summary>两种问法至少一种对，适配后新增了哪件事实？</summary>

没有新增。原来 g000 和 g011 各占一件，后来 g011 的两个正确答案仍只算一件。g000 从名单里消失了。

</details>
