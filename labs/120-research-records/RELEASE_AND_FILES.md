# 同样的 520 设备秒，为什么一份写“至少”，另一份写“合计”？

在仓库根目录运行下面的命令。只用 Python 3.12 或更新版本的标准库。所有时间来自[作者给定的七行记录](author-resources-v1.json)，不取自训练日志。

~~~powershell
python -B -X utf8 labs/120-research-records/vary_release.py --second 170
~~~

先想象两个人分别给你看了两份记录。

- 甲只说“170 秒时我还看见 C 占着两台 GPU-A”。查看 `last_observation`，C 的 `end` 仍是 `null`。这两台设备从 120 秒算到 170 秒，能确认至少 100 设备秒。
- 乙说“C 失败了，170 秒时两台设备都已释放”。查看 `release_confirmed`，这次 `end` 是 170。在这个设定中，C 的分配就是 100 设备秒。

其余 GPU-A 分配相同。A 占两台共 240 设备秒，失败的 B 占一台共 60 设备秒，C-next 另占两台共 120 设备秒。四项加起来都是 520。乙有每次分配的结束记录，甲只有下界。请同时抄下 `gpu_a.known_device_seconds` 和 `gpu_a.complete_for_observed_segments`。

## 在 160 秒前后各走一步

~~~powershell
python -B -X utf8 labs/120-research-records/vary_release.py --second 150
python -B -X utf8 labs/120-research-records/vary_release.py --second 160
python -B -X utf8 labs/120-research-records/vary_release.py --second 180
~~~

| C 的假设时间点 | GPU-A 已知设备秒 | 逐段历时相加 | 至少有一段覆盖的秒数 | 包络里没有记录覆盖的秒数 |
| ---: | ---: | ---: | ---: | ---: |
| 150 | 480 | 350 | 240 | 20 |
| 160 | 500 | 360 | 240 | 20 |
| 170 | 520 | 370 | 250 | 10 |
| 180 | 540 | 380 | 260 | 0 |

为什么从 150 改成 160，表的第四列没动？另一项评估本来就从 100 持续到 160。把这十秒的 C 加进来，设备占用增加，时间轴上却没有覆盖新的位置。160 至 170 这十秒原先空着，现在才多出十秒覆盖。

即使在 180 那行，甲仍不能宣布 C 的分配已经结束。这个练习的输入范围从旧记录的 150 到 C-next 开始的 180。原格式把父尝试的已知时间边界限定在恢复开始之前或同一时刻。真实系统若先启动另一份分配、稍后才释放旧设备，应另记计算停止、恢复与设备释放事件，不能用这道题的范围代替事实。

## 同时核对清单、文件与先前的摘要

先按[原练习](README.md)建包。下面的 PowerShell 命令给新包选择独立目录，并把第一次返回的清单摘要留在变量里。已有同名目录时换一个新名字。检查自己的包时，应从最初存放摘要的位置取值，不能在检查前从待查包现算一个当旧值。

~~~powershell
$folder = 'labs/120-research-records/results/my-scope-example'
$receipt = python -B -X utf8 labs/120-research-records/record_packet_v1.py build --spec labs/120-research-records/record-spec-v1.json --resources labs/120-research-records/author-resources-v1.json --output $folder
if ($LASTEXITCODE -ne 0) { throw '建包失败，请先检查输出目录和输入文件' }
$anchor = ($receipt | ConvertFrom-Json).manifest_sha256
python -B -X utf8 labs/120-research-records/check_packet.py --packet $folder --expected-manifest-sha256 $anchor
~~~

## 让程序做好五份副本，再逐个查

在含有 `labs` 的目录执行下面一行。新目录名可自选。程序会建一份原包，从它复制四种变化，分别核查。它不读取上一步的 `$folder`，也不会改动已经存在的目录。

~~~powershell
python -B -X utf8 labs/120-research-records/exercise_packets.py --output five-packets
~~~

找到 `results` 下的五行记录。每份副本都从原包单独制作。最后三行同时调整了清单。

| 副本的变化 | 文件符合现清单 | 现清单摘要与原值相同 | 指定八个文件名和清单齐全，无多余文件 |
| --- | --- | --- | --- |
| 没改 | 是 | 是 | 是 |
| 把检查报告最后的换行换成空格 | 否 | 是 | 是 |
| 换成空格后也重算该文件的清单摘要 | 是 | 否 | 是 |
| 拿掉资源汇总文件和对应条目 | 是 | 否 | 否 |
| 把资源汇总换成另一文件名，更新对应条目 | 是 | 否 | 否 |

分别查看 `internal_consistency`、`manifest_matches_saved` 和 `exact_file_set`。最后一行仍有八个文件加一份清单。只数文件个数发现不了哪里不对，`missing` 和 `extra` 才会给出两个名字。

想单独检查最后一份副本，可以运行下面两行。先前的值保存在五份副本之外，便于演示。若整个父目录都被替换，这种放法也可能一起失效。实际交接要另外保存可信的预期值。

~~~powershell
$first = (Get-Content -LiteralPath 'five-packets/first-sha256.txt' -Raw).Trim()
python -B -X utf8 labs/120-research-records/check_packet.py --packet five-packets/substitute_name --expected-manifest-sha256 $first
~~~

这次预计退出码为 1。正在要求的 `resource-summary.json` 没有找到，另有一份 `another-summary.json`。把目录改为 `five-packets/unaltered` 再试，应返回 0。

只读程序 `check_packet.py` 用于本练习的稳定本地副本。退出码 0 表示三项均通过，1 表示至少一项没有通过，2 表示参数、清单读取或检查环境有误。批量示范程序 `exercise_packets.py` 成功完成时返回 0，各包是否通过写在各自的 `accepted` 里。检查器不能证明交给你的旧摘要一定可信，也不能从文件齐全推断实验设计正确或设备已经释放。
