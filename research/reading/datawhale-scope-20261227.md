# 同一份作业出现在两个目录，要算几次

在[固定的 29 个仓库](../datawhale-repos.json)里，按作业和练习的文件名规则找到 251 个路径。另有 544 个 Notebook，其中 31 个同时符合前一项。两个列表合起来是 764 条路径。作业文件夹下也可能有多个版本、解题程序和辅助材料，不能据此说读完了 764 道题。

## 旧表只写着“部分”，后来读到了哪里

2026-12-30。用[本地查询程序](datawhale-sparse-20261230.py)查询，旧状态保留在 `status`，后来的证据列在 `later.records`。每条有笔记、所查材料、行号或文件内位置和查阅范围。另有两份作业的近期复核在 `companion`。例如找 [GAIA 提交表单](gaia-form-20261228.md)，能看到原图只露出提示左半段。后来的示例脚本与公开说明可互相对照，但无法补出当时屏幕外的内容。

```powershell
python -B -X utf8 research/reading/datawhale-sparse-20261230.py --find datawhalechina/hello-agents docs/images/12-figures/12-4.png
python -B -X utf8 research/reading/datawhale-sparse-20261230.py --partial
python -B -X utf8 research/reading/datawhale-sparse-20261230.py --verify-sources .references
```

前两条从本地 Git 取固定记录，不要求展开上游材料。第三条仅在保留上游快照的作者库运行。可重复指定目录，查到多份时每份都须吻合。校验读取文件字节，不执行上游脚本。没有原件时不会给出通过结论。

[补查对应程序](datawhale-followups-20261230.py)以作者 `93c1ff413` 为截止位置。复算时旧表 34 份输入中有 15 份按需取自 Git。这和旧表中只剩部分阅读记录的 15 个上游路径是两组不同的文件。逐项核过以下对应关系。

- 旧表的 15 个路径有 45 处旧记录。八个路径接到后续分文件行，另七个用[图像、PDF 和播放记录](visible-and-sent-20261228.md)中的具体位置。PDF 的整页阅读情况另见[600 页实际范围](language-base-pdf-final-scope.md)。
- 七份后补台账有 31 行，其中 18 行是局部补查，13 行写有全文范围。后者的 11 个路径在旧表已经有全文记录。另两个是[分块实验结果表](rag-chunk-order-20261228.md)。不能把它们当作两篇新教程。第五章的[练习工作流](companion-flow-20261228.md)也只有一个 ZIP 路径。
- 合并得到 37 个不同的原件路径。一次查询这 37 个路径，核对本地快照共 79,849,824 字节。每项对照固定仓库、提交、完整路径、字节数、Git 文件对象号和 SHA-256。对两张 CSV 和一份 ZIP 按固定版本补齐本地快照，未提交上游文件。七项测试包含同名异版、行号错误、状态变动和两份副本内容不同等情形。

下表及其“部分”列继续描述原有时间点。后补行不给旧表重新定级。

## 先找路径，再看笔记

[核对程序](datawhale-scope-20261227.py)以作者提交 `574b1d4a58bd96c2546300ab5d071a6eea88dde4` 为准。对当时 research/reading 第一层的 1,394 份 JSONL，逐行核对仓库、上游提交号和文件路径。只有这三项吻合且带有指定状态、阅读范围的记录才进入下表。对于全文行，还检查是否有观察或三项具体笔记。两处都有长度或文件摘要时逐项核对。未在旧行提供的标识不予补造。程序不根据文件大小、下载记录或语法检查授予阅读状态。

符合条件的 7,725 行落到 7,539 个路径。168 个路径登记过多次，含七处由部分记录与其他状态并存的情况。查询保留全部行号，表内只取一次，已另有明确状态的七处不重复计入部分。若有互相矛盾的两种终态则停止。各仓库的结果和只留下部分记录的路径列在[汇总文件](../manifests/datawhale-scope-20261227.json)。

| 固定目录中的文件 | 全文 | 版本或重复 | 非教程或辅助项 | 部分 | 未匹配直接记录 | 路径数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Markdown、RST、两类文字导出稿、Python、Shell、PDF | 2,617 | 2,021 | 1,203 | 1 | 65 | 5,907 |
| Notebook | 517 | 11 | 16 | 0 | 0 | 544 |
| 其余文件 | 823 | 26 | 290 | 14 | 7,830 | 8,983 |
| 合计 | 3,957 | 2,058 | 1,509 | 15 | 7,895 | 15,434 |

