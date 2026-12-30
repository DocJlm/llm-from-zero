---
id: navigation-resources
title: 实验资源与核算
description: 按任务、精度、上下文和训练方式理解内存与计算需求。
kind: navigation
order: 5
outline: false
---

<script setup>
import { withBase } from 'vitepress'
import LabDownloadCheck from '../../.vitepress/theme/components/LabDownloadCheck.vue'
const builtSite = import.meta.env.PROD
</script>

# 实验资源与核算

“这个模型需要多少显存”没有一个脱离条件的答案。加载权重、生成文本、全参数训练和 LoRA 微调，保存的东西各不相同；上下文长度与批量大小也会改变占用。

先写清要做的任务，再算账。估算中的每一项都应说明模型结构、精度和配置；算出的参数存储量，还不是程序运行时的全部峰值。资源指南会把这些条件拆开，让你知道哪些数字可以推算，哪些需要实际测量。

<ContentDirectory kind="resource" />

## 下载的实验包和书里的是同一份吗？ {#check-lab-zip}

只做入门练习，可以取[前四个实验的小包](/labs/first-four-labs/first-four-labs.zip)。想用 Git 对照自己的修改，可以跟着[第 208 课按需取两个实验](../course/02-computer-python/git-and-reading-projects#selected-labs)。两种方法都不需要先下载整本书的制作记录。

下载链接旁有两个数。**ZIP** 是下载文件的大小，**解压** 是把它解开一层后，里面各个文件的长度之和。这里用十进制单位，1 KB 是 1,000 字节，1 MB 是 1,000,000 字节。

比如上面的入门包，下载后有 32,145 字节。解压得到的文件合计 81,372 字节。两份都留着就合计 113,517 字节。实际占用还会受文件系统影响，另解开内层压缩包、安装依赖或下载模型都要再留空间。

<details class="check-question">
<summary>803.8&nbsp;KB 和 785&nbsp;KiB，哪一个对？</summary>

拿[工序卡实验](../labs/operation-order#下载后复算)的 ZIP 试一下。文件有 803,812 字节。网页用 1,000 作除数，得到 803.812&nbsp;KB。若用 1,024 作除数，就得到约 784.97&nbsp;KiB。显示的数字不同，字节数可以相同。

先看属性里以字节为单位的大小，再用下面的工具核对摘要。只看文件名或四舍五入后的大小，区分不了两份长度相同的文件。

</details>

在[取件卡实验](/zh-cn/labs/answer-windows)点下载，电脑里会多一个 `answer-windows.zip`。有些较大的实验包从 GitHub 附件下载。无论下载窗口从哪里打开，都可以核对手里的文件。

选中刚下载的 ZIP，或粘贴你已经算好的 SHA-256。下面的工具只读文件字节，不解压、不运行。它也能认出书里附带的 wheel 安装文件和[网页素材](#material-evidence)。结果说明这份文件与清单中的哪一份相同，不能凭它推断文件的来源或使用许可。

<LabDownloadCheck />

也可以自己算一遍，再对照工具给出的结果。

1. 打开[实验 ZIP 的 SHA-256 校验总表](/labs/archive-checksums.txt)，在浏览器里按 Ctrl+F（Mac 用 Command+F，手机可在浏览器菜单中选“在页面中查找”）找 `answer-windows.zip`。这一行左边的 64 个字符是书里那一份文件的摘要，右边是它的路径。
2. 打开下载文件所在的文件夹，在这里打开终端。保留 ZIP 原样，按自己的系统执行下面的一条命令。换另一个实验时，把文件名换成你下载的那个。

   ~~~powershell
   # Windows PowerShell
   Get-FileHash -Algorithm SHA256 -LiteralPath ./answer-windows.zip
   ~~~

   ~~~bash
   # Linux
   sha256sum ./answer-windows.zip
   # macOS
   shasum -a 256 ./answer-windows.zip
   ~~~

3. 把算出的 64 个字符与表中该行逐位比较，字母大小写都可以。改文件名不会改变摘要，重新打包却可能改变摘要。若有一位不同，先检查所选文件和版本，再从对应实验页重下原包。核对成功后再解压，按包内说明运行。

### 文件名不同，为什么内容一样？ {#material-evidence}

不下载也能试。选上面工具里的“表格图”，看看一份图能查到几个位置。再把[文档课的第一页](/images/resolution/P1.png)和[证据笔记的第一页](/labs/114-evidence/page-01.png)分别保存。一个叫 `P1.png`，另一个叫 `page-01.png`。看图时，先找到 A2 行。左边的数是 43，右边是 28。两张图都这样，能确定整个文件相同吗？

把其中一张放进[上面的核对工具](#check-lab-zip)。按**文件内容**查，会同时找到这两个位置。两节课用的是同一张练习表。[文档课](../course/16-multimodal/image-resolution-and-documents)让你检查数字读到了哪一格，[证据笔记](../labs/multimodal-evidence-assistant)让你把判断追溯到相应图页。若清点独立图片，这两份只能算一张。若查读者能从几处拿到它，就要保留两个位置。

<details class="check-question">
<summary>两份声音的摘要相同，能推回原来的频率吗？</summary>

[3 kHz 对照](/labs/104-audio/alias_3k_8k.wav)和[5 kHz 对照](/labs/104-audio/alias_5k_8k.wav)采用同样的初相位和振幅，每秒都取 8,000 个点。在这些取样时刻，两个信号的值相同。保存的两份 WAV 逐字节一致。把文件改个名字再查，仍会得到两个位置。

只给出文件，无法断定该选哪个起点。要回答这个问题，还得看[采样时的设定](../course/16-multimodal/audio-inputs)。这个例子直接比较文件就能验证，无需播放。

</details>

这个工具收录网页单独提供的 PNG、SVG、WAV、MP4，以及两类实验数组 RGB 和 F32。它也列出哪些现用 ZIP 在第一层包含与所选素材相同的文件。内层压缩包、转码后的声音和重新导出的图片可能查不到。即使两个文件肉眼看起来一样，也不要据此把它们算作同一份原件。

**查到文件后，再看它是哪类材料。** 朗读选段可对照 [LibriSpeech 署名与转换记录](/labs/clock-asr-samples/CREDITS.txt)和[随附许可说明](/labs/clock-asr-samples/SOURCE-LICENSE.txt)。Lab106 保留[声线与生成说明](/labs/generated-speech/CREDITS.txt)，不附合成录音。要查本地生成的 WAV 或旧 FLAC 对应哪几次请求，请用[语音课的文件核对工具](/zh-cn/course/16-multimodal/speech-generation-dialogue#wave-requests)。

<details class="check-question">
<summary>提示音能查到，为什么在实验包里找不到 WAV？</summary>

先打开[单声道提示音的来源说明](/labs/chime-blocks/chime-blocks-origin.txt)，复制第一个文件名下面一整行 64 个字符。回到[核对工具](#check-lab-zip)，选“粘贴摘要”。再拿[双声道提示音的来源说明](/labs/study-controls/study-controls-origin.txt)里 `B.wav` 的摘要做一次。两次都能匹配网页素材，哪一次还会列出含有同一份文件的 ZIP？

[单声道实验](/zh-cn/labs/chime-blocks)把制作提示音的程序和检查记录放进 `chime-blocks.zip`，声音文件单独放在网页上。想核对输入时，打开包里的 `processor-results.json`，在 `wav_sha256` 里找这串摘要。第一声低铃既能单独提交，也能和高铃分成两个附件提交，所以同一段声音会在两个例子里出现。

[双声道实验](/zh-cn/models/gpt4-to-omni)则把三份 WAV 一起放进 `study-controls.zip`。解压后从 `study-controls` 进入 `docs/public/labs/study-controls`，里面的 `B.wav` 与网页文件逐字节相同。核对工具查的是包里的文件内容。把摘要写在记录里，并不会把声音文件也装进去。

</details>

### 图上三个 0.398，能用来核对同一份文件吗？ {#plot-labels}

点[核对工具](#check-lab-zip)里的“分组检索图”。工具会显示图的说明、对应实验和含有相同 SVG 的下载包。另存[矢量图](/labs/133-index-pool/gate-results.svg)，用浏览器单独打开，可以选择图里的标签。换成[同一实验的 PNG](/labs/133-index-pool/gate-results.png)再核对，三根柱子仍然写着 0.398，文件摘要却不同。

还可以反过来问，看到相同的 0.398，就能断定每次查询找回的成员相同吗？到[逐次对照](/zh-cn/labs/index-pool#same-recall)看序列 354。位置 57 和 10 换了，分数没变。查文件时要比较字节，查实验结论时要看这个数是怎样合起来的。

若手头只有一张训练图，可以试试“训练损失图”。图上 0.190 对应第 200 步的训练集，5.027 对应第 60 步的验证集。把它们直接相减，既换了划分又换了检查点。[同一步的验证记录](/zh-cn/course/07-first-training/reading-training-results)可以帮你把比较条件对齐。

### 查不到相同的 PNG，还能找到原始数据吗？ {#preview-arrays}

在[核对工具](#check-lab-zip)选“采样四连图”。点第三格的 514，先读浮点输出一栏，再读 PNG 像素一栏。为什么最接近的绿色圆形从右上角换到了右下角？打开[取整前后的两次评分](/zh-cn/course/16-multimodal/latent-image-generation#pixel-rounding)，可以复算这一步。

选自己保存的条图时，浏览器直接显示你选的 PNG。只粘贴摘要也可以逐槽查分。查询时不会向网站索取对应的图片。内置示例的图片随核对工具一起载入。点击下载链接才会另取文件。

试着展开“在实验包里找第 514 槽”。两份 ZIP 都存了同一作业的数值数组，网页把其中四张横着拼在一起才得到这份 PNG。在包内直接找一模一样的 PNG 可能一张也找不到。**找到原始数值和找到相同文件，是两种核对办法。** 参考[条图和对照图的制作说明](/labs/conditional-ddim/CREDITS.txt)。

再选“扩散末图”。这一次同一文件能找到两个位置，一个记录最后一次干净图预测，另一个记录最终结果。它们共用一份像素，数组名不同。要从中间继续计算，请按[时间与步骤的对应关系](/zh-cn/course/16-multimodal/image-diffusion#which-state)选择。[模型来源和图像变换](/labs/cifar-chains/CREDITS.txt)

### 文件名一样，为什么摘要不同？ {#lab-package-revisions}

两位同学各有一份 `capability-project-v2.zip`。一个人的摘要以 `4eb6e72f` 开头，另一个人以 `c3c4fe4d` 开头。先打开[实验包版本对照表](/notices/reader-versions.txt)，搜索文件名，分别对齐完整的 64 个字符。前者是第二版原包，后者是路径修订版。只看开头几个字符还不足以确认文件。

修订版把两份运行记录里的本机用户名改成下划线，题目、权重、作答和评分保持原样。改动哪怕只在日志里，整份 ZIP 的摘要也会变。用[第 1708 节的配对程序](/zh-cn/labs/capability-project)重算时，两份主包都可以用，请选新版补充包里的程序。

再看第十五编的两个同名旧包。`application-retrieval.zip` 在路径修订后又更新了[引文次数的检查](/zh-cn/course/15-applications/retrieval-grounded-answers)。遇到 `1.99999999999999999`，旧程序可能把它当成第 2 处。`assistant-workbook.zip` 有两种旧版。更早的一版只有五份 Lab95 复评样例。后来的一版已补齐样例，安装文件旁还没有单独的浏览器代码许可。要跑[三种权限设置的完整对照](/zh-cn/course/15-applications/untrusted-data-and-permissions#permission-replay)，请核对现用包。

另有一种情况。你只下载了[逐题查段练习](/zh-cn/labs/assistant-research)，却在里面看到另一份 ZIP 的摘要。那是制作练习时取材的主包。核对自己的下载时，用校验总表里 `paragraph-coverage.zip` 那一行即可。

### 报告里的目录和我的不同，怎么办？ {#recorded-paths}

你把实验解压到了自己的“练习”文件夹。打开一份 `generate-spec.json`，里面却是另一台电脑上的盘符，连 Python 的位置也对不上。先不要逐个改文件。**先看是谁在什么时候写下这条路径，再找这次运行会读的入口。**

拿 [Lab149 的训练与生成](/zh-cn/labs/index-reuse#fresh-config)试一遍。打开 `149-index-reuse/isolation-v1/generate-spec.json`，找 `data` 和 `script`。它们记录的是当时那次检查给子进程的指令。今天要重做，进入解压出的 `149-index-reuse`，按实验页准备环境，再从 `verify-workflow.py` 启动。程序把这次的位置写到新输出下的 `isolation/generate-spec.json`。两个文件同名，分别属于两次运行。

| 在哪儿看到路径 | 先查什么 | 这次应该怎么做 |
| --- | --- | --- |
| 运行记录里的 `argv`、`cwd`、`command` | 当时从哪儿启动、传了什么参数 | 对照实验页的入口，在当前环境选解释器和新输出目录。 |
| 测试结果里的 `error`、`traceback`、`retained_scratch` | 那个测试本来就要失败吗？ | 先核对预期，再看这次产生的日志。不要照建当时的临时目录。 |
| 来源记录里的 `path` 或 `_name_or_path` | 指的是包内文件，还是另行取得的代码、模型？ | 先核文件名、版本与摘要。需要另取的材料按实验页的来源和使用条件准备。 |
| 工作库或检查点里的绑定 | 哪个输入、模型或运行身份和它配套？ | 保留原件。按实验页区分重新开始、只读复查和从同一轮断点继续。 |

再做一个判断。你在 [Lab153 的读文件检查](/zh-cn/labs/beat-preservation)里看到 `worlds.jsonl` 的路径，前面写着 `blocked read`。这能证明训练已经读了答案吗？

<details class="check-question">
<summary>核对这条记录的方向</summary>

这是一条拒绝读取的测试记录。看见路径只能说明检查触及了这个位置。要判断实际读到什么，还要看允许读取的清单、成功打开的记录和检查覆盖的阶段。可以分别对照 [Lab144 的读取边界](/zh-cn/labs/proof-population)与 [Lab149 的实跑检查](/zh-cn/labs/index-reuse#fresh-config)。

</details>

[Lab122 的两个 CPU 状态](/zh-cn/labs/capability-project#two-reader-states)用旧训练题重放回答，[Lab123 的新工作库](/zh-cn/labs/assistant-research#two-workspaces)用两次独立进程检查同一条记录。前者要找包里保存的状态，后者要创建新的保存位置。改动 ZIP 中的旧路径会改变文件摘要，也可能破坏实验内部的引用。若按说明启动后仍缺文件，先记录执行目录、入口、报错中的文件名和下载版本，再检查解压层级。

### 实验包的来源与许可在哪里？ {#lab-package-notices}

假设你只拿到一份 `shop-count-v1.zip`。先用上面的方法核对摘要，再打开[实验包来源与许可查找表](/notices/experiment-packages.txt)，查这个文件名。表里列出的 `LICENSE.md` 就在解压后的顶层。它说明哪些原创材料采用 MIT 许可。换成 `speech-clock.zip`，还要看 `SOURCE-LICENSE.txt`，因为其中的 LibriSpeech 录音另有来源和许可。

有些实验把说明写在 README、安装说明或内层压缩包里。表中写“查来源记录”的项目，先看列出的文件，再按所用材料追到原件。不要从论文的许可推断代码、权重和语音都能按同一条件使用。

<p>准备离线阅读时，可把<a :href="withBase('/notices/experiment-packages.txt')" download="experiment-packages.txt">查找表</a>、<a :href="withBase('/notices/BOOK-LICENSE.txt')" download="LICENSE.md">全书的 LICENSE.md</a> 和 <a :href="withBase('/notices/THIRD_PARTY_NOTICES.txt')" download="THIRD_PARTY_NOTICES.md">来源与修改说明 THIRD_PARTY_NOTICES.md</a> 一起保存。两份 Markdown 文件保留原始字节，请用 UTF-8 打开。</p>

手里的 `doorway-assets-v1.zip` 解压后只有 80 个文件，现用版有 81 个，少了一个文件还能做实验吗？把原 ZIP 交给[核对工具](#check-lab-zip)。如果摘要匹配补入来源说明前的版本，可以继续用原来的观测和权重。把上面的 `THIRD_PARTY_NOTICES.md` 保存到解压后 `BOOK-LICENSE.txt` 所在的目录，保留原 ZIP 供日后核对。星形曲面工作流、门洞评估和预约翻译源码包也能这样检查。只凭数量或文件名，无法判断少的是哪一个文件。

拿到旧的学习助手安装包，怎样判断要不要重新下载？把外层 ZIP 交给[核对工具](#check-lab-zip)。如果结果只提示补入浏览器代码许可，你手里的安装文件与现用版相同。请把<a :href="withBase('/notices/browser-MIT.txt')" download="browser-MIT.txt">浏览器代码许可 browser-MIT.txt</a> 单独保存到安装文件旁。第十五编的安装文件在 `dist` 里，第十六编的在解压目录的顶层。保留原来的 ZIP 和清单，重新打包会改变摘要。

如果原包里已经有同名说明，请保留原件。例如 `neural-networks-v1.zip` 的说明写了五个实验的材料来源和依赖，换成全书版反而会丢掉这些信息。

<details class="check-question"><summary>两个安装文件同名，版本号也一样，可以任选一个吗？</summary>

第十五编的学习助手和第十六编的多模态助手都附有 `llm_study_assistant-0.1.0.dev1-py3-none-any.whl`。两份文件的 Python 源码相同，但随包的网页文件和元数据不同。

先看自己在做哪一课。第十五编用 `assistant-workbook.zip` 里 `dist` 目录的那一份。第十六编用多模态安装包里放在一起的两个 wheel。若文件已被移到别处，用上方的哈希命令，把 ZIP 文件名换成这个 wheel 的名字，再与查找表开头对应的 **wheel SHA-256** 逐位比较。别拿内层文件的摘要去对外层 ZIP。

</details>

### 包里有模型权重，还是只有运行记录？ {#pack-contents}

要核对一次回答得了几分，通常只需题目、回答和评分记录。想让模型重新回答，还得找齐权重和运行程序。先看下载包能帮你完成哪一步。

| 想做的事 | 打开哪一份 | 能拿到什么 |
| --- | --- | --- |
| 重算四轮问答 | `inference-cpu-record.zip` | 27 份响应体含 24 次计分请求，另有普通、流式、主动停止各一次。没有模型权重。[核对采集时的客户端](/zh-cn/course/13-inference-deployment/benchmark#record-client-version) |
| 找出翻译中改错的数字 | `scorer-package-v2.zip` | 8 道题的参考答案、7 条手写回答，标准库即可评分。 |
| 比较量化前后的输出 | `ptq-package-v1.zip` | 本书小模型的两个 PT 文件、四个量化文件和 16 条输入。[前 8 题与评分包重合](/zh-cn/labs/reservation-translation#shared-questions)。 |
| 给全部 16 条输出评分 | `translation-source-v1.zip` | 给这 16 题配套的参考答案和评分程序。[按完整包运行](/zh-cn/labs/reservation-translation#score-fusion) |

如果只想动手算一遍，`parallel-pairs.zip` 提供六张配对卡片，`meta-step.zip` 用打印店报价练习一次参数更新。这两项都用本书自编数据，无须下载论文所用的模型。

同样叫“完整 CPU 包”，格子图编辑和纸船转向的包保存了程序、生成的画面与评分记录，没有模型检查点。再看 `indexpool-v1.zip`，里面确实有训练权重，来自本书用合成数据训练的小模型，不能拿去启动 GLM 服务。

### 文件数和模型数为什么不同？ {#count-files}

回到[核对工具](#check-lab-zip)，点「检查点包」。假如每个 `.pt` 都是一次存档，每 200 步存一次，训练到第 2,000 步就只会有 10 个。多出来的 2,880 个是什么？点进[十次验证的目录](/zh-cn/labs/unified-multimodal#ten-validation-steps)，你可以顺着一道题找到它生成的图像。

再换一个问题。两份文件的内容完全相同，就能随便挑一份恢复训练吗？[拿第 3 步的两份存档做对照](/zh-cn/labs/capability-project#missing-marker)，看看程序在读取参数之前还要找什么。

这里统计现用 ZIP 里以 `.pt`、`.qpack`、`.bin`、`.safetensors` 结尾的文件。内层 ZIP、wheel 和 tar 包也算。同一份内容在两个位置出现就记两处，另按完整摘要合并计数。比如学习助手的源码包里有一份 `.bin` 存的是网络响应。没有显示这组计数，也可能还有用其他格式保存的数组。要判断能不能重跑实验，继续看对应实验的输入清单。

## 网站来源与许可 {#site-credits}

本书原创讲解和图示采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。阅读界面的基础样式、进度与书签功能改编自 Datawhale easy-vibe。本书重新编写课程内容，调整了导航、字号和键盘操作。[easy-vibe 来源版本](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d)

网页上的西文字体 Inter 和公式里的 KaTeX 字体各有自己的版权声明，采用 SIL Open Font License 1.1。[Inter 字体许可全文](/notices/Inter-OFL.txt) · [KaTeX 字体许可与保留名称](/notices/KaTeX-fonts-OFL.txt)

<p v-if="builtSite">构建工具会收集网页客户端引用的依赖版本和许可。<a :href="withBase('/notices/dependencies.txt')">查看这次构建的依赖声明</a>。其中 fastdom 将 MIT 全文放在软件包的 README 中，本站另附<a :href="withBase('/notices/fastdom-MIT.txt')">fastdom 的原始许可声明</a>。Vite 生成的浏览器辅助代码另有<a :href="withBase('/notices/browser-MIT.txt')">来源和许可</a>。</p>

第 1207 节的向量加法与逐行 softmax 示例改编自 Triton 官方教程。[代码来源与修改说明](/zh-cn/course/12-training-systems/kernel-tiles#triton-sources) · [Triton 原始 MIT 许可全文](/notices/Triton-MIT.txt)
