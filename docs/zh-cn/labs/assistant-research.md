---
id: lab-assistant-research
title: 在新材料上比较取证策略，并保留完整任务账
description: 从六组原创记录、48个真实材料包与60份模型输入，检查证据、状态、有限恢复及CPU至多GPU研究设计。
kind: lab
part: 独立研究实验
hardware: "CPU 取证与恢复；单 GPU、多 GPU 为扩展设计"
order: 137
prerequisites:
  - id: course-assistant-research-project
    title: 让学习助手在新材料上可靠工作
    link: /zh-cn/course/17-independent-research/assistant-research-project
related:
  - course-multimodal-evidence-assistant
  - lab-multimodal-evidence-assistant
  - course-linking-results-runs-and-resources
  - course-designing-controlled-comparisons
goals:
  - 从新材料与参考合同复查单段和相邻段的实际选择
  - 在仓库外解压后完成有限的保存与新进程重开控制
  - 区分真实预处理、作者候选、显式语义评审和模型质量
  - 使用冻结936任务清单组织CPU、GPU与完整副本研究
  - 保留原失败、来源许可和资源测量缺口
code: labs/123-assistant-research/README.md
sources:
  - title: 固定Qwen2-VL-2B-Instruct来源
    url: https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct/tree/895c3a49bc3fa70a340399125c650a463535e71c
    version: 模型元数据与处理器用于实际预处理；预训练权重未加载，不随包分发
  - title: Transformers v4.57.3 Qwen2-VL实现
    url: https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/qwen2_vl/modeling_qwen2_vl.py
    version: 固定来源SHA与采用范围保留；不分发上游源码或依赖
---

<script setup>
import ProjectWalk from '../../.vitepress/theme/components/ProjectWalk.vue'
</script>

# 在新材料上比较取证策略，并保留完整任务账

本实验比较同一榜单下只取命中段与带上相邻段。材料包含数字、单位、更正与限制，全部来自明确构造的六组原创记录。原始数字不是现实物理测量；作者看过所有开发与确认资料。

已经取得真实检索、模型输入预处理、状态恢复和作者控制结果。还没有固定模型回答质量。理解这一边界以后，再按需要复查或扩展，不必为了开始学习重跑所有历史检查。

## 1 解压时保留目录结构

下载[Lab123完整读者包](/labs/123-assistant-research/assistant-research-v1.zip)，先看根目录的`START.txt`与`SOURCES.txt`。保留`labs/123-assistant-research`、固定的Lab96与Lab114原创源码依赖及`research`资料。不要只复制一个实验目录，旧来源锁会明确拒绝缺失或变化的依赖。

包内含原创材料与PNG、冻结研究配置、实际选择/输入/失败记录、源码、资源设计与必要来源说明。**不含虚拟环境、依赖、上游HTML/模型元数据、tokenizer、预训练权重、系统字体或B音频WAV**。B听核回执及脚本只提供来源记录，不能在没有原音频时自行重听或校验音频字节。打包没有解决TTS音频公开再分发问题。

也可单独查看[研究约定](/labs/123-assistant-research/study-v1.json)、[完整任务计划](/labs/123-assistant-research/research-plan-v4.json)、[综合报告](/labs/123-assistant-research/research-report-v1.txt)、[资源指南](/labs/123-assistant-research/resource-guide-v1.txt)和[校验值](/labs/123-assistant-research/SHA256SUMS.txt)。清单核字节一致性，不是数字签名；小文件不能代替完整包。

历史日志和工作库保留当时路径、主机与解释器身份，不将它们改写成你的目录。旧batch结果用于只读复查；新模型运行须在自己的root建立新的主机/环境绑定，不能对历史root直接执行run-rank以“迁移”它。

## 2 先做有限的解压连接检查

已有兼容Python、Pillow与jsonschema即可运行这个控制，不需要Torch、模型权重或GPU。参考环境为Python3.13.7、Pillow12.3.0与jsonschema4.26.0；目录名称不是依赖版本证明，先检查实际解释器：

