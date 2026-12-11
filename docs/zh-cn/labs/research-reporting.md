---
id: lab-research-reporting
title: 用真实记录修改一份研究报告
description: 核对13句主张的数值、分母和解释，沿文件位置复查结果，并完成数据、模型与系统说明。
kind: lab
part: 独立研究实验
hardware: "CPU，基于已有实验材料核对报告"
order: 138
prerequisites:
  - id: course-writing-research-reports
    title: 把研究写成别人能质疑、复查和继续的报告
    link: /zh-cn/course/17-independent-research/writing-research-reports
related:
  - lab-assistant-research
  - course-capability-improvement-project
  - course-small-language-model-project
  - course-reading-research-evidence
goals:
  - 从一条主张走到具体源文件、位置和完整分母
  - 在新目录运行标准库数值检查并解释它没有检查的内容
  - 用真实反例改写摘要、结果、局限与下一步
  - 为数据、模型与系统分别提供可使用的说明
code: labs/124-research-reporting/README.md
sources:
  - title: Model Cards for Model Reporting
    url: https://arxiv.org/abs/1810.03993v2
    version: v2，§4与Figure1；文档结构参考，非全文翻译或认证
  - title: Datasheets for Datasets
    url: https://arxiv.org/abs/1803.09010v8
    version: v8，§1.1、§2与§3；数据生命周期的指定范围参考
  - title: NeurIPS Paper Checklist
    url: https://neurips.cc/public/guides/PaperChecklist
    version: 2026-10-21页面，主张、局限、复查、资源与资产指定条目
---

<script setup>
import ProjectWalk from '../../.vitepress/theme/components/ProjectWalk.vue'
</script>

# 用真实记录修改一份研究报告

你有一份损失下降的记录，能否写“模型学会了任务”？有一张证据更齐全的表，能否写“助手回答更准确”？先找到那个尚未被测量的步骤，再决定报告怎样改。

本实验使用三个前序项目的原记录。13句待核句是作者编写的辨错题，包含故意错误的推论，不是模型输出。数值检查和作者讲评分开保存，便于观察“算对”与“说对”之间的距离。

## 1 下载以后，先认清包的范围

下载[Lab124报告练习包](/labs/124-research-reporting/research-reporting-v2.zip)，保留根目录下的`labs`、`docs`与`research`结构，先看`START.txt`。也可单独查看[完整报告示例](/labs/124-research-reporting/report-example-v1.txt)、[三种对象的说明示例](/labs/124-research-reporting/documentation-examples-v1.txt)、[13句待核题](/labs/124-research-reporting/claims-v1.json)、[9份证据的来源锁](/labs/124-research-reporting/source-lock-v1.json)及[下载校验值](/labs/124-research-reporting/SHA256SUMS.txt)。

包中包含9份冻结计算来源，共510939字节；另附7份原字节文档，使历史报告的相对文档链接能打开。原记录保留当时路径与运行身份，不会改成你的电脑目录。伴随指南描述的完整训练与模型执行仍需原Lab的数据、代码与环境，本包提供的是报告复查入口。

论文PDF、上游原文、TinyStories正文、预训练权重、依赖、音频和字体均不在包中。根目录许可及来源说明原样保留。SHA核对字节，不是数字签名，也不自动判断材料是否允许重新分发。

## 2 在新目录运行一次标准库检查

需要已有Python 3.10或更新版本，不需要安装第三方包。从解压根目录执行：

```sh
python -B -X utf8 labs/124-research-reporting/reporting_v1.py --out labs/runs/my-report-check
```

`--out`指定尚不存在的新目录。程序先核9份源记录，再比较题目中的声明数值，输出`report.json`、当次程序和题目副本。原版13题应得到10个`matched`、2个`mismatch`、1个`not_checked`，所有语义状态都是`not_evaluated`。

退出 0 表示检查运行完了。原题 C07 用了错误分区的差值，C10 把 `null` 写成 0，两个数值不符都在预期内。原程序会拒绝来源摘要不符、重复 JSON 键和已有的输出目录。对数字也要看检查范围。若溢出的浮点数只在未使用的附加字段里，旧入口可能仍会成功退出。下面的补充程序覆盖这种情况。

