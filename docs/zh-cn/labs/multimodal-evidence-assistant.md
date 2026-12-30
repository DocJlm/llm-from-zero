---
id: lab-multimodal-evidence-assistant
title: 做一份能回看原件的证据笔记
description: 安装本地学习助手，把图像、声音窗口、逐句审核和笔记修订连起来，再设计完整模型与多GPU比较。
kind: lab
part: 多模态应用实验
order: 128
prerequisites:
  - id: course-multimodal-evidence-assistant
    title: 让学习助手的图像和声音证据可以回看
    link: /zh-cn/course/16-multimodal/multimodal-evidence-assistant
  - id: course-python-install-environments
    title: 安装 Python、运行文件与隔离依赖
    link: /zh-cn/course/02-computer-python/python-install-environments
related:
  - course-delivering-a-debuggable-assistant
  - lab-unified-multimodal
  - resource-memory-ledger
hardware: 基础笔记流程使用CPU；完整模型和多GPU比较另有固定条件与实验设计
code: labs/114-multimodal-evidence/README.md
sources:
  - title: SQLite Transaction
    url: https://www.sqlite.org/lang_transaction.html
    version: 采用读写事务与COMMIT busy相关段落；持久恢复有独立进程检查
  - title: Transformers Qwen2-VL processor
    url: https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/qwen2_vl/processing_qwen2_vl.py
    version: 固定处理器路径；预处理成功不等于完整模型生成
  - title: 原生Whisper转写源码
    url: https://github.com/openai/whisper/blob/31243bad24cc746f07d4c8bfdd2d974872cb1803/whisper/transcribe.py
    version: 采用转写参数与返回字段；本入口关闭词时间
---

# 做一份能回看原件的证据笔记

先给自己留下一条能重开的学习记录：页面说“12个问题中，9个有回答，6个有充分依据”，你解释6/9与6/12的不同，再把这句话、原页区域、审核理由一起保存。第二天重开时，要能找到当时的原件，而不只是得到一条意思相近的新回答。

本实验分成四层。A核对图像坐标与声音采样点；B使用原创讲义和自己的新材料；C完成安装、审核、保存与恢复；D设计固定模型的完整比较。先做C的基础流程即可理解项目，随后按问题回到A和D。

## 1 安装后先检查自己的工作库

下载[本地安装包](/labs/114-evidence/llm-evidence-assistant-0.1.0.dev2-local.zip)，解压到一个新目录，在其中打开PowerShell。需要可用的Python；基础包要求Python 3.12或更新版本，依赖版本由包内约束文件固定。

