# 从课程页找回审校依据

2026-12-28 [十五篇补查](paper-trace-20261228.md)已覆盖余下 15 篇。至作者 `9ce88fadc`，[后改与版本核对](paper-layout-20261228.md)衔接所有 62 篇带读、24 页实验的补查，6 节主线见下文。旧索引未直接匹配项现无待追溯页。上下两次检索处理了不同版本，其余技术核查继续按首版范围进行。

2026-12-28 [课程采样、重复成功与尾部概率](sampling-coverage-20261228.md)再补三篇。[版本程序](sampling-search-20261228-versions.py)用 `--remaining` 列余项。旧清单原有 62 篇带读、24 页实验未命中，已追到 47 篇与 24 页，余 15 篇。Lab130 的更正另计，其旧记录不重复算一页。

2026-12-28 [11 篇带读及检索](reading-weights-20261228.md)核对 66 道自查题、12 段新增正文与一个交互。旧缺口中的 62 篇带读已追到 44 篇，24 页实验已追到 24 页。运行 `python -B -X utf8 research/first-edition-review/reading-weights-20261228-versions.py --remaining` 列余下 18 篇。

2026-12-28 [补查实验](experiment-entries-20261228.md)与[五篇带读](length-review-20261228.md)分别补 5 项。以原 62 篇带读、24 个实验页的缺口为分母，已追到 33 篇和 24 页。用 `python -B -X utf8 research/first-edition-review/length-review-20261228-versions.py --remaining` 查看还需追溯的 29 篇。范围不含全书其他审稿结论。

2026-12-28 [文章与交互](selection-units-20261228.md)、[证明与计票](branch-counts-20261228.md)新补 7 篇带读、2 个实验。[构建后的参考配对](voice-pairs-20261228.md)再补 1 个实验。对原 62 篇和 24 个实验页，累计追到补查记录的有 28 篇、19 页。用 `python -B -X utf8 research/first-edition-review/voice-pairs-20261228-versions.py --remaining` 查看余下 34 篇、5 页。新的[站点记录](selection-site-20261228.md)固定在 Lab143 改字之前。

2026-12-28 [后续版本核对](paired-versions-20261228.py)再接三份补查记录，逐页对照原索引与私有作者 `b3be711c3`。累计 21 篇带读、16 个实验页，22 页当时仍为原文，另 15 页有修订。用 `python -B -X utf8 research/first-edition-review/paired-versions-20261228.py --remaining` 列出待回查的 41 篇带读与 8 个实验页。随后[七页补写](seven-passages-20261228.md)另计，保留各阶段输入。

2026-12-28 用[版本对照程序](page-notes-followup-20261228.py)把九份补查记录中的正文摘要逐一对回本索引与作者提交 `d8f3ee9db`。补查的 12 篇带读和 8 个实验页中，11 份正文未变，另 9 份随后改过。库存页的新版摘要与[库存及同传预演](endpoints-site-20261228.md)吻合，其余八页与[视觉评测预演](visual-scoring-site-20261228.md)吻合。此处只核版本，各篇的阅读和实验范围见对应笔记。保留下表原始计数，运行 `python -B -X utf8 research/first-edition-review/page-notes-followup-20261228.py --remaining` 可列出仍需追溯笔记的 50 篇带读和 16 个实验页。

[小索引](page-notes-20261227.json)固定在作者 `8c338fe4a45e65bb25ebebfa406c66bdd781e636`。用来定位旧笔记，不给正文签发通过结论。阅读记录按[逐文件查询](../reading/datawhale-scope-20261227.md)另查。

| 正文 | 本版文件摘要 | 只找到旧版摘要或旧版摘要加路径 | 只有路径 | 未直接命中 |
| --- | ---: | ---: | ---: | ---: |
| 课程 | 3 | 95 | 76 | 6 |
| 模型 | 0 | 0 | 103 | 0 |
| 带读 | 0 | 4 | 86 | 62 |
| 实验 | 0 | 7 | 86 | 24 |
| 资源指南 | 0 | 0 | 1 | 0 |

[程序](page-notes-20261227.py)从该次的目录取出 553 页正文，排除导航。按当前路径回查 1,852 个版本，核对每条路径最新记录确实等于该次提交的文件。再检查当时的 2,758 份维护 Markdown，范围为研究根目录、reading、first-edition-review 及名称匹配程序列举的审校、验证等模式的文件，去掉四份总入口。程序直接读取 Git 对象，不展开历史副本。

检索规则为完整 Git 文件标识、文件内容 SHA-256 或带目录及 .md 后缀的路径。数字课号、标题、变更说明、迁移前的路径、只写文件名以及记录在 JSON 里的证据都可能漏掉。即便摘要相符，也可能只是下载、目录或排版检查。需要读原笔记里的检查范围和发现，再对照后续修改。例如第 103 课等未直接命中的内容还有[第一编按题目记的材料](part01-exit-tasks.md)。

按正文目录路径查询全部匹配行，或列举未命中项。需要作者历史。不要把私有作者版本标识当作独立读者版本。

```powershell
python -B -X utf8 research/first-edition-review/page-notes-20261227.py --find course/01-understanding-models/evidence-and-evaluation
python -B -X utf8 research/first-edition-review/page-notes-20261227.py --list none
```

默认重算并核对随附结果。每行依次为匹配类别、正文内容 SHA-256、命中的文件行与版本组合数，有线索时另附 leads 中的文件键和行号。命令行输出对应的作者提交与文件对象。只命中路径时两者记为短横线。matchDigest 对全部有序匹配计算，包含记录路径、行号和版本。索引只留一条引路信息，优先选对应较新正文的记录。

在此基线之后，六篇缺少直接匹配的课程已逐篇复读。第 103、104、106、108 课见[开篇算例](opening-cases-20261227.md)，第 403、1001 课见[两个求导对照](two-gradients-20261227.md)。新记录不回填旧版统计。带读和实验的 62、24 项应继续按标题、课号、固定材料与原审校记录逐一查对。
