# Llama 4 / Herd 两稿交接

2026-09-20，`/root/olmo_lab_review`。本批完成两篇新正文、公式/代码/算术/链接检查及实际来源范围记录；未并站、构建、浏览器验收、commit、push或部署。其余六篇Llama稿与实验沿此前交接，本批没有修改。

## 最终稿

| 稿件 | ID / order | UTF-8字节 | 公式 / 完整详解 | SHA256 |
|---|---|---:|---:|---|
| `research/reading/llama-drafts/models/llama-4.md` | `model-llama-4` / 118 | 24963 | 76 / 6 | `d4dfab6ed6b0da6ede8a63c6dbad12243193d818e64e6d94361eea924276921f` |
| `research/reading/llama-drafts/papers/llama-3.md` | `paper-llama-3` / 127 | 24581 | 42 / 6 | `a733703876085c9d225588c7188c8dd1fa77ed9a8bec71eaa7ceed9134283ebb` |

Llama4正文：型号及来源边界→top-k sigmoid输入门→非线性反例→逻辑稀疏/实际计算→42/18和48/18参数账→权重与KV条件容量→分块/NoPE/Q倍率→图像重排与接入→训练/后训练→长上下文和评测协议→可行小实验。没有把共享实验0.25x、通用args或反例尺寸写成正式型号配置。

Herd正文：明确3.1研究对象→表3/GQA/KV→数据比例与40B试验→样本与token占比→IsoFLOPs的N定义与两阶段预测→四维并行和token批量→长文阶段→RM/RS/SFT/DPO+NLL与格式mask→代码执行反馈→标签扰动→FP8副本条件→视觉/视频/语音不同接入→学习助手可缩小验证的方案。

## 实际检查

程序：`research/llama-final-drafts-check.py`。最终结果：`research/reading/llama-final-validation-v3/validation.json`，并保留真实stdout/stderr。执行命令：

```powershell
.venv/Scripts/python.exe -B -X utf8 research/llama-final-drafts-check.py --output-dir research/reading/llama-final-validation-v3
```

输出目录只接受新的 `research/reading/llama-final-*` 目录，拒绝覆盖。v1/v2为修订过程的已通过检查，保留；最终使用v3及上述SHA。

- 实际MarkdownIt加站点相同KaTeX插件和 `checkMathOutput` 渲染：118个公式全部渲染，与独立分隔符扫描计数一致；没有仅凭正则“公式存在”判通过。
- 两稿各6个完整`details`解答；frontmatter和正文的内部链接，要么已有页面存在，要么属于这批明确计划接入的8个Llama页。没有把未来路径误判成已经上线。
- GitHub固定源码路径在本地冻结快照存在；引用类/函数通过AST定位实际符号。此检查不等于对每个公网URL重新发HTTP请求。
- 唯一正文Python代码块实际执行：输入门`0.731059`，输出门`1.761594`，逐字匹配公布输出。Herd稿没有Python代码块。
- 用CPU实际执行固定 `vision/embedding.py` 的AST提取纯函数 `pixel_shuffle_op`（36—47行），输入[1,4,4,2]得到[1,2,2,8]；排序后元素逐一相同。只执行这段重排函数，没有导入整套上游视觉模型、CUDA或checkpoint。
- 重新计算本次采用的新算例：sigmoid0.7720635494；42/18与48/18局部参数公式；BF16/理想INT4的GB/GiB；Q倍率边界；块可见集；累计NLL1.2；8B/128K条件KV16GiB；长样本token占比4.9579435%；预算4倍的2.1052623/1.9000008倍率；16384卡及16777216token；DPO对数优势增加0.8109302但chosen NLL增加0.2876821。
- Lab45/46本批不重复跑完整实验。正文引用此前真实 `reference-v2.json` 和修补检查，详见 `llama-resume-repair-handoff.md`。

执行环境Python3.12.10，PyTorch2.8.0+cpu。所有数值分清：官方报告结果、条件估算、原创小张量结果。没有大模型推理/训练实测、没有云GPU费用。

## 研究与审校边界

实际原文范围、图像范围、源码范围、继承来源及修订理由详见 `research/reading/llama-final-primary-checks.md`。本批回读Herd固定原文字页18页与3张PNG、Llama4选定博客正文/卡片和使用到的源码；未把既有51源244页记录算成自己再次全文阅读。

root对Llama4稿的两处源码显示名反馈已修正，并加入真实符号核验；作者原页核查还修正Herd图/章节定位和20%分母。两稿当前不需要扩展实验即可进入root整批审查与接入。

剩余事项由root统一处理：两篇最终独立审阅、8页接入、课程互链、站点构建/搜索/导航/公式/移动端验收以及私有备份。当前118公式通过只代表本批静态渲染通过，不冒称全站已验收。交接后暂停对本批稿件与记录的写入，若root有具体修订再继续。