## 3 从11.11个百分点走回18道题

先打开输出的`facts.all_evidence_pp`：算式是`100*(16/18-14/18)`。它的`references`给出来源ID、JSON Pointer和原值。再从`source-lock-v1.json`找到冻结文件以及仓库原路径与父提交。

`/metrics/4/all_required_count`表示`metrics`列表中第5项的字段。不要只看列表下标，还要确认该行是`split=all`、`policy=atomic`。换成确认分区，分子为9与11，分母12，差值才是16.67个百分点。

更进一步，可以从`evidence-v1/questions.jsonl`取每条的`required_ids`与`retained_ids`，重新做交集。全部指定段都在才记完整；原因未知题的完整字段保留null。两种政策均覆盖32/36个指定段，但P01/P04各少一段、P05/P06各多一段，合计抵消不代表每题相同。

到[课程的分母互动](/zh-cn/course/17-independent-research/writing-research-reports)切换开发、确认与合并，再比较完整题、合并段落与逐题平均。原记录不变，改变的是所问的问题。

## 4 让机械检查通过，再指出结论错在哪里

复制`claims-v1.json`为`my-claims.json`，只修改C06的中文末尾，加上“因此所有自然课堂都更可靠”，保持`probes`不变，再运行到另一个新目录：

```sh
python -B -X utf8 labs/124-research-reporting/reporting_v1.py --cases my-claims.json --out labs/runs/my-edited-report
```

程序仍会匹配原数值，因为它没有解析新增的中文推论。这个副本保留 C06 的四项检查。原 C12 也把材料覆盖推广成回答质量，但它只保留了百分点差这一项。请用 `AUTHOR-REVIEW-V1.md` 查作者的讲评。

### 4.1 同时核对文字和程序收到的值 {#edits-reader}

下载[改句子练习包](/labs/claim-edits/claim-edits.zip)和[校验值](/labs/claim-edits/SHA256SUMS.txt)。单独解压到新目录，进入能看见 `labs` 的那一层。包里已经带上原题、九份来源和原检查器。用 Python 3.10 或以上版本的标准库运行。

~~~powershell
python -B -X utf8 labs/124-research-reporting/compare_claims.py --out my-edits
~~~