~~~powershell
python -c "import sys, PIL, importlib.metadata as m; print(sys.version); print(PIL.__version__); print(m.version('jsonschema'))"
python -B -X utf8 labs/123-assistant-research/reader_check_v1.py --output labs/runs/my-assistant-reader-check
~~~

它核原准备/检索清单，在新工作库初始化一次，对P01比较题两种政策分别提交作者复录候选并保存，再各用另一个进程重开，共5个实际子进程、2次保存。旧资料和结果保持不变；这不是模型回答，也不会重新评分全部936项。

输出应有`passed:true`、两条候选与笔记、未审快照、不同写入/观察进程身份；没有model_run。已有输出目录会被拒绝。失败时看对应stdout/stderr和report，不覆盖旧目录来消去失败。

### 换一个工作库，哪些内容应该一样？ {#two-workspaces}

把上面的命令再跑一次，只把末尾输出位置改成另一个新目录。两轮都打开 `report.json`，先看 `pairs` 里 `policy` 为 `atomic` 的那一项，再看 `adjacent`。每次都按相同的取证方式配对。

先猜一猜。如果两轮送进去的文字一样，保存的候选答案摘要也必须一样吗？

<details class="check-question">
<summary>沿着候选里的一条引用找原因</summary>

先比较 `model_input_sha256`。同一取证方式下，输入内容应该对得上。再分别打开两个输出目录里的 `atomic-control/candidate.raw`。除了陈述与引文，这里还保存了 `packet_sha256`，用来指出本次回答依据的是哪一个证据包。

每次准备证据包都会分配新的 `packet_id`，这个编号也参与计算包摘要。我们在两个新工作库中逐字段核对过，证据包主体只差这个编号，候选中只有绑定的包摘要不同。两种方式下各自的输入、材料对应关系和陈述都相同。若**在同一个工作库重开已经保存的记录**，就要逐字节找回原来的候选，不能用另一个编号替代它。

</details>

