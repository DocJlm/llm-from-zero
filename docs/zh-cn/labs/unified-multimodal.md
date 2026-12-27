---
id: lab-unified-multimodal
title: 让同一张小图接受四种任务
description: 从可重建的方块数据开始，比较共享与独立小模型，再设计固定Janus的理解生成实验、评价与多GPU恢复。
kind: lab
part: 多模态生成实验
order: 127
prerequisites:
  - id: course-unified-multimodal
    title: 理解和生成，究竟共享了什么
    link: /zh-cn/course/16-multimodal/unified-multimodal
  - id: course-python-install-environments
    title: 安装 Python、运行文件与隔离依赖
    link: /zh-cn/course/02-computer-python/python-install-environments
related:
  - course-latent-image-generation
  - lab-video-generation
  - resource-memory-ledger
hardware: 数据生成只需Python标准库；B可用CPU；C和多GPU部分提供固定版本与完整实验设计
code: labs/113-unified-multimodal/README.md
sourceChecked: 2026-10-19
sources:
  - title: PyTorch历史版本安装说明
    url: https://pytorch.org/get-started/previous-versions/
    version: 2026-10-19复核2.9.1的Windows/Linux CPU wheel源，固定历史版本而非最新版
  - title: 原版Janus源码
    url: https://github.com/deepseek-ai/Janus/tree/78aa8ad49dfb6f97470b230e0c4258a3454f65f7
    version: 采用19文件固定身份；完整模型环境与权重运行未验证
  - title: Janus-1.3B固定模型资产
    url: https://huggingface.co/deepseek-ai/Janus-1.3B/tree/2cf2f4092e27d56c18860bb21ff910fb54cd77cb
    version: pad修复后的7个非权重文件；权重只有服务端长度与SHA声明，未下载
---

# 让同一张小图接受四种任务

把一张红方块图交给模型，问颜色、要求重建、要求按描述画新图、要求只改变亮度。这四个任务可以共用一套参数，但它们需要的信息和正确性标准不同。本实验用可逐像素重建的小图，把这些差异与真实代码连起来。

| 层次 | 先要解决的问题 | 可以留下的结果 |
| --- | --- | --- |
| A：数据与机制 | 输入有没有泄漏答案，评价有没有漏掉失败 | 场景、请求、像素身份与规则控制 |
| B：原创小模型 | 共享骨干与输入信息缺失分别有什么影响 | 12个训练作业计划、检查点、采样与逐任务指标 |
| C：固定公开模型 | 同一权重的理解与生成入口怎样接入任务 | 原版Janus的1446条请求、原生图、文字与评分记录 |
| D：资源与恢复 | 增加设备时怎样保持同一比较问题 | 分工、分母、随机状态、失败与测量边界 |

最初的 B 检查只调用了 4 次优化器。后来在 CPU 上分别训练了 12 组原创小模型，共 24,000 步。两次新进程恢复另算 400 步。C 尚未加载预训练权重，多 GPU 部分仍为设计。规则绘制的标准图只用来检查评分器。