打开 `my-edits/comparison.json`。每种改法都会重查原 13 题，汇总只列出这次关注的一句。先找 `wrong_text_number` 和 `wrong_probe`，再到[课上的预测练习](/zh-cn/course/17-independent-research/writing-research-reports#claim-edits)对照数字是写在中文里，还是写在 `expected` 里。

对 C10，先看 `fix_probe_only`。把保持率的期望从 0 改成 `null`，程序已经能对上记录，句子却仍说保持率是 0。再看 `fix_both`，文字也说明了分母是零，保持率没有定义。下面这条命令检查后一个副本，报告仍保留另外 12 句的结果。

~~~powershell
python -B -X utf8 labs/124-research-reporting/check_claims.py --cases my-edits/fix_both/input.json --out my-check
~~~

新增入口会先检查整个题目文件的数字、题号和检查项结构，再把同一份输入交给原有的数值检查程序。比如把 `1e9999` 放在附加字段里，读成普通浮点数时会溢出，新入口会停止。数值通过后仍要自己查句子写的是哪批题、哪种结果、能推广到哪里。

试着审一句“这套分流方法更准”。[两条分支各自的平均分](/zh-cn/models/gpt5-routing#conditional-route)提醒你先核每条路接到哪些题。对照[十六份答卷的计数](/zh-cn/papers/o1-learning-to-reason#four-ballots)再问一次，一道题试了多次，写进报告的是单次结果、投票结果，还是只要一次成功就给分？把计分单位补齐再比较。

## 5 写出自己的完整报告

`REPORT-EXAMPLE-V1.md`给出一份从摘要到后续问题的完成示例。它包含问题、冻结方法、开发/确认/合并结果、局部反例、资源边界、替代解释与复查入口。请用自己的项目重新写，不要只替换标题。

先提交一页主报告：用五句话概括问题、条件、结果、限制和下一步；列一张带分母的结果表；选一个与总趋势不同的例子；给出一项能区分当前解释的新检查。核心方法必须在正文解释清楚，详细命令和文件表可以放附录。

例如，两个去重输入完全相同，应先解决处理差异，而不是盲目追加训练。损失下降但生成全为格式失败，应回看原输出和评分层次，而不是直接宣布能力提高。模型没有回答结果时，材料覆盖再好也只能支持材料层面的结论。

## 6 给数据、模型和系统分别写说明

`DOCUMENTATION-EXAMPLES-V1.md`提供三个已填写的例子。数据说明写父组、来源、处理、缺失、分区和更正方式；模型说明写实际结构、训练、用途与评价；系统说明写模型前后的权限、检索、评审、保存与恢复边界。

本例的材料由作者构造，不是真实学生记录；CPU微型模型不是公开Qwen权重；作者错误断言即使附真实引文也不能变成有充分依据。迁移到自己的项目时，这些对象信息必须重新填写。未知训练来源、缺测峰值、未承诺维护期限都保留实际状态，不因模板有格子就猜一个答案。

## 7 交付前，让另一位读者能提出具体异议

交出主报告、主张表、冻结来源、实际命令、输出、失败记录、适用许可和未完成清单。明确哪条命令仅核算术，哪条能重做处理，哪些完整模型实验只有设计。Lab124本身是文件与算术工作，增加GPU不会替你判断中文推论。

检查者应能指出“这个分母用了确认集”“这条引文不支持因果解释”或“这个参数算式不等于峰值”。若检查脚本有错，保留旧源和失败，另写修正版与新结果；原实验不应被悄悄改成迎合检查。能够沿证据修改结论，才让下一项研究真正接得上。

## 8 无依据作答为零，答对了几题 {#zero-unsupported}

报告中的 C05 给了一个看似让人放心的数字。固定状态 `full-17081` 的新验证题里，资料不足时无依据作答率为 0。你会在这句话后面加上“模型已经会拒答”吗？

先看一道原题。表里有 `dune = 24`、`fern = 46`，要求把 dune 和 elm 相加。elm 没给。合格回答需要正常结束，明确报告资料不足，并将值写作 `null`。拿 24 当和数，属于格式合格却没有依据的作答。连规定格式都没写完，评分程序会更早把它分到其他类。

<ProjectWalk mode="review" />

保留“原回答”时，16 份中有 5 份未正常结束，11 份格式错误。既没有一份走到“无依据作答”，也没有一份正确报告不足。切到“填写 24”，无依据作答增加了一次。再换成“明确缺值”，这一份成功了。除第一项外，全是手写评分对照，没有追加模型请求。

可以把 C05 改写为“在这 16 道资料不足的新验证题上，该模型没有交付一份格式合格的完整回答。无依据作答计数和正确报告不足计数均为零。” 把这句和“模型已经会拒答”并排看，哪一句能让下一位读者重建同一张统计表？

下载[综合项目复算包](/labs/project-walk/project-walk.zip)，解压后在能看到 `labs` 的目录运行。只需 Python 3.12 或更新版本，程序会先重判全部 1120 份存档，再对其中一份做四种替换。

~~~powershell
python -B -X utf8 labs/124-research-reporting/project-walk/walk.py --part review
~~~

<details class="check-question"><summary>把缺少的数写成 0，程序会当作主动报告不足吗？</summary>

不会。选择“零代替空值”，这份回答带着报告不足的状态，却给了整数。约定要求这里是空值，程序先把它记作格式错误。

</details>

<details class="check-question"><summary>两份文字一模一样，为什么一份正确，另一份未结束？</summary>

选择“明确缺值”和“缺值但未结束”对读。前者正常收到了结束标记，后者没有。这套评测先核交付是否完整，再解释里面写了什么。

</details>

<details class="check-question"><summary>无依据作答率都是 0，怎样分清两次结果？</summary>

原记录 5 份未结束、11 份格式错误、正确报告不足 0 份。代入一份合格回答后，未结束仍为 5，格式错误变成 10，正确报告不足变为 1。两边无依据作答率仍是 0/16。

</details>