历史批次的 `binding.json` 会记录模型和解释器的旧位置。做这里的保存练习时，从新的输出目录开始。[如何区分旧路径和本轮命令](/zh-cn/resources/#recorded-paths)

## 3 沿着证据链检查一题

先到`prepared-v2/questions.jsonl`找P01-comparison，在`results/retrieval-v1/atomic/P01-comparison`与`adjacent/P01-comparison`比较`selection.json`。两者共享榜单，差异来自选择政策。相邻方式第3组新增3段、256字节；前两组已有6段、949字节，因此两项上限都超过，整组停止。

再看同目录的plan、derivations、packet和model-input。必要证据来自评分端独立文件，不能拿它指导材料选择。P01数值段在atomic中保留，在adjacent中被整组停止挡住；P05/P06则各补回指定证据。请到[课程互动](/zh-cn/course/17-independent-research/assistant-research-project)逐步查看全部24题。

`results/evidence-measurement-v1/per-question.jsonl`记录逐题指定段与缺段；`summary.json`记录分母和配对。18题全保留14对16、段落总覆盖32/36相同，不是模型质量分数。严格指定段集合也不等于所有可能的语义等价证据。

### 3.1 一段话需要送到几道题？ {#paragraph-reader}

下载[逐题查段练习包](/labs/paragraph-coverage/paragraph-coverage.zip)和[校验值](/labs/paragraph-coverage/SHA256SUMS.txt)。在新目录解压，进入能看见 `labs` 的那一层。本练习只用 Python 标准库，已有固定的 60 段可见文字与 24 道题的榜单，无需先下载完整主包。

~~~powershell
python -B -X utf8 labs/123-assistant-research/track_paragraphs.py --paragraph p01a:r2:c2
python -B -X utf8 labs/123-assistant-research/track_paragraphs.py --question P01-comparison
~~~

第一条从段号出发，在 `uses` 里找两道都需要这个数值段的题。第二条从题号出发，在 `adjacent` 的第三条决定中找 `before` 和 `would_need`。前者是已有的 6 段、949 字节，后者是整组放入需要的 9 段、1205 字节。第四条决定已经不再试放，`would_need` 留空。

再对照[课上的逐题覆盖表](/zh-cn/course/17-independent-research/assistant-research-project#paragraph-coverage)切换范围。

~~~powershell
python -B -X utf8 labs/123-assistant-research/track_paragraphs.py --split development
python -B -X utf8 labs/123-assistant-research/track_paragraphs.py --split confirmation
~~~

| 范围 | 只取命中段，逐题逐段 | 带相邻段，逐题逐段 | 只取命中段，集齐 | 带相邻段，集齐 |
| --- | ---: | ---: | ---: | ---: |
| 开发 | 11/12 | 10/12 | 5/6 | 5/6 |
| 确认 | 21/24 | 22/24 | 9/12 | 11/12 |

读 `once_anywhere` 时，同一段在这批题里只计一次。读 `hits` 时，同一段出现在两道题的需求里就计两次。把开发和确认两行的分子相加、分母相加，核对不带参数时的 `hits` 和 `complete`。另六道原因未知题只核对限制说明。详细步骤在包内的 `PARAGRAPH_COVERAGE.md`。

### 3.2 两次生成材料包，哪些摘要应该相同？

这次我们用原主包在新目录重做检索。24 份榜单和 48 份 `model-input.json` 与旧记录逐字节一致。48 份 `packet.json` 的摘要却都变了。构建程序每次会分配新的 `packet_id`，它也参加摘要计算。

复查时，先用每份包自己的清单和摘要核对它。再比较记录中的输入、来源绑定、预算等字段。本次逐个对照发现只有编号和相应摘要不同。保留两份原始记录，分别追踪各自的保存回执。若你另做实验遇到摘要变化，要逐字段找原因，不能预先认定只是编号变了。

## 4 保存结果与模型结果分开读

`results/state-main-v1/`是48组作者复录保存/重开，`state-diagnostics-v1/`核换版、撤权与真实提交边界中断。它们使用实际SQLite和原字节，但候选不是模型生成。

`results/batch-v2/collection/`保留完整936行，主控制仅4个job有尝试，6次实际启动，最终2项机械通过、2项失败、932项未尝试。后来的unsupported评审没有覆盖初始unreviewed笔记。`batch-extensions-v1/`保存首并行失败，v2保存修后双rank控制；不要只拿成功目录汇总。

真实旧模型CLI只在`controlled-model-v1/`做过缺权重入口：预处理后发现文件缺失，未加载权重、未开始前向。它证明该失败边界和重复操作查询，不提供回答正确率。

如果候选带着来源，却没回答所问的那一栏，可以把查证分成两轮。先按[三种检索表示](/zh-cn/models/bge#m3-留下三份不同粒度的线索)核对目标段落有没有进入候选，再按[评测中的候选范围](/zh-cn/papers/bge-m3#一行表格需要附哪张候选名单)写清第二轮能看到哪些材料。第一轮就漏掉的段落，单靠对现有候选重排找不回来。

## 5 自己修改材料时，重新建立研究身份

先写清父材料、开发/确认用途、问题、参考事实、权限与允许结论。不要在看确认结果以后改邻段范围、预算或题面，仍沿用旧研究身份。原生文字、OCR、人工转写和ASR必须标明实际来源。

需要重新生成原创材料时，`prepare_v1.py`可传`--font`指定实际可用的中文字体，字体文件不随包分发；缺字体不能用乱码页面假装成功。再用`run_retrieval_v1.py`、`measure_evidence_v1.py`和两个audit在新目录记录输入及指标。它们是资料/检索工作，不是模型推理。

重新取得处理器或模型结果需自行准备固定版本资产，完整核SHA。不要因为文件名相同就跳过来源检查。模型与处理器资产获取属于显式扩展，读者包不自动联网补下载。

## 6 使用完整CPU至多GPU设计

`RESOURCE-GUIDE-V1.md`给出CPU机制、CPU FP32、单GPU FP32/BF16、2/4完整副本与另立的切分设计。完整模型参数元素约8.23 GiB（FP32）或4.11 GiB（BF16），不是总内存承诺。输入、KV、eager临时数组、加载和保存各有范围。

当前批入口只支持Windows拥有的进程树，其他系统不能用裸CLI替代后仍沿用超时保证。模型目录与环境就绪后，按指南先用`--max-jobs 1`在新root运行预热；确认环境后继续同一root。永久缺权重/设备错误会停止rank，超时等只按固定规则最多两次，不为语义错误择优重试。

936项计划仍使用`research-plan-v4/plan.json`。跨主机或解释器不能覆盖原batch绑定。缺rank与未尝试位置必须留在collection中。整体吞吐、加载前GPU峰值、prepare/save独立CPU内存仍有测量缺口，指南给出新批次如何补测，旧结果不得补造字段。

## 7 把新研究交给别人复查

提交完整任务清单、资料/代码/环境身份、所有成功和失败、明确评审与保存修订、资源统计范围及许可。材料的提示注入文字只是原文，不是允许保存或审核的指令。引用存在、断言支持、整题正确和业务完成分别列出，再按完整分母给交集。

当前报告已经提供可回查的证据链和有限结论；真实模型质量仍待实际回答与评审。迁移到自然课程资料时，应增加独立父材料，另外处理OCR/ASR误差与使用权限。不能把本次作者控制、meta结构估算或旧整片听核改名成新模型能力成绩。

## 8 四处缺口落在哪些题上 {#missing-places}

试着用铅笔在纸上画四行，每行画三个格子。先每行划掉一个，再另画一份，改成头两行各划掉两个。两张纸都划掉了四格。还剩几行一个格子都没少？

下面的每一行是同一道比较题，每一格对应它需要的一段资料。“有”表示这段资料进了该题的输入。先看 P04，第二种装法让它又少收到了一段。再看 P05，它从少一段变成了三段都在。

<ProjectWalk mode="coverage" />

在全部 18 道可回答题中，指定段落一共要用到 36 次。两种装法都满足了其中 32 次。只取命中段时，P01、P04、P05、P06 四道比较题各少一次。带上相邻段后，前两道各少两次，后两道都收齐。于是收齐资料的题从 14 道变成 16 道。没有增加逐段命中总次数，变化出在缺口分布。

切到确认部分，完整题数从 9 变成 11，分母变为 12。两道题带来的差是 16.67 个百分点。若写的是全体 18 道，就该写 11.11 个百分点。两种算法都没检查模型拿到资料后会怎样回答。

下载[综合项目复算包](/labs/project-walk/project-walk.zip)，解压后在能看到 `labs` 的目录运行。只需 Python 3.12 或更新版本，程序会将必需段号和实际收到的段号逐题匹配。

~~~powershell
python -B -X utf8 labs/124-research-reporting/project-walk/walk.py --part coverage
~~~

<details class="check-question"><summary>P04 又少收到一段，完整题数为什么没扣第二次？</summary>

只取命中段时它已经不完整。再缺一段会降低逐段命中数，但这道题的完整标记一直是 0。

</details>

<details class="check-question"><summary>只报开发部分，能沿用全体增加的两题吗？</summary>

开发部分两边都为 5/6。新增的完整题是确认部分的 P05 和 P06 比较题，各增加一题。

</details>

<details class="check-question"><summary>全体少了四次段落，能推出有四道题缺资料吗？</summary>

这里每道题最多需要三段，四处缺口最少也得落在两题上。实际只取命中段时分散到四题，带相邻段时集中在两题。若只给总数，就分不清这两种情形。

</details>