本页从仓库根目录执行命令，即当前目录能看到docs、labs与research。所有输出使用新目录，避免覆盖已有结果。完整规格、源码与原失败保存在[Lab113目录](https://github.com/DocJlm/llm-from-zero/tree/main/labs/113-unified-multimodal)；下面先解释各步的输入、输出和判断方法。

### 下载结果，先查一对亮暗图 {#unified-reader}

[下载四任务实测包](/labs/unified-results/unified-results.zip)。解压后打开含有 `labs`、`docs` 和 `research` 的目录。在这里打开终端，运行下面这条命令。只用 Python 3.10 或更新版本的标准库。

~~~powershell
python -B -X utf8 labs/113-unified-multimodal/check_outputs.py
~~~

找到 `shared-full-seed11` 一行。1800 是验证选定的步数，340 是 384 道问答中的正确数，96 是其中答对的亮度题数。末尾的三个 0 依次表示 96 张重建里完全一致的数量、96 张生成里符合条件的数量、96 张编辑里既改对亮度又守住背景的数量。

打开[亮暗图实测对照](/zh-cn/course/16-multimodal/unified-multimodal#unified-observed)，选“四任务共享”、原始亮度和种子 11。以下三次使用同一份权重。

| 推理时给了什么 | 问答答对数 | 这对红方块的两个回答 |
| --- | ---: | --- |
| 图片和问题 | 340 / 384 | 暗、亮 |
| 移除源图，保留问题 | 152 / 384 | 亮、亮 |
| 保留图片，移除问题词 | 64 / 384 | 格纹、红 |

最后一行看起来答非所问。模型还知道这是问答任务，可它已经不知道要回答哪种属性了。程序仍按原题评分。再试一下移除源图。问题留下了，每类问题下所有图片都提供相同的输入。颜色三选一、亮度二选一、位置四选一、花纹二选一，测试集里每类选项数量相同。固定回答一个该类选项就能答对 $32+48+24+48=152$ 道。这解释了为什么移除源图后，12 组的问答成绩恰好一样。

**图片的两种对照也能逐字节检查。** 文生图原本就没有源图，所以移除源图后，1,152 张生成图的浮点数都保持不变。重建和编辑靠任务标记区分，没有另外编码问题词。移除文字后，这两项共 2,304 张图的浮点数也都保持不变。改变了输入的那些对照要另看。像素发生变化，只说明输出有响应。

在完整条件下，12 组共输出 3,456 张图，重建、生成、编辑各 1,152 张。检出的前景最少分别有 28、32、23 个像素，没有一张满足 16 个的要求。另有 24 张图用于生成后追问，全部无法解析。96 条追问有模型回答，可核实的答案数为 0，所以“在可解析图片上答对的比例”没有定义。

如果想自己算一遍，打开包内的 `research/first-edition-review/part16-lab113/test/shared-full-seed11/full`。在 `predictions.jsonl` 里找到 `test/g/red/top_left/solid/11`。按 `raw_offset_bytes` 跳到 `raw.f32le` 中的对应位置，连续取 3,072 字节，按小端顺序还原为 768 个单精度数。检查程序先核对每张图的摘要，再按就近舍入、正中取偶和限制到 0 至 255 的顺序重建整数图，最后重跑评分。

**可选的模型重放**使用包内两份原创检查点。环境必须与保存记录的 Python 3.13.7、PyTorch 2.9.1+cpu 一致。只加载可信来源的检查点。

~~~powershell
python -B -X utf8 labs/113-unified-multimodal/replay_pair.py
~~~

这条命令重算共享主干、种子 11 的两种表示。每种表示跑三种推理条件，每次回答两道题并画三张图，总共重算 12 个答案和 18 张图。其余权重和 120 个验证点的完整输出保存在项目仓库。下文从数据构造讲起，使用完整仓库的目录。

## 1 先建立一份能重新生成的数据

下载[多模态实验的计划与定位包](/labs/multimodal-plan-inputs/multimodal-plan-inputs.zip)并解压，在能看到 `START.txt` 和 `labs` 的目录运行本节命令。包内有固定场景、数据检查、训练与评测计划，以及检查点选择程序。选择检查点还需生成十份验证结果；C 的模型运行还需按固定版本准备外部源码和权重。

这一条只使用Python标准库，不安装模型库、不下载权重：

~~~powershell
python -X utf8 labs/113-unified-multimodal/data_eval_v1.py build --output labs/113-unified-multimodal/results/my-data
~~~

打开输出目录的manifest.json，应看到576个场景和4032条任务请求。训练、验证、测试分别是384、96、96张图，对应2688、672、672条请求。scenes.jsonl记录场景属性，requests.jsonl记录任务；它们是逐行JSON记录，不是可以直接双击观看的PNG相册。

每张图是16×16 RGB，前景为4×4方块。12种背景各作为一个场景族，每族完整组合3种颜色、2种亮度、4个位置与2种花纹。前8族训练、后2族验证、最后2族测试；同一图的问答、重建与编辑关系跟随整个族划分。

input是模型允许读取的信息，target只供监督和评价。scene_id可用来加载图片，但不能把它的字符串拼进模型提示。否则，像red、bright这样的名字可能直接告诉模型答案。不同背景族不共享完全相同像素，不意味着这个人工任务已经考查了自然图像泛化。

仓库已有固定的results/data-v1。my-data用于你核对重建结果；B的配置仍明确读取results/data-v1，并核验其清单SHA。只生成一个新目录，不会自动把训练器切到那份数据。要研究另一份数据，应另立协议和配置，保留原版本。

## 2 为小模型准备独立CPU环境

B 运行器使用 PyTorch，C 计划器读写 PNG 还需要 NumPy 与 Pillow。下面以已安装 Python 3.12 的 Windows 为例，创建一个用来从头做自己实验的环境。若要读取上面下载包内的检查点，请使用包中记录的 Python 3.13.7 与 PyTorch 2.9.1+cpu。检查点读取器会严格比较版本，下面的 3.12 环境会被拒绝。

~~~powershell
py -3.12 -m venv .venv-unified
.venv-unified/Scripts/python.exe -m pip install numpy==1.26.4 pillow==12.0.0
.venv-unified/Scripts/python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.venv-unified/Scripts/python.exe -c "import torch, numpy, PIL; print(torch.__version__, numpy.__version__, PIL.__version__)"
~~~

每条命令直接使用环境里的解释器，不依赖是否激活了环境。PyTorch的CPU源来自[官方历史安装说明](https://pytorch.org/get-started/previous-versions/)；这里不需要torchvision或torchaudio。先修课说明了如何安装解释器和选择其他平台的环境。

把实际打印的Python和库版本写进自己的记录。不同环境不能凭版本看起来相近，就声称恢复轨迹逐位一致。后面的C完整模型另用历史候选环境，不能把它的旧依赖直接安装到这个B环境里。

想独立检查数据/评价器，可用新目录运行：

~~~powershell
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/probe_data_eval_v1.py --data labs/113-unified-multimodal/results/data-v1 --output labs/113-unified-multimodal/results/my-data-check
~~~

它核像素重建、划分关系、四任务评分、缺失/拒绝和归约，不训练模型。已有报告可直接阅读，不必每次打开教程都重复执行。看到oracle全部正确时，先确认它使用了已知标签和绘图规则；这证明评分控制能够通过，不证明网络学到了任务。

## 3 先固定比较，再启动B训练

B是两层、64维、4头的小Transformer。shared只有一份84759参数的核心；separate有四份、总339036参数，每次请求使用其中一份。比较的是每任务结构相同，不是总参数相同。

full保留图像输入；brightness_blind从前景像素计算统一缩放，去掉明暗区别。问答、重建和编辑目标仍要求区分原来的亮度。G没有源图，因此生成条件没有被这个输入变换删除。两种共享方式、两种表示、三个seed，共12个作业。

~~~powershell
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/b_job_plan_v1.py --output labs/113-unified-multimodal/results/my-b-plan
~~~

这条只写计划。完整作业各2000次更新，任务按Q/R/G/E轮流，每次global batch8、默认microbatch2。每任务得到500次更新、4000次样本呈现；有放回抽样不等完整epoch。下面以shared/full/seed11为例，执行后才会开始实际训练：

~~~powershell
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py train --sharing shared --representation full --seed 11 --updates 2000 --micro-batch 2 --output labs/113-unified-multimodal/results/my-b-shared-full11
~~~

先估计一小段实际更新和图像采样的耗时，再决定完整作业的运行安排。训练loss变小不能替代分任务评价。Q用11类答案交叉熵，R/G/E用图像噪声预测；这几项数值单位不同。

检查点同时记录参数、AdamW、下一更新号、随机状态、数据/源码/配置身份。恢复只允许同环境、设备和microbatch等profile。改变微批或表示应建立新实验分支；缺少SHA、SHA不符或身份不同的文件不能当成功恢复点。

## 4 用全部验证点选择，再打开测试集

每个完整作业每200步保存一次，200到2000共有十个验证点。对每个点运行默认32步、完整672条validation请求，保留Q/R/G/E各自分母：

~~~powershell
foreach ($unifiedStep in (1..10 | ForEach-Object { $_ * 200 })) {
  $unifiedCheckpoint = 'labs/113-unified-multimodal/results/my-b-shared-full11/step-{0:D6}.pt' -f $unifiedStep
  $unifiedValidation = 'labs/113-unified-multimodal/results/my-b-val{0}' -f $unifiedStep
  .venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint $unifiedCheckpoint --split validation --output $unifiedValidation
  if ($LASTEXITCODE -ne 0) { throw '验证调用失败，先保留并检查该目录' }
}
$unifiedValidationDirs = (1..10 | ForEach-Object { 'labs/113-unified-multimodal/results/my-b-val{0}' -f ($_ * 200) })
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/b_select_complete_v2.py --runs $unifiedValidationDirs --output labs/113-unified-multimodal/results/my-b-selection
~~~

正式入口 `b_select_complete_v2.py` 核对每个候选的检查点身份、672 条请求和评分，要求 96 张重建图都有可算的像素误差。它还会将实际步数与训练计划逐项比对。目录可以倒序传入；漏掉或重复任一步都会留下失败记录。

选择冻结后，才使用测试集：

~~~powershell
$unifiedSelected = (Get-Content -LiteralPath 'labs/113-unified-multimodal/results/my-b-selection/selection.json' -Encoding UTF8 | ConvertFrom-Json).chosen.checkpoint
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint $unifiedSelected --split test --output labs/113-unified-multimodal/results/my-b-test
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint $unifiedSelected --split test --condition-mode no_image --output labs/113-unified-multimodal/results/my-b-no-image
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py sample --checkpoint $unifiedSelected --split test --condition-mode no_text --output labs/113-unified-multimodal/results/my-b-no-text
~~~

no_image与no_text是选点后使用同一个检查点的条件对照，不再次用于挑检查点。失败与缺失都保留；少请求、两步采样的有限检查不能覆盖完整32步结果。12作业合计120个验证点，训练时间之外还要计算这些采样和评分的预算。

### 为什么选第 1,800 步 {#ten-validation-steps}

如果第 2,000 步重建图片的平均误差更小，应该把它留下吗？先看训练前定下的顺序。第一项比较问答 Q、条件生成 G 和编辑 E 中最低的成功率，第二项比较三项成功率的平均值。轮到第三项才用重建 R 的像素均方误差，越小越好。如果这些都一样，取较早的步数。

这里重新训练了共享骨干、保留亮度信息、种子 11 的模型，每 200 步保存一次。同一批验证题给十个检查点各做一次，每次有 384 道问答和各 96 道生成、编辑、重建题。下表取出其中三步。每步都有 96 张重建图可计算误差，生成和编辑则按是否完成指定任务计数。

| 更新步数 | Q 答对 | G 成功 | E 成功 | 三项最低成功率 | 三项平均成功率 | R 像素均方误差 |
| --- | --- | --- | --- | --- | --- | --- |
| 1,600 | 330/384 | 0/96 | 0/96 | 0 | 0.2865 | 6,603.65 |
| 1,800 | 346/384 | 0/96 | 0/96 | 0 | 0.3003 | 7,921.56 |
| 2,000 | 332/384 | 0/96 | 0/96 | 0 | 0.2882 | 6,297.81 |

十步中 G 和 E 的成功数一直为零。最低成功率分不出先后，第二项已经能区分第 1,800 和第 2,000 步。第 1,800 步的平均值是 $(346/384+0/96+0/96)/3$，它凭问答多答对的 14 题排在前面。选中的这个模型在验证集上仍没有完成任何一项图像生成或编辑任务。

打开[下载包查询](/zh-cn/resources/#check-lab-zip)，点「检查点包」。怎么会有 2,890 个 `.pt`？沿着第 1,800 步找一次。`observed/train/step-001800.pt` 保存训练状态。打开 `observed/val-1800/predictions.jsonl`，搜 `raw_file`，它指向这次验证保存的图像张量。每步有 96 份生成、96 份编辑、96 份重建输出，问答只记答案。十步合起来是 $10 + 10 \times (96 + 96 + 96) = 2890$ 份文件，供选择的训练进度仍只有十个。

下载[十个检查点与验证预测](/labs/checkpoint-selection/checkpoint-selection.zip)，解压后在能看到 `observed` 和 `labs` 的目录运行下面的命令。只用 Python 标准库就能从实际保存的 6,720 条预测重算整张表。想用正式选择器读取张量状态，可以按包内 `START.txt` 准备对应版本的 PyTorch。

~~~text
python -X utf8 labs/113-unified-multimodal/read_selection_curve.py
~~~

现在想象把第 600 步拿走，放进第二份第 800 步，桌上仍有十份结果。旧入口会照常选点。换一个例子，从原来的十份中只拿走第 1,800 步，旧入口便从余下九份里选第 2,000 步。新版会报告缺少或重复的步数，只在十个预定步数各出现一次时写出选择结果。可以在同一目录试下面的命令，观察漏交、重复和倒序提交三个例子。练习用的是构造的候选记录，上表来自实际模型预测。

~~~text
python -X utf8 labs/113-unified-multimodal/check_selection_schedule.py
~~~

## 5 评价实际图片与它后面的回答

Q检查枚举答案；R同时看覆盖与像素误差；G检查合法条件集合，不要求恰好等于唯一参考图；E既要把亮度改对，也要让原前景之外的RGB最大变化不超过2。改变评价阈值，应产生新的协议版本。

以下mixed命令先生成两张图，再对实际生成像素问颜色、亮度、位置和花纹：

~~~powershell
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/b_unified_experiment_v1.py mixed --checkpoint $unifiedSelected --output labs/113-unified-multimodal/results/my-b-mixed
~~~

读mixed.json时先看图像slot和文字ref是否对应，再看像素身份与解析真值。提示要求红色、实际画成蓝色时，视觉问答真值应来自蓝色图片；若图根本不能被方块检测器解析，就保留真值不可用，不能按提示补答案。

shared模式的G和Q使用同一核心，separate使用各自核心。两者目前都是程序明确安排的G→Q流程，不是模型自主选择图文顺序或沿同一KV交错解码。已保存的两步有限结果没有可解析的方块，不能拿它展示生成质量。

若接入别的模型适配器，单任务输出可交给data_eval_v1.py evaluate评分；必须使用唯一的原请求ID。重复、陌生、跨split的ID会被拒绝，缺失仍进入原计划分母。图片大小、整数范围和非有限值错误不会被自动修正成成功。

## 6 为C生成输入与1446条固定请求

C采用原版Janus-1.3B。Q经过理解视觉路径与语言头，G经过图码生成头与VQ解码器。codec_R只检查VQ编码解码，不经过语言骨干，因此不能叫统一模型的重建或编辑能力。

先用B环境生成计划与输入：

~~~powershell
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/c_plan_eval_v1.py plan --output labs/113-unified-multimodal/results/my-c-plan
~~~

inputs目录含98张384×384 PNG，由16×16图按24倍最近邻放大；inputs.json绑定放大前后像素与文件SHA。主矩阵包括1152条Q、192条G和96条codec_R，共1440条，另外6条预检来自验证族。

Q有full、no_image、swap_color三条件；换色后真值随实际图片更新，其他属性保持。G对24条件使用4个seed及CFG1/5，种子不依赖worker。计划状态not_started表示还没调用模型，不是“正在后台自动运行”。

G同时保留原生384图与缩到16的模板探针。一个原生瑕疵可能被缩图抹掉，因此几何、原生误差与缩图解析必须分栏。图片也要人工查看，不能把小方块探针叫通用画质裁判。

## 7 固定资产后，才进入C预检

源码固定78aa8ad49dfb6f97470b230e0c4258a3454f65f7，非权重资产固定2cf2f4092e27d56c18860bb21ff910fb54cd77cb。c-release-v1.json给出19个采用源文件、7个非权重文件和权重的身份。约4.18GB权重尚未由本实验取得；代码许可与模型许可分别保留。

决定实际运行C时，再准备独立的Python 3.10环境，并取得固定源码：

~~~powershell
py -3.10 -m venv .references/c-janus-venv
.references/c-janus-venv/Scripts/python.exe -m pip install -r labs/113-unified-multimodal/c-environment-candidate-v1.txt
git clone --no-checkout https://github.com/deepseek-ai/Janus.git .references/c-janus-source
git -C .references/c-janus-source checkout 78aa8ad49dfb6f97470b230e0c4258a3454f65f7
~~~

从上方“固定模型资产”来源进入指定修订，按原文件名取得README.md、config.json、preprocessor_config.json、processor_config.json、special_tokens_map.json、tokenizer_config.json、tokenizer.json和model.safetensors，放入.references/c-janus-model。前7个是非权重文件，最后一个才是约4.18GB权重；不要把后续main分支中的模板或预处理文件混进来。模型使用条件见源目录的LICENSE-MODEL，代码许可另看LICENSE-CODE。

依赖清单锁定直接依赖，不是全部传递依赖的环境锁。这是历史候选环境，尚无整模型验证；安装后还要记录完整依赖及实际wheel版本。更完整的输出和归档约定见[实验说明的C环境部分](https://github.com/DocJlm/llm-from-zero/blob/main/labs/113-unified-multimodal/README.md)。

下面假定准备好的目录分别是.references/c-janus-source、.references/c-janus-model和.references/c-janus-venv。正式运行器使用v2，旧v1缺失导入的失败与原报告保留：

~~~powershell
.references/c-janus-venv/Scripts/python.exe labs/113-unified-multimodal/c_runtime_v2.py audit --source-dir .references/c-janus-source --model-dir .references/c-janus-model --output labs/113-unified-multimodal/results/my-c-audit
.references/c-janus-venv/Scripts/python.exe labs/113-unified-multimodal/c_runtime_v2.py run --plan labs/113-unified-multimodal/results/my-c-plan --stage preflight --source-dir .references/c-janus-source --model-dir .references/c-janus-model --device cpu --dtype float32 --output labs/113-unified-multimodal/results/my-c-preflight
.venv-unified/Scripts/python.exe -X utf8 labs/113-unified-multimodal/c_plan_eval_v1.py evaluate --plan labs/113-unified-multimodal/results/my-c-plan --stage preflight --runs labs/113-unified-multimodal/results/my-c-preflight --output labs/113-unified-multimodal/results/my-c-preflight-metrics
~~~

按顺序逐条执行并检查返回状态；audit失败时先处理资产或环境，不继续主实验。运行器只读本地资产，不自动下载另一个模型。它检查缺失/多余加载键，明确使用eager注意力与device/dtype，保持原do_normalize=false配置。完整加载之后仍需检查文字、图像、原始浮点和请求记录，才按固定main清单运行。

每条请求单独记录失败；OOM会停止该worker，剩余请求保持未执行。重试使用新目录与明确job-id，汇总时每个ID只能有一条选定记录，旧尝试仍保存。当前只实现按请求重跑，没有图码中途KV恢复。替代模型对象的运行器检查不等真实Janus已经跑通。


继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。

## 8 选择设备时，保持同一份实验合同

| 运行方式 | 可以怎样分工 | 不能据此宣称什么 |
| --- | --- | --- |
| CPU | 数据、评分、机制与小模型；明确选择是否执行完整训练 | 有限检查通过不等完整训练质量 |
| 单GPU | 显式选设备/精度，先做预检与实际测量 | 不能从权重文件大小推出峰值显存 |
| 多GPU独立作业 | B不同训练job或C固定请求分片，各卡完整模型 | 复制不会减少单卡驻留权重 |
| 同一B作业数据并行 | 保持global batch8、任务循环、分母与随机流 | 当前B CLI没有现成DDP执行入口 |
| 模型切分或offload | 选定模型支持后另作实现与验证 | 几张卡的容量不能未经适配直接相加 |

C的rank/world-size按固定请求序号分给独立worker，各worker写新目录，种子不含rank。B的sample仍是整split入口，不能把C已有分片参数套过去。两类任务的状态和恢复单位也不同。

float32参数、完整梯度、Adam两份矩同时驻留时可按16P估算，但分任务更新可能让部分梯度为None，所以它不是每一步固定下界，也不是峰值。激活、缓存、临时量和分配器还需另计。资源文件的原措辞已用D_MEMORY_CLARIFICATION_V1.md明确修正，读者应一起阅读。

当前C记录逐请求时间和CUDA峰值字段，CPU RSS为空；设计中的加载、编码、骨干和解码分阶段测量，还需在实际运行时加测。没有测量的字段留空，不拿理论账本制造吞吐曲线。

保存完整计划、输入/源码/资产SHA、配置、检查点或图码状态、随机状态和失败位置，才能解释下一次差异。继续回到[课程中的四条路线与六道题](/zh-cn/course/16-multimodal/unified-multimodal)，把程序发生的具体问题对应到表示、监督、采样或评价这一层。


<div id="seed-vision-companion"></div>

## Seed视觉增量：帧预算、掩码与生成时间表

这份独立附件接[Seed视觉路线](/zh-cn/models/seed-vision)、[Seed1.5-VL带读](/zh-cn/papers/seed-vl)与[BAGEL带读](/zh-cn/papers/bagel)。先在网页操作帧预算/短事件和14位置可见关系，再下载[Seed视觉原创伴随包](/labs/seed-vision/seed-vision-v1.zip)，解压并在包目录运行：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

只需标准库。程序保存648组预算配置、4张掩码/784格、48组时间表/1908个时间点，并用独立枚举、图示矩阵和精确分数复核。输出目录必须新建；随包记录可用`python -B verify_saved.py reference-run`复核。修改结果后仅重算SHA也不应被接受。

其中81920预算和六档帧表示来自SeedVL报告；4-token开销、80毫秒事件、采样相位与从头截取是明确的教学假设。BAGEL时间表用有理数判断CFG边界，50点例与所读固定源码有限检查一致，其他浮点临界点不作逐位复现承诺。程序没有调用模型，这些计数不能写成模型正确率。

包内DESIGN.md给出三种后续研究：18个可控短视频训练作业（两种空间表示×三个采样率×三个seed）；264请求的可选BAGEL Q/G/E适配；同一全局分母下的2/4 GPU归约及完整状态恢复。它们目前是设计，没有新的训练曲线、公开模型质量或GPU成本。已有Lab113四任务与1446请求计划保持原状态。

固定BAGEL代码提交来自2026-05-04，论文是2025年版本；配置覆盖、预处理入口、CFG分支与检查点缺失状态要分别记录。附件是原创程序，不捆绑上游源码、PDF、权重或数据；来源和逐文件许可边界在SOURCES.md说明。


## Seed图像加速与奖励的补充

[Hyper-BAGEL带读](/zh-cn/papers/hyper-bagel)进一步区分逐token层聚合、少步ODE轨迹和干净图prefill；[RewardDance带读](/zh-cn/papers/rewarddance)解释参考图与判断概率。它们的[独立CPU附件](/labs/seed-image/seed-image-v1.zip)放在Lab151的seed-image-v1目录，包含原创有限反例与完整增量设计。原Lab113任务、训练与评分状态保持，不用这批算术结果替代模型质量。

## 同答对一百五十二题的是同一批图吗 {#same-tally}

回到[四任务包](#unified-reader)。“移除源图”时，十二个作业各答对 152 道。现在给每个作业一叠 96 张的卡，每张代表一幅原图。四道题都答对才留下那张卡。猜猜两个种子留下的卡有几张相同。

在解压后能看到 `research` 和 `labs` 的目录里新建 `compare_cards.py`，写入下面的代码。先用开头的 `check_outputs.py` 核过文件，再做这个比较。

~~~python
import json
from pathlib import Path
from collections import Counter

root = Path("research/first-edition-review/part16-lab113/test")

def keep(seed):
    path = root / f"shared-full-seed{seed}" / "no_image" / "metrics.json"
    rows = json.loads(path.read_bytes())["rows"]
    correct = {r["request_id"] for r in rows if r["task"] == "Q" and r["success"]}
    hits = Counter(q.split("/")[0] for q in correct)
    cards = {name for name, count in hits.items() if count == 4}
    print(seed, len(correct), sorted(cards))
    return correct, cards

a, first = keep(11)
b, second = keep(29)
print(len(a & b), len(a - b), len(b - a), len(first & second))
~~~

~~~powershell
python -B -X utf8 compare_cards.py
~~~

`&` 取两边都有的编号，`-` 留下只在左边的编号。前两个集合按题号，最后两个集合按图号。一张图的四问确实是四次请求。这里只借用[行程卡的计数方法](./factuality-units)把它们放在同一行。

<details class="check-question"><summary>两边各对 152 道，同时答对的有几道？</summary>

同时对 96 道，只有种子 11 对的有 56 道，只有种子 29 对的也有 56 道。余下 176 道两边都错。核对总数，96 加两次 56 再加 176 恰好是 384。

</details>

<details class="check-question"><summary>每边都留下两张卡，为什么没有一张重合？</summary>

在 `predictions.jsonl` 里看这两个作业。移除源图后，种子 11 总选红、亮、右下、纯色，种子 29 总选蓝、亮、左上、纯色。每个搭配在两个测试组中各出现一次。两套答案的搭配不同，四问全对的两对图就完全错开。

</details>

<details class="check-question"><summary>固定每种问题的回答后，恰好错一题的图有几张？</summary>

要恰好错一题，另外三项必须与答案相同。只让颜色不同有两种选法，只改明暗有一种，只改位置有三种，只改花纹有一种。每个搭配有两张图，合计 14 张。可以在函数里加 `print(Counter(hits.values()))`，查答对三题的项。零题答对的图片根本没进入 `hits`，算那一项要从 96 中扣除已出现的图数。

</details>