- [正文与代码](datawhale-texts-20261227.md)中 65 个导出稿已经和同仓库源稿逐字节核过。程序复核了相同的 Git 文件对象号，未把它们算成第二次全文。唯一部分记录为 [600 页测试版](language-base-pdf-final-scope.md)，保留裁切、黑图等限制。
- [Notebook 与作业](datawhale-notebooks-20261227.md)的路径集合、逐项分类和交集均已重新核对。表内 16 项包含 15 个非教程标记及一个检查过来源的辅助项。作业文件名规则也会漏掉没有这些字样的练习，正文中的题目仍须回到对应篇章核查。
- [配套材料](datawhale-supplements-20261227.md)包括数据、网页和图片。14 个部分路径含两份练习配置与数据、十二份图像文件。大部分未直接匹配的文件为图片，另有[生成网页](datawhale-sites-20261227-review.md)等按组核查的材料，不能换算成未读篇数。[两篇正文关联的 13 个组件和语言文件](teaching-panels-20261227.md)在本表各计一次。
- [数学教程的十二份补读](datawhale-entries-20261227-math.md)单列。原先登记为导语、书目等类别的路径保留原标记。查这些路径时也可看到补读入口。

2026-12-30 另核两份练习材料。[系统作业的依赖条件](diy-platform-20261230.md)区分固定版本行、环境条件及候选发行文件。[缩放作业的分词器和验证循环](scaling-batch-20261230.md)确认消融目录与缩放目录的分词器为同一文件，另复算验证集的计分。下方查询结果的 `companion` 字段会给出对应补查的路径与范围。保留原记录中的部分标记，不把程序遍历哈希或词表计作人工通读。

## 工作区里没有大清单时怎样查

2026-12-30。在作者库按需检出后，原程序直接打开已收起的清单会报文件不存在。可以运行下面这条命令，多个路径能在一次核对中查完。需要本地仍保留私有作者历史。

```sh
python -B -X utf8 research/reading/datawhale-sparse-20261230.py --find datawhalechina/diy-llm coursework/assignment2-systems/src/cs336_basics/optimizer.py --find datawhalechina/llm-algo-leetcode 00_Prerequisites/11_PyTorch_Optimizers_and_Loss.ipynb
```

[按需查询](datawhale-sparse-20261230.py)沿用原统计程序和它指定的提交。对每份输入先核索引对象和当时的文件标识。文件仍在时直接比较内容，只有缺失且索引中明确标为按需省略的文件才从本地 Git 对象取值。遇到未登记的缺失、改动、链接或版本差异就停下。[三组文件状态测试](datawhale-sparse-20261230-test.py)覆盖这些区别。程序没有取回上游快照，也不把隐藏的清单写入磁盘。

本次 34 份输入与对照表中 15 份已收起。15,434 条路径、7,725 行对应记录和 7,539 个直接匹配路径复算后，汇总与作者 `144781523` 保存的文件逐字节相同，SHA-256 为 `008cb55feef986caf2536d6f9f84cce68bb889100388123b05ae7b74392ae6b1`。核到两份同名优化器文件、一个 Notebook 和下方两个示例。查询不存在的路径会报错。本次改动只提供查询入口，历史阅读状态保持原样。

## 查一个文件

在保留上述私有作者提交和对应清单的工作区执行。无需另存上游快照或启动课程程序。第一条重新统计并逐字节比较结果文件。第二条给出数学练习入口的上游版本、原记录行号与后补笔记。第三条用导出稿找到源稿。

```powershell
python -B -X utf8 research/reading/datawhale-scope-20261227.py
python -B -X utf8 research/reading/datawhale-scope-20261227.py --find datawhalechina/math-for-ai docs/ch1/ch1_3.md
python -B -X utf8 research/reading/datawhale-scope-20261227.py --find datawhalechina/thorough-pytorch docs/_sources/index.md.txt
```

已实查以上两条路径，以及一个部分选读的系统作业依赖表、一份全文组件。不存在的路径会报错。此次核对未重读所有文件，无新增阅读数。老版 [progress-summary.json](progress-summary.json) 的 2,807 个路径来自不同范围和时间，不能与本表相减计算进度。[外站课表原件](foundations-external-access.md)也不在本表中。
