---
id: lab-research-records
title: 交出一份能核对来源与资源的记录包
description: 绑定旧输入、程序与结果，比较清单内外两种身份检查，再在作者资源表上核对失败、并行、未知结束和计划边界。
kind: lab
part: 独立研究实验
hardware: "CPU，记录清单与资源账核查"
order: 134
prerequisites:
  - id: course-linking-results-runs-and-resources
    title: 让结果、运行和资源重新对应
    link: /zh-cn/course/17-independent-research/linking-results-runs-and-resources
related:
  - course-training-plan-and-recovery
  - course-inference-benchmark
  - lab-failure-evidence
goals:
  - 将旧原件、当时的计算活动与这次文件检查分开
  - 创建新记录包并用先前保留的清单身份读回
  - 解释同时改文件和清单时内部一致性检查的边界
  - 按类型核算已观察占用，保留未知与未开始计划
code: labs/120-research-records/README.md
sources:
  - title: NeurIPS Paper Checklist Guidelines
    url: https://neurips.cc/public/guides/PaperChecklist
    version: 2026-10-20采用第4—6/8项；命令、环境、设置与逐次/总资源范围
  - title: W3C PROV-Overview
    url: https://www.w3.org/TR/2013/NOTE-prov-overview-20130430/
    version: 非规范概览的对象、活动、责任与衍生概念；此练习不是PROV标准实现
---

<script setup>
import RoomStudy from '../../.vitepress/theme/components/RoomStudy.vue'
</script>

# 交出一份能核对来源与资源的记录包

如果别人拿到你的平均分，却找不到原回答、配置和运行身份，他们还不能检查这个结果。这个练习从更小的对象开始：保留三份已有原件，明确谁使用谁，再把本次检查与另一个资源算例分开交付。

程序实际执行文件检查、复制和作者设定下的整数算术。它不重新执行归档Lab119程序，不训练模型，也不恢复检查点。

## 1 下载并辨认两类材料

下载[Lab120完整练习包](/labs/120-research-records/research-records-v1.zip)，解压后保留`labs`结构，从解压根目录打开终端。Python3.12或更新版本即可，只用标准库，无需另装训练环境。

`labs/120-research-records/record-spec-v1.json`列出三个对象：Lab119原输入、原执行器、原报告。对应复制件在`archived-evidence/`，保留原项目路径、字节和SHA。活动字段说明旧计算使用前两项生成第三项；本次只检查报告声明的摘要是否对应实际原件。

`author-resources-v1.json`则是完全分开的作者纸面表。GPU-A、GPU-B与CPU-slot是示意类别，不是真实设备测量，更不是这份旧报告的成本。`research-record-template.md`是一份尚未填写的真实研究交接模板。

也可单独取得[记录规格](/labs/120-research-records/record-spec-v1.json)、[作者资源表](/labs/120-research-records/author-resources-v1.json)、[研究记录模板文本](/labs/120-research-records/research-record-template.txt)与[文件校验值](/labs/120-research-records/SHA256SUMS.txt)。单独的规格JSON需要它引用的原件，不能替代完整包。

## 2 沿三份文件核对声明的依赖

先从规格中的artifacts找到input、program和result，核其路径与角色，再打开原report.json的sources。这里记录的输入与执行器摘要，应当和前两份原件一致。

这只是选定依赖的检查，不是对旧进程全部文件访问的监控。报告可能声明了某项来源，但科学含义、算法实现和结论推广仍需要各自证据。

将旧执行与本次活动分开命名也很重要：旧程序计算五个作者正态情形；现在的程序校验和复制这些原件。本次成功不能被写成“模型重新训练成功”或“原科学结论再次得到验证”。

## 3 建一个新包，另外保留清单身份

从解压根目录运行，输出目录必须尚不存在：

~~~powershell
python -X utf8 labs/120-research-records/record_packet_v1.py build --spec labs/120-research-records/record-spec-v1.json --resources labs/120-research-records/author-resources-v1.json --output labs/120-research-records/results/my-packet
~~~

程序先核输入，再创建目录，写八个列入清单的文件，最后写manifest.json并读回。若写入途中失败，部分目录会保留供检查；不能只凭清单文件出现就说所有内容已经正确。

输出中的manifest_sha256是本次清单摘要。先把它保存在独立记录中，再用下面的只读命令检查收到的包。把中文占位文字替换为先前保留的64位值：

~~~powershell
python -X utf8 labs/120-research-records/record_packet_v1.py verify --packet labs/120-research-records/results/my-packet --expected-manifest-sha256 在这里填写先前独立保存的64位摘要
~~~

建包自检的external_anchor_supplied为false；第二条命令额外提供预期值后为true。这个字段只表示调用者传了预期值，不证明预期值的来源可信，也不是作者签名。

## 4 只在副本中改变文件，再改变清单

先把整个新包复制到另一个新目录，在副本里改inspection.json。此时实际文件与清单条目不符，验证应拒绝，原包保持不动。

