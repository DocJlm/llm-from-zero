# 从空仓库恢复主分支，再逐次核对目录

2026-12-26。检查范围固定到私有主分支 `f25b6793a`。举一个直接影响发布的例子。[七个旧来源字段](reference-queries-20261214.md)所在的六份文件在 `3ee8ac6cc` 已经过滤。检出本次末版，看不到那六份原样的文件。但前 1,704 次提交都至少保留着其中一份。只检查最新目录，会漏掉这些旧内容。

## 实际恢复了什么

在项目以外新建本机目录，只给当前账户、系统和管理员组访问权限。核对过权限继承设置。写出单一的 `refs/heads/main`，从空的裸仓库检查前置条件并导入，按原标识查回末次提交。从导出到读回，两次计算的备份 SHA-256 一致。按 [Git 对 bundle 的说明](https://git-scm.com/docs/git-bundle)检查前置条件，另在恢复仓库实际执行了 [git fsck 的严格检查](https://git-scm.com/docs/git-fsck)。恢复仓库不使用共享对象目录、硬链接、远端或浅历史。

| 对照内容 | [独立恢复结果](history-recovery-20261226.json) |
| --- | --- |
| 备份文件 | 10,466,895,094 字节，一个分支，无前置提交 |
| 恢复后的对象目录 | 三个文件，共 10,471,599,192 字节 |
| 父子关系 | 1,735 次提交，单链，根为 `2f0548c9a` |
| 全部可达对象 | 106,128 个文件对象、24,179 个目录对象、1,735 个提交对象。两端按标识排序后的类型与大小逐项相同，恢复端没有多余对象 |
| 末次提交 | 125,126 个文件位置，路径、模式、对象标识组成的清单一致 |

这是该固定提交所能到达的 Git 历史。没有备份未跟踪文件、其他设备、工作区外的素材、个人配置、平台设置、议题或部署状态。后续提交仍按原约定单独推送到私有仓库。这里没有新建远端或更改公开状态。

## 哪些副本会随历史保留

[读取程序](history-presence-20261226.py)在恢复副本里逐个读文件和提交对象，重算 Git 标识。按文件名或数据特征识别 ZIP 和 tar，包含嵌套项。累计读 473,610 个成员位置。同一文件在不同压缩包里出现会分别计数。检查已知账户目录的斜线、反斜线及转义形式，包含字节串和两种字节序的 UTF-16。对录音与旧来源记录按长度、完整 SHA-256 配对。没有识别重编码的语音、图片上的文字或未知形式的参数，也没有重新进行[所有字段的语义分类](history-fields-20261215.md)。

[回放程序](history-snapshots-20261226.py)从空目录按顺序应用每一次增加、修改和删除。核对旧值、文件模式、完整末版目录和全部可达文件对象。反例包括一个包里有两段音频、文件先删后加、不同路径共用同一对象和填错修改前标识。原仓库额外导出的变更序列与恢复端逐字节摘要相同。

| 匹配对象 | 含至少一处的提交 | 末版位置 | 只在更早版本出现的文件对象 |
| --- | ---: | ---: | ---: |
| 已知本机目录 | 1,509 | 1,324 | 212 |
| 过滤前的六个来源文件 | 1,704 | 0 | 6 |
| 两段原声之一 | 1,275 | 11 | 0 |
| 三类合并去重 | 1,735 | 1,335 | 218 |

[逐类结果](history-snapshots-20261226.json)中，两段录音各走到 6 个位置，共享一个 ZIP，故合计 11。音频是否可公开分发仍见[原核对](huihui-distribution.md)。另有两个带 ZIP 文件头的已知损坏样例，分别是 Lab110 的 `fixture-truncated.npz` 和 Lab113 的 `deliberately-corrupted.pt`。只查到外层字节，未把它们记为可完整解包，未运行模型反序列化。

## 在仓库外试改，原件仍按原始标识读取

[旧文件检查](ancestor-copies-20261226.py)生成并重新读回 [218 份替代内容](ancestor-copies-20261226.json)。没有逐字复制固定目录、临时参数或音频到台账。

- 198 份旧交接文档仅对应两个路径。遮去已知用户名的 5,046 处出现位置，逐份比对长度、换行和预期替换字节。
- 14 份旧实验包有 40 个成员含路径，另有 20 个成员只需更新同一包内指向变动内容的摘要。逐一检查 8,861 个未改变成员、53 个改动后的 JSON 结构、成员顺序、长度和 ZIP 完整性。
- 六份旧来源记录重新按原字段处理，七个字段过滤后逐字节对上已有修订版。没有向这些地址发请求。

[目录推演](history-tree-trial-20261226.py)从[前一份读者副本](source-reader-replay-20261215.md)带回 1,332 个仍与原件对应的位置。交接文档已变，按本次内容另处理 38 处，保留新增文字。还核了前次的九个联动文件，包括目录索引和校验表。逐个读回替代内容，对其中 26,888 个包内成员再查已知目录。每当目录发生变化，分别用原文件和候选文件标识重算该目录及所有祖先。每次都先对上 Git 保存的原始根目录。

[实测](history-tree-trial-20261226.json)中，1,536 个不同文件对象涉及 1,358 条历史路径，当前目录有 1,333 个位置要换。全部 24,179 个不同目录中，8,019 个的内容标识会变，1,735 次提交的根目录无一例外。候选根目录标识仅为本机推算值，未把推演目录写进 Git。主分支仍使用原件。

仍须处理旧包之外指向旧字节的跨文件引用，区分原实验证据与新副本的下载校验值。目录核对没有运行历史各版程序，也没有清除原仓库中的字节。录音原样保留，外部资料、许可、完整首版验收及正式发布仍须另核。

## 维护端复核

在受限、空白、位于项目外的目录操作。以下命令中 `$private` 指该目录，`$bundle`、`$bare` 分别指其下的 `main-f25b6793a.bundle` 和 `recovered.git`。本次固定包可直接用于另一个空目录的恢复。只有在原分支仍指向本次版本时，才适合按下面的第一条命令再生成同一范围的包。不要为复核移动原分支。每一步检查退出状态，保留原始包与复核输出。

```powershell
git -c pack.threads=2 -c pack.windowMemory=64m -c pack.deltaCacheSize=64m -c pack.window=0 -c pack.compression=1 -c core.bigFileThreshold=8m -c maintenance.auto=false -c gc.auto=0 bundle create --quiet "$bundle" refs/heads/main
git bundle list-heads "$bundle"
Get-FileHash -Algorithm SHA256 -LiteralPath $bundle
git init -q --bare --initial-branch=main "$bare"
git -C "$bare" bundle verify "$bundle"
git -C "$bare" -c maintenance.auto=false -c gc.auto=0 -c pack.threads=2 -c core.deltaBaseCacheLimit=96m -c core.bigFileThreshold=8m fetch -q --no-tags --no-write-fetch-head "$bundle" refs/heads/main:refs/heads/main
$review = 'research/first-edition-review'
python -B -X utf8 "$review/history-recovery-20261226.py" "$private"
python -B -X utf8 "$review/history-presence-20261226.py" "$private"
python -B -X utf8 "$review/history-snapshots-20261226.py" "$private"
python -B -X utf8 "$review/ancestor-copies-20261226.py" "$private"
python -B -X utf8 "$review/history-tree-trial-20261226.py" "$private" "$past" "$earlier"
```

[恢复比较程序](history-recovery-20261226.py)从本项目的 Git 对象库读取固定提交，另核恢复仓库。扫描在新建的 `presence-v1` 目录工作，不能直接覆盖旧结果。若另有原分支按扫描程序 RAW 参数导出的 `changes.raw`，回放时会对照其摘要。最后一条中的 `$past` 为上一步生成的 `ancestors-*` 目录，`$earlier` 为前次私有的 `reader-022b97d4c` 目录。缺少前次替代字节时，不能只靠公开的摘要复现最后一步。备份、恢复目录、原始差异、对象对应表和临时副本全部留在项目以外。
