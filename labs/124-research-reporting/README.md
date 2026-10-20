# Lab124：让报告里的每句话找得到依据

你有一张数字正确的表，仍然可能写出错误的结论。本实验用三个已经完成有限检查的项目，练习把数值、解释、研究对象和未完成工作写在同一句话里。

先读[完整报告示例](REPORT-EXAMPLE-V1.md)，再读[数据、模型与系统说明示例](DOCUMENTATION-EXAMPLES-V1.md)。`claims-v1.json`中的13句话是作者编写的辨错题，其中有故意夸大的表述，不是模型生成或研究结论。尝试逐句改写后，才打开[作者讲评](AUTHOR-REVIEW-V1.md)。

## 1. 运行一次机械检查

在本目录执行，Python 3.10或更新版本即可，只用标准库：

```sh
python reporting_v1.py --out results/my-first-check
```

输出目录必须不存在。程序先核对9份冻结文件的字节数和SHA，再从指定JSON位置读数、计算两个分区的百分点变化，最后把你的声明数值与计算值比较。当前作者题目应得到13句，其中10句`matched`、2句`mismatch`、1句`not_checked`；所有句子的`semantic_status`始终是`not_evaluated`。

退出0表示程序完成检查，不表示13句话都正确。`mismatch`是辨错结果；文件损坏、无效JSON或已有输出目录则以非0退出。原版实际输出在`results/mechanical-v1/`，不要覆盖它。

## 2. 沿一条数值走到原记录

打开`results/my-first-check/report.json`，找`facts.all_evidence_pp`。`references`记录来源ID、JSON Pointer路径和采用值。例如`/metrics/4/all_required_count`表示先进入`metrics`列表，再读第5项中的该字段；列表从0计数。

`source-lock-v1.json`把来源ID接到`evidence-v1/`里的原字节副本及其仓库原路径、父提交和SHA。原来的实验目录还保留更细的榜单、输出与审计，本包只冻结本课所需记录，不能称为三个项目的完整复现包。摘要指向的上游文件也不会因为列在JSON中就自动包含在本包。

读数链是：中文句子 → 明示的`probes` → 固定算式 → 文件内位置 → 校验后的源记录。这里没有自动从中文提取事实。若句子变了但`probes`没变，检查可能完全不变。

## 3. 亲手制造两种错误

复制`claims-v1.json`为自己的文件，不修改冻结记录。把C06的数值探针改成16.66666666666667，再运行：

```sh
python reporting_v1.py --cases my-claims.json --out results/my-edited-check
```

这次会发现用了确认分区12题的变化来描述全部18题。然后恢复数值，只在中文末尾加“所以自然课堂都更可靠”。机械状态仍会相符；该句的对象、指标和推广范围却改变了。比较C06与C12就是这个练习。

还可把C10的预期从0改为null。修正的是“分母不存在时如何记录”，没有把旧任务做对。不要把未知模型结果null改成0；那会凭空制造一次质量测量。

## 4. 自己写一份可质疑的报告

选择一个项目，提交一页主报告、一张主张表和相应证据索引。主报告应包含具体问题、对照、已执行范围、带分母的结果、一个局部反例、一个仍成立的替代解释，以及下一项能区分解释的检查。

不要只填“局限很多”。例如“确认只有4个父材料组，组内多题共享来源”会影响怎样计算不确定性；“没有真实模型回答”则直接限制能否声称回答更准确。两者需要不同的下一步。

本实验的CPU工作是文件读取和算术。增加GPU不会让中文推论自动成立，也不需要重新训练前三个项目。若选择执行新模型研究，沿原项目的冻结协议、完整分母和CPU至多GPU指南，单独建新版本与结果目录。

## 5. 文件与来源

| 文件 | 用途 |
| --- | --- |
| `source-lock-v1.json`、`evidence-v1/` | 9份旧结果/协议/报告的原字节副本，510939字节 |
| `claims-v1.json` | 13句作者辨错题及明示数值探针 |
| `reporting_v1.py` | 固定来源、类型、算式检查，无模型调用 |
| `AUTHOR-REVIEW-V1.md` | 单独撰写的教学解释，程序不读取 |
| `REPORT-EXAMPLE-V1.md` | 从摘要到方法、结果、局限的完成示例 |
| `DOCUMENTATION-EXAMPLES-V1.md` | 已填好的数据、模型、系统说明及可复用提纲 |

本目录新增程序、题目和讲解由本项目编写。项目许可见[许可证](../../LICENSE.md)，第三方边界见[来源与修改说明](../../THIRD_PARTY_NOTICES.md)。本实验不分发论文PDF、TinyStories原文、预训练权重、处理器依赖、音频和字体；上游材料没有被本项目重新授权。

文档结构参考[Model Cards v2，§4](https://arxiv.org/abs/1810.03993v2)和[Datasheets v8，§1.1、§2–3](https://arxiv.org/abs/1803.09010v8)指定章节：前者帮助说明模型用途和评价条件，后者帮助追踪数据生命周期。这里的示例是对本项目实际对象的原创说明，不是论文问卷的全文翻译，也不是认证。另参考[NeurIPS Paper Checklist](https://neurips.cc/public/guides/PaperChecklist)关于主张、局限、复查入口、资源和资产版本的条目，实际阅读范围记录在研究台账。

## 正式课程与伴随文档

继续阅读[完整课程](../../docs/zh-cn/course/17-independent-research/writing-research-reports.md)和[实验页](../../docs/zh-cn/labs/research-reporting.md)。网页两处互动分别展示13句核对与同一批材料的不同分母；数值匹配不会自动判断中文推论。

为让三份历史报告的相对Markdown链接可读，evidence-v1另附7份原字节伴随文档，来源与SHA在companion-lock-v1.json。原9份计算来源及source-lock-v1.json保持不变。伴随指南中提到的完整训练/模型命令需要各原Lab的代码、数据和环境；本包只支持本课标准库报告检查，不包含前三个项目全部可执行依赖。

原字节伴随文档保留冻结时版本。其中PUBLIC-RESEARCH-v1.md旧表没有单列LoRA适配器权重4A；完整常驻数组应为4P+16A。当前Lab122运行说明已补齐这一行。这个更正不改变本课九份计算来源、七份伴随原件、13句数值检查或任何模型结果。
