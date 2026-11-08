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

退出0表示这次检查完成，不是所有结论正确。原题C07用了错误分区的差值，C10把null写成0，出现两个数值不符是预期结果。文件损坏、重复JSON键、非有限数值或已有输出目录会拒绝执行；不要删旧输出来隐藏一次失败。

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

程序仍会匹配原数值，因为它没有解析新增的中文推论。原C12就是这样一个练习：材料范围扩大了，材料覆盖换成了回答质量，执行状态却没有新增证据。打开`AUTHOR-REVIEW-V1.md`对照作者解释；它不是程序自动产生的语义分数，也没有外部独立审阅身份。

再把C10的条件保留率预期从0改为null。它修正的是基线正确分母为0时的记录方式，没有让模型答对新的题。把缺测模型结果改成0，会制造不存在的质量测量。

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