再建另一个副本，同时把该文件及清单对应的字节数、SHA一起改掉。省略独立预期清单摘要时，文件可以符合当前清单，内部一致性检查能够通过；继续使用原先保留的清单摘要则会发现变化。

| 包的状态 | 只检查当前包内清单 | 另用先前保留的清单身份 |
| --- | --- | --- |
| 原包未改 | 通过 | 通过 |
| 只改文件 | 拒绝 | 拒绝 |
| 文件与清单一起改 | 可内部一致 | 原清单身份不符，拒绝 |

这些情形已有保存的实际校验结果，可在[课程中的记录查看器](/zh-cn/course/17-independent-research/linking-results-runs-and-resources)切换。不要从当前可疑包现算一个摘要，再把它叫作“先前独立保留”的值；那没有增加新的约束。

### 把清单和交付约定分开查 {#packet-reader}

下载[文件与时间轴补充包](/labs/record-evidence/record-evidence.zip)和[补充包校验值](/labs/record-evidence/SHA256SUMS.txt)。在新目录解压，进入能看到 `labs` 的那一层。两项补充练习共用这个目录和 Python 标准库，不需要先运行旧包。

~~~powershell
python -B -X utf8 labs/120-research-records/exercise_packets.py --output five-packets
~~~

程序新建一份包，保存第一次建包的清单摘要，再制作四份变化副本。如果目录已经存在，换一个新的输出目录名，后面的路径也相应替换。打开[课堂对照](/zh-cn/course/17-independent-research/linking-results-runs-and-resources#required-files)，对照终端 `results` 下的五份结果。

| 目录 | 发生了什么 | 先看哪个字段 |
| --- | --- | --- |
| `unaltered` | 原包未改 | `accepted` 为真 |
| `content_only` | 只把末尾换行换成空格 | `internal_consistency` 为假，文件和现清单不一致 |
| `content_and_updated_hash` | 还把新文件摘要写进清单 | `manifest_matches_saved` 为假，现清单已变 |
| `omitted_file_and_entry` | 文件和清单条目一起拿掉 | `missing` 列出少的文件 |
| `substitute_name` | 文件换名，清单也跟着改名 | `exact_file_set` 为假，同时有 `missing` 和 `extra` |

下面两行用 PowerShell 取出先前保存的清单摘要，单独检查换名的副本。

~~~powershell
$first = (Get-Content -LiteralPath 'five-packets/first-sha256.txt' -Raw).Trim()
python -B -X utf8 labs/120-research-records/check_packet.py --packet five-packets/substitute_name --expected-manifest-sha256 $first
~~~

这次预计返回 1，表示检查已执行但副本没通过。把目录换成 `five-packets/unaltered`，应返回 0。若读不了清单或参数有误，程序会报错，先排查运行条件。上面批量制作五份副本的命令能成功结束，是因为它完成了演示，仍要逐份看 `accepted`。

这个练习把原值放在五份副本之外。若整个父目录都被替换，原值也可能被替换。正式交接应从独立可信的位置取值。运行的是随补充包提供的检查器，不要从待查副本里挑一个同名程序来检查自己。

## 5 手算资源表，保留失败与未知结束

作者表有六条已观察分配和一条未开始计划。不同设备类别分开计数；并行行假定使用不同分配，C-next另获分配，它的开始不能证明旧C何时释放。

GPU-A已知占用下界为480设备秒，其中失败B为60，中断C至少已有60；GPU-B为60设备秒，CPU-slot为80槽位秒。不要只保留成功行，也不要把这些类别直接换成统一算力。

同一作者时间轴上，已观察区间的并集为[−20,160]与[180,240]，共240秒；最早到最晚观察形成260秒包络；各区间历时相加为350秒。20秒未覆盖部分不代表所有设备空闲，因为C的结束仍未知，表也未覆盖全部活动。

在新副本中另作一个假设：C已确认失败，分配在170秒释放。将C的status改为failed、end改为170、last_observed改为null，保留C-next关系。新算术得到GPU-A520、并集250、未覆盖10；这不是补到了真实硬件测量。原表与新假设应分开保存。

### 只移动 C 的记录时刻 {#release-reader}

使用[同一份补充包](/labs/record-evidence/record-evidence.zip)，按[上面的解压说明](#packet-reader)进入根目录。不必先建五份副本。先在[课堂的时间轴](/zh-cn/course/17-independent-research/linking-results-runs-and-resources#release-clock)选 170 秒，再运行下面的命令。

~~~powershell
python -B -X utf8 labs/120-research-records/vary_release.py --second 170
~~~

先对照两个分支的 `gpu_a.known_device_seconds`，两边都是 520。再找 `end` 和 `last_observed`。在 `last_observation` 分支里，只有末次观察是 170，结束时间留空。在 `release_confirmed` 分支里，结束时间就是 170。把 `observed_allocations_complete` 一起抄进笔记，才知道这个数字能不能当合计。

把参数依次换成 150、160、180。哪一次让 `union_seconds` 不变，却增加了 `sum_seconds`？先在图上找那段时间还有谁在运行，再打开补充包里的 `labs/120-research-records/RELEASE_AND_FILES.md` 查对照表。所有变化都是纸面假设，不能据此给历史运行估算电费。

把一条训练记录和一条推理记录摆在一起。在[语音响应的计时例子](/zh-cn/models/gpt4-to-omni#voice-wait)里找计时终点，在[两幅吞吐图](/zh-cn/papers/ultrascale-pipeline#two-throughput-panels)里找统计的工作量。前者关心用户等多久，后者关心单位时间处理多少。即使两项都写着秒，也要先核对时间从哪一刻算起。

## 6 看看记录包究竟交付了什么

`inspection.json`记录本次文件检查范围、输入身份与Python环境。`resource-summary.json`记录作者表的按类型占用、区间并集、观察包络、未知结束与计划。模型执行、真实恢复为false，钱和能耗为空。

原记录规格与资源输入也放进包里，三份旧原件在 `archived-evidence/` 中，本次执行器作为独立文件保留。原始清单列出八个文件。保持这份清单不变，额外文件、缺失文件或字节改变都会被拒绝。若连清单也改了，还要另核先前的摘要和独立的文件名要求。

完整练习ZIP另带许可、方法来源、原参考包与演示结果，便于查看。它没有包含所有制作日志和故意损坏的完整副本；那些仍按路径保存在完整仓库。研究模板保持未填写，不能把示例结果冒充你的真实研究。

## 7 写出能继续工作的交接

用research-record-template.md记录你的结论、来源、最终配置、尝试、失败、恢复边界和资源范围。逐项说明能查看、能重算、能重新执行和能恢复分别有什么证据；本练习没有替你证明后两项。

现有reference-v2保留十项检查、一次建包、一次隔离目录读回，以及已有输出和改坏副本两项拒绝；首次reference-v1与修正记录仍在完整仓库。另有三包六条校验与两作者资源情形的演示结果。旧Lab119没有重跑。

CPU足够完成本练习。单GPU或多GPU的真实研究，应另行固定有效工作量、精度、状态布局、恢复与测量规则；未执行部分明确列出。本Lab不下载权重、不发起收费任务，后续综合项目继续补齐训练与评测设计。

## 8 七十秒里已经算过哪些时间 {#room-time}

收到[教室查号离线包](/labs/room-study/room-study.zip)，先打开 `research/reading/room-study-20261211`。`freeze.json` 保存生成前的提示、实际词元序列和预定次序。`development.json` 中 12 次请求有四次触顶，旧程序要求全交付才准进入确认轮，所以 `passed` 为 `false`。

在第一条确认请求之前，作者把这件事写进 `amendment.md`。新入口逐条检查请求身份、预算、响应、评分和停止原因，允许开发轮带着如实记零的触顶进入下一步。`preflight.json` 保存当时的复核。没有加长预算、换题或重试。`confirmation.json` 又保存了 72 次新请求。能继续做研究，也要把这次改动交代给下一位读者。

选确认轮。有人把 69.300 秒的请求时间加在 70.473 秒后面，登记了将近 140 秒。对照色条看一看，同一段等待算了几遍。

<RoomStudy mode="time" />

两个窗口分开计时，加起来约 83.026 秒。它们只覆盖两次采集，没计下载、前置核查与中间的研究工作。测的是客户端经过的时间，功耗和费用仍然未知。

从解压根目录运行以下两行。第一行从输入与响应重算每题的判分，第二行用另一套算法核对，并在解压副本中重写 `crosscheck.json`。请用 Python 3.13，保留原始压缩包。

~~~powershell
python -B labs/118-controlled-comparisons/room-study/replay.py
python -B research/first-edition-review/room-study-crosscheck.py
~~~

试着把 Q01-11 的 `position` 对回 `freeze.json` 的同一条记录，再查原响应 `body` 的 `content` 和 `stop_type`。这能支持[原答案的判分](/zh-cn/labs/controlled-comparisons#room-switch)和[二元补全的边界](/zh-cn/labs/failure-evidence#room-limits)。离线包不含权重，重算也没有重新生成或恢复模型。

<details class="check-question"><summary>记录里有 72 条响应，为什么整轮仍标成未通过？</summary>

收到响应说明能检查返回内容。只有 54 次在上限内正常结束，另 18 次触顶。总开关还要求全部交付。保留 false 才能从原件看出这个差别。

</details>

<details class="check-question"><summary>两份评分一样，能写成两位审阅人投了相同的票吗？</summary>

两份副本交给同一个函数，检查的是同一输入能否得到相同判分。要查函数是否理解了评分要求，还得看错一位数字、引错段号等已知答案，以及独立复算。

</details>

<details class="check-question"><summary>四个线程跑了约七十秒，能登记 280 个 CPU 核秒吗？</summary>

配置的线程数没有告诉你每个线程何时占用 CPU。先记录整窗墙钟时间和线程设置。若研究要比较处理器消耗，还得采集相应进程的 CPU 时间。

</details>
