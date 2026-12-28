# 两个实验的临时数据怎样取回

2026-12-28 以私有作者提交 `69c29f1b3a3c88e4d777fe5b538463cbe2cc6c7c` 为准。清理前确认本地与 GitHub main 相同。下表仅计入项目 `tmp` 中已从该提交重读、与临时文件逐个比对一致的普通文件。原件仍可从作者库取得。

| 旧实验目录中的内容 | 文件数 | 文件长度合计（字节） |
| --- | ---: | ---: |
| Lab153 早期解包与重建，各含完整数据一份 | 13,906 | 147,404,506 |
| Lab153 恢复实验的解包与重建，各含数据子集一份 | 12,362 | 41,491,056 |
| Lab161 解包、复算和 25 组对照试验中与参考输出相同的 JSONL | 93 | 85,708,404 |
| 合计 | 26,361 | 274,603,966 |

[核验程序](portable-copies-20261228.py)按两个 Git 目录对象查出原文件。Lab153 的子集从完整数据中去掉 WAV、根目录的 manifest.json、split.json、tasks.jsonl、worlds.jsonl。Lab161 的每个对照都单独列了可恢复文件名。一些文件专门改过数值或删过行，用来检查程序能否发现错误。那些差异文件、原先就缺少的文件、另存的答案、训练状态、日志、实验环境与历史记录均未改动。临时目录已不完整，请勿直接用它们复现实验。

## 查一份文件

在私有作者仓库根目录执行下列命令。第一条从 Git 重读原件，逐一核对对象号以及路径和内容摘要。第二条只打印指定文件的恢复位置，三列依次为旧位置、可交给 `git show` 的来源、对象号。第三条把那份参考输出读入内存，打印长度，不在工作区留下副本。

```powershell
python -B -X utf8 research/first-edition-review/portable-copies-20261228.py
python -B -X utf8 research/first-edition-review/portable-copies-20261228.py --list | Select-String -SimpleMatch 'tmp/shop-count-cpu-v1/restored-v1/reference-run/answers.jsonl'
python -B -X utf8 -c "import subprocess; print(len(subprocess.check_output(['git','show','69c29f1b3a3c88e4d777fe5b538463cbe2cc6c7c:labs/161-shop-count/reference-run/answers.jsonl'])))"
```

清理前检查忽略规则、文件类型、链接数、父目录和内容，移除前再次比对。只移除清单中的文件，保留目录。清理后运行 `--missing` 检查旧路径的缺席。若后来重新使用这些路径，只运行默认检查。

上述命令已运行，单件读回 563,842 字节。默认检查及 `--missing` 均通过，映射摘要为 `89288f5687f6b4686e0c2c363e822f611771f1e9ad9189e910ccae03fbd41065`。移除前后 D 盘观测到的可用空间分别为 135,031,496,704 和 135,340,683,264 字节。盘上差值受文件系统分配和同期读写影响。
