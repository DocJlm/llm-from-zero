# 实验报告里的文件和我的副本一样吗

假设你下载了一个实验的执行摘要。它写着上次运行时用的文件摘要。你又在仓库里找到了同名记录，里面的本机路径已经隐去。两份记录哪怕只差一个字节，重新计算得到的值一般也会不同。这里的程序能帮你分清原来的记录、已经核对过的修订版和其他差异。

## 从实验 144 开始

打开仓库根目录的终端。下面的命令只读文件，用 Python 标准库，已在 3.12 和 3.13 下核过，不需要安装训练环境，也不会执行压缩包中的代码。

```sh
python research/verify-records/check.py lab 144
python research/verify-records/check.py lab 145
```

1. 先核下载清单，再按清单核每份下载文件。实验 144 有 127 份，145 有 68 份。每份压缩包里的清单还要与压缩包外的一致。
2. 逐个读取包内成员，检查长度、SHA-256 和网站单独提供的文件。包含清单本身，两个压缩包内分别有 121 和 62 个成员。一个程序可能在网站上多了 `.txt` 后缀，比较时要拿到同一份内容。
3. 查公开执行摘要里的 `source_record_sha256`，用它核对仓库里对应的运行记录。两份摘要各有十条命令记录。程序按顺序核对公开的命令字段，并对照保存的结果字段。它不会重新训练或重复执行那十条命令。

如果看到“文件与已核对的路径修订版一致”，就说明手中的文件正是当时另行检查过的那份副本。想把这份副本也算作允许的输入，明确加上下面的选项。程序仍会显示两个值。

```sh
python research/verify-records/check.py lab 144 --accept-revision
```

## 只检查一个文件

[实验 144 的执行摘要](../../docs/public/labs/144-proof-population/execution-summary-v1.json)同时列出文件位置和当时的摘要。将这两项放在 `file` 后面。

```sh
python research/verify-records/check.py file research/proof-population-online-v1/outside-check.json 4ad4eefca610d743a032e6a5e8a2ef72dee830c1e5ea94f76b7f2cdc3a65544d
```

[实验 145 的执行摘要](../../docs/public/labs/145-expert-cache/execution-summary-v1.json)只有来源摘要，对应的文件在 `research/expert-cache-lab-v1/portability-check.json`。也可以用同一条命令检查别的实验，把路径和完整的 64 位原始摘要一起换掉。只拿到网页或下载包时，仓库中的维护记录可能不在手边。先按[下载说明](../../docs/public/notices/reader-versions.txt)核对自己拿到的包。

| 结果 | 退出码 | 如何判断 |
| --- | ---: | --- |
| original | 0 | 文件字节的摘要与给定值相等。 |
| revised | 3 | 路径、原摘要和实际摘要三项共同命中修订记录。加 `--accept-revision` 时返回 0。 |
| mismatch | 1 | 摘要不同，且没有对应的修订记录。先确认版本和路径。 |
| missing 或检查未能完成 | 2 | 查看文件是否齐备、清单是否匹配。 |
| omitted | 4 | 该版本的这个位置已明确省略，本地也没有此文件。 |

两种命令都能在末尾加 `--json`。自动化脚本还应检查退出码。选项只允许已经核对的修订版，其他差异和缺失不会因此通过。

## 索引能证明什么

[索引](versions.json)只覆盖固定的两版。制作时对同一路径的原件和副本分别取值，把“仓库相对路径、原件 SHA-256、副本 SHA-256”用两个零字节分隔，按 UTF-8 编码后再计算 SHA-256。路径用正斜杠，摘要用小写。已省略的文件用单词 `omitted` 代替第三项。这样，拿另一个路径或另一个版本的文件来查，不能借用这里的修订记录。

这里没有对运行日志做通用的忽略空格或路径替换。每次新改动都需要自己的证据。原件检查只判断给出的摘要是否与实测值一致。索引和程序也不能替你判定下载来源是否可信。详情见[两版实测与反例](../first-edition-review/verify-records-20261226.md)。