先确认两个 `.whl` 文件都来自刚解压的目录。基础包和第十五编那一份文件同名，若曾把它们移到一起，可以[查安装文件的 SHA-256](/zh-cn/resources/#lab-package-notices)。包内的 `SHA256SUMS.json` 也列出了本次安装所用文件的摘要。复制这两个文件时，把旁边的 `browser-MIT.txt` 一起保留。

<details class="check-question"><summary>为什么保存后有两个按钮会暂时变灰？</summary>

刚保存完，页面会显示“重新打开这份笔记”和“编辑下一修订”。现在点第一个按钮。假如笔记还没有读回来，你就开始改下一版，手里用的是哪一次读到的内容？

在仓库的 `labs/114-multimodal-evidence/ui/src/EvidenceApp.vue` 里搜这两个按钮。这里用的 `dev2` 给两者都加了 `:disabled="busy"`。读笔记的 `action` 先把 `busy` 设为真。等待正文和修订历史时，两个按钮都不能按。操作结束，`finally` 会把这个标记清掉。

可以用两种返回结果来检验你的理解。

- 这次没读到正文，但连接仍然有效。原来的保存回执还在，两个按钮恢复可用。你可以重试“重新打开这份笔记”，不用再保存一次。
- 程序返回 `unauthorized`，表示这次连接已失效。错误处理会断开连接，清掉页面上的回执，退回连接表单。即使 `busy` 已经恢复为假，你也看不到原来的两个按钮。重新连接同一个工作库后，先查保存记录。

按钮变灰只说明界面在等操作结束。连接失效后按钮消失，能不能推出上一次保存失败？也不能。保存和重新读取是两次请求，要分别核对结果。

`distribution-v1/ui` 里的同名文件属于早期界面。这两个按钮当时还没有上述绑定。只看文件名，很容易把旧代码当成手里这份安装包的实现。

</details>

~~~powershell
python -m venv .venv-evidence
.\.venv-evidence\Scripts\python.exe -m pip install --index-url https://pypi.org/simple -c .\constraints.txt .\llm_study_assistant-0.1.0.dev1-py3-none-any.whl .\llm_evidence_assistant-0.1.0.dev2-py3-none-any.whl
.\.venv-evidence\Scripts\python.exe -m pip check
.\.venv-evidence\Scripts\llm-evidence.exe doctor
.\.venv-evidence\Scripts\llm-evidence.exe serve --workspace .\my-study --initialize --connection-file .\session-001.json
~~~

安装包包含两个课程wheel，pip还会取得基础依赖。`doctor`核包内文件与依赖；`serve`创建工作库，终端输出这一次的浏览器地址。打开该地址，把连接文件中的`capability`填入页面。连接文件是本次本地服务的凭据，不是模型密钥；不要放到网址或笔记里。

工作库保存原件、任务、候选、审核、修订和回执。停止服务后，重开同一工作库时去掉`--initialize`，使用新的连接文件名。完整安装说明见[INSTALL.txt](/labs/114-evidence/INSTALL.txt)，下载文件身份见[SHA256SUMS.txt](/labs/114-evidence/SHA256SUMS.txt)。基础流程不加载模型权重。

两份文件名的版号不同是正常的。证据笔记已更新到 `0.1.0.dev2`，底层学习助手仍用 `0.1.0.dev1`。两份都从同一个压缩包里取。安装动作只在第一次使用这个环境时做，以后重开只需启动服务。

## 2 从原页到第一次保存

下载[分母讲义原页](/labs/114-evidence/page-summary.png)，也可以准备自己有权使用的单帧RGB PNG。创建任务，导入图页，勾选整页作为本轮材料，问：“为什么6/9和6/12都可以成立？”点击准备材料，冻结问题、选择顺序和原件版本。

记录自己的观察：“6/9只在九个已回答问题中计算；6/12仍把三个没有回答的问题保留在分母里。”框出的引用应同时包含比例及说明，不能只框一个6。这个候选来自操作者，不算模型生成。

先不审核，保存第一版笔记。随后回看原图，逐句写明支持理由，再通过“编辑下一修订”保存第二版。切换两版：第一版应保持语义待审，第二版才带入后来的审核。若第一版也自动变成已审核，就失去了保存时的状态。

关闭服务，重新打开同一个工作库。检查回答、原件、注释和两版审核都还在。详细按钮和失败处理见[主线第8节](/zh-cn/course/16-multimodal/multimodal-evidence-assistant#_8-亲自留下一个能回看的笔记)。

## 3 用定位反例检查“引用看起来正确”

A层采用两张原创表格和两段合成纯音。它们用于核机制，不用于给模型排名。声音没有人声，不能拿作者备注当转写。下载[多模态实验的计划与定位包](/labs/multimodal-plan-inputs/multimodal-plan-inputs.zip)可取得两张图、两段纯音及定位程序。

解压后，在能看到 `START.txt` 和 `labs` 的目录打开终端。用装有 Pillow 12.0.0 的 Python 先构建材料，再检查图像坐标和音频区间。如果已经构建过同一份 bundle-v1，直接运行第二行，并给检查结果选一个新目录。

~~~powershell
python -X utf8 labs/114-multimodal-evidence/build_bundle_v1.py --output labs/114-multimodal-evidence/results/bundle-v1
python -X utf8 labs/114-multimodal-evidence/probe_locators_v1.py --bundle labs/114-multimodal-evidence/results/bundle-v1 --output labs/114-multimodal-evidence/results/my-locator-check
~~~

图像例子先裁剪、缩放和补边，再把模型框逆映射回原页。请分别保存连续边界和整数覆盖框：前者回答几何位置，后者回答哪些像素需要覆盖。遇到补边或越界要拒绝，不能静默裁小后继续说“原框合法”。

声音例子先明确合同：选择时间半开区间内的采样点时，两端都取向上整；取覆盖时间段的采样单元则是另一种规则。父片段从原声音第0.5秒开始时，局部0.1秒要先还原到原件时钟，再得出样本位置。网页播放器的小数显示不能代替这个计算。

检查输出里的损坏副本是故意构造的失败输入；保留它们和错误记录。正常原件不应随检查被改写。主线的坐标与时钟交互可手算核对；它们不连接你的私人工作库。

把一张表格换成柱状图，框准了那根柱子，能说明数值也读准了吗？在[单独复核一根柱子的练习](/zh-cn/models/claude-vision#wrong-bar)里先记下它属于哪一组，再按[图表问答的容差算例](/zh-cn/papers/chartqa#five-percent-of-what)检查读数。一次交作业可以留下两个独立的判断，一项核引用位置，一项核数字。

## 4 换版、隐藏与重试分别试一次

下载[版本带做练习包](/labs/114-evidence/version-walkthrough-v2.zip)。解压后保持其中的`labs`目录结构，在解压根目录运行，`--python`换成第一步安装环境的实际绝对路径：

~~~powershell
python -X utf8 labs/114-multimodal-evidence/version_walkthrough_v2.py --python "你的安装环境/Scripts/python.exe" --output labs/114-multimodal-evidence/results/my-version-walkthrough
~~~

脚本给原页和更正页使用同一稳定资产ID，但保留两个不同原件摘要。它创建新工作库，使用明确作者候选，依次保存第一版、采用第二版、回查旧图、拒绝旧候选新保存，再用新材料保存第二修订。随后隐藏该资产，核对两个版本都不可见；恢复可见以后，旧版仍是历史资料。

查看`report.json`、`requests/`和`commands/`：报告只是索引，实际请求和原输出也要保留。这个脚本的现有检查是九项、26个已安装程序命令，没有模型生成。

再试一次保存结果未知的情形：先查原操作回执，用原ID和完全相同的请求重试。仅换操作ID但沿用旧预期修订会冲突；换笔记ID可能创建重复笔记；更新预期修订后重新提交可能新增修订。这三种行为都不能当成“找回原保存”。

## 5 模型看到什么，就按什么解释结果

固定Qwen入口把实际PNG送进处理器。材料包中的图片字节、Base64字符、输入token与显存是不同量。一次已有无权重预处理把两次同页输入变成541个输入token，其中每个图像槽对应60个视觉token；这只是该版本和分辨率条件下的记录，不是任意图片的固定成本。

文字派生区分操作者备注、作者控制和实际ASR记录。ASR必须关联同库运行、原响应、相同文字及原声音窗口；随手修改来源字符串无法代替这些记录。原生Whisper入口关闭词时间，因此一段文字可回到父声音窗口，却没有自动取得每个字的时间戳。转写来源可追溯，也仍可能听错。

模型入口保存原响应与生成阶段，机械检查只核结构和引用是否合法。未配置、缺权重、缺依赖、截断或坏JSON，都要留在相应阶段。人工审核与保存是后续独立操作，不把一次模型成功返回等同于笔记已经提交。

### 用两段模型原答练习查证 {#transcript-reader}

[下载转写核对练习包](/labs/evidence-transcripts/evidence-transcripts.zip)。里面有两份未经改写的模型返回、对应运行记录、经整段听核的讲解文字和核对脚本。解压后进入含有 `labs`、`docs` 和 `research` 的目录。使用 Python 3.10 或更新版本即可，不依赖上面的安装包。

~~~powershell
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B5 --quote "6除以9"
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B6 --quote "6改為七"
~~~

第二条返回 `[[23, 27]]`，表示从下标 23 开始，一直取到下标 27 之前。请同时读 `surrounding_text`，看看被截断的数字。第三条返回空列表。把末字从“七”换回“期”，再跑一次，应该得到 `[[3, 7]]`。也可以回到[逐字引用练习](/zh-cn/course/16-multimodal/multimodal-evidence-assistant#transcript-context)直接输入自己的引文。

我们用安装版做了另一项检查。先用真实转写建立材料包，再手写两条主张，给它们附上相同的引文 `6改為期`。

| 主张 | 逐字检查 | 按这条引文判读 |
| --- | --- | --- |
| 转写中出现了“6改為期” | 通过 | 支持，能在原始文字里找到 |
| 仅凭这段转写就能确认改成了七 | 通过 | 不支持，需要另看更正讲解或原页 |

未审核时保存第一版。按上表登记两条理由，再存第二版。重开时第一版仍为“语义待审”，第二版整体为“不支持”。如果把“期”换成“七”当作原文提交，程序会报 `quote_not_found`，这条未通过的候选不能保存。分开保留转写、纠错说明和依据，读者才能看出是谁在哪一步做了修正。

还要区分这两种操作。包里的脚本只检查转写与引文，保留每段的采样窗口。安装版还会核对同一工作库的运行记录。单独替换转写正文、把整段窗口换成首秒、修改原答摘要，这三种改动在两份记录上都被拒绝。隐藏原讲解后，与之相连的笔记和转写会随之隐藏，更正段仍可查。

此处只有两次 CPU 语音识别。主张与判读是为检查流程写的例子。包内没有声音文件、工作库或权重，不能靠它重新听核、训练模型或计算逐词时间。

## 6 完整CPU至多GPU比较怎样安排

先冻结六道A机制题与八道B原创材料题的适用范围。A01原页的VALUE为18，但没有给单位；参考答案应承认单位未知。B讲义包含12、9、6与更正后的7，全部是作者设定；音频题需要真实听核后的参考，不可从预定脚本倒填。自己的迁移作业B08另报，不事后混入固定小测提高分数。

| 条件 | 只改变什么 | 必须保留什么 |
| --- | --- | --- |
| P0，无权重CPU预处理 | 处理器、分辨率与槽位 | 实际张量、token区间、输入身份；无回答准确率 |
| C1，CPU FP32 | 固定模型完整生成，batch 1 | 模型/依赖版本、原答、生成状态与内存采样 |
| G1，单GPU FP32 | 设备 | 同一输入和解码设置，逐阶段时间与显存 |
| G2，单GPU BF16 | 支持时只改精度 | 输出变化；不能把差异全部归于设备 |
| R2/R4，两或四份副本 | 跨问题并行 | 每题唯一分配、每rank独立库、缺失与重复记录 |
| S2，一个模型分到两卡 | 显式层映射 | 实际device map、每卡峰值、传输与卸载情况 |

这些完整比较是实验设计，不预填成绩。每条件一次明确预热、三次测量，原记录全部保留；模型文件校验、加载、预处理、生成、检查和归档分别计时。GPU计时在边界同步，CPU内存写明采样周期和进程范围。约4.42GB权重文件不代表运行内存只需4.42GB。

每题设计300秒上限、最多两次尝试。现有Web单子进程会等待300秒并在超时或关闭时请求终止自己的进程树；直接CLI、多副本和双卡切分不能借用这项保障。相应调度器与平台终止行为应先实现检查，再开展完整比较。第一次失败时间也计入总成本，重试另建尝试，不覆盖旧运行。

副本吞吐用成功唯一问题数除控制器总墙钟。分数同时报告固定全集、实际尝试、完成、可解析、机械通过、有语义审核的数量。没有有效分母时写未定义；不删掉失败题后宣称100%。完整条件、三轴消融、来源锁与训练扩展见[实验设计修订2](/labs/114-evidence/MODEL_EXPERIMENT_DESIGN_V2.txt)。

## 7 交作业时应能回答的四个问题

1. 这句话具体由哪份原件、哪个版本、哪一处支持？引用合法和语义受支持分别有什么依据？
2. 原件改变、资料隐藏、服务重开以后，保存时的回答和审核是否仍保持各自身份？
3. 成功提示丢失时，能否凭原操作找到已提交的结果，避免新建重复笔记？
4. 若运行模型比较，失败、未知与未审项目是否仍在原分母里，原始响应是否能回查？

提交自己的问题、可提供的原件、候选来源、逐句理由、保存回执和重开结果。个人工作库与连接文件不要直接提交到课程仓库；用允许分享的新素材制作作业副本，保持来源与许可。

## 少引两个字符就能把分母改对吗 {#quote-boundary}

继续用[转写核对练习包](#transcript-reader)，先保留两次输出。第一条故意在数字中间收尾。第二条把后面两个字符也选进来。两次都从同一份模型原答中查找，原答不随搜索改变。

~~~powershell
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B5 --quote "6除以9"
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B5 --quote "6除以90億"
~~~

<details class="check-question"><summary>两次都有命中，短的那条能证明模型转写对了九吗？</summary>

短串命中 `[23,27)`，右边紧接着 `0億`。长串命中 `[23,29)`。短串的末位正好切进了一个更长的数字。它能证明这几个字符连续出现，不能证明模型把分母转写成了九。核实原意还要回看经听核的讲解文字。

</details>

<details class="check-question"><summary>B6 要改的是哪一格，旧记录还要留吗？</summary>

更正把有充分依据的回答数从六改成七。总题数十二、已回答九保持原值。因此在已回答中看，旧版是 6/9，新版是 7/9。在全部问题中看，旧版是 6/12，新版是 7/12。两版并列保留，注明依据来自讲解更正。B6 的原转写写着“6改為期”，把“期”改成“七”以后就不能再把改写句标成模型原话。

</details>

<details class="check-question"><summary>能把字符偏移 23 换算为语音中的第几秒吗？</summary>

这里的 23 是转写字符串里从零开始的字符位置。`parent_sample_frames` 给整段声音的采样范围，`word_timestamps` 为空。把总时长平均分给字符会假设每个字等长、没有停顿、没有增删字。保存这次字符命中即可，精确的声音起点仍待对齐。

</details>
