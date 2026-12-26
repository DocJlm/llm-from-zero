# 六章作业，为什么只找到了五个录像编号

2026-12-26。回查 Datawhale [第二版固定课表第 7–12 行](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md#L7-L12)，第二章和第三章使用同一个完整的录像地址。两行的章节名、讲义和作业地址各不相同。如果用录像编号做键，把每章写入一个只能存一个章号的字典，读完六行只会留下五条。要判断这五条是否足够，先得问读者想找什么。

## 固定课表、课后通知与后来的学习笔记

按课表的六个作业地址对应[课程公告](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10)里六条课后通知。作业编号相同只证明两处指向同一入口。通知文字里明确标为课程录像的段落才用来提取录像编号。首次核对取了整条通知的所有视频链接，第一章命中两条，程序拒绝继续。回看原文时，第二条紧跟作业系统操作说明。按段落重新定位后，每章各有一个对应值。

下表的三列录像编号保留大小写，只比较公开编号。末列来自[2025 年的六份笔记](p2s-assignment-witnesses-20261212.md)，依据各篇引用的章节名和此前逐一核过的课件路径对应。笔记没有给出六条作业入口，不能按同一个作业编号连接。章号链接直达公告讨论里的对应楼层。

| 章 | 固定课表 | 课后通知 | 学习笔记 |
| --- | --- | --- | --- |
| [1](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-6624309) | BV1bh4y1w7Co | BV1bh4y1w7Co | BV1bh4y1w7Co |
| [2](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-6666977) | BV1Ju4y1B73m | BV1Ju4y1B73m | BV1Ju4y1B73m |
| [3](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-6720208) | BV1Ju4y1B73m | BV1A84y1f788 | BV1A84y1f788 |
| [4](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-6808561) | BV1br4y1R7P1 | BV1br4y1R7P1 | BV1k94y1z7MY |
| [5](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-7000897) | BV1Tk4y1c7fX | BV1AN411W7DB | BV1Tk4y1c7fX |
| [6](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-7070635) | BV1pH4y1S71T | BV17z4y1L7KS | BV1pH4y1S71T |

## 从哪一次修改开始

以固定提交为上限，按 `docs/Schedule/schedule.md` 这个路径取回 GitHub 列出的 29 次提交及相应文件。逐份核文件对象标识、字节数和 SHA-256，按行抽取课次、作业与录像字段。最早五份没有这六个 Hydro 作业地址。从[7 月 25 日这份课表](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/ea2fa8e325d588c254e20494cd364cf6cb1c96e1/docs/Schedule/schedule.md#L7-L12)起，24 份都有六个地址，章号与作业编号的对应没有变。录像发生过变化。

- [8 月 8 日的第二章](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/c15f8d9ab39a20d434b988f09d06871fe7a23be0/docs/Schedule/schedule.md#L8)已经列出录像。[8 月 14 日的第 9 行](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/8d33c1fbe64ef78075ea32ff0c6a98fe4028ee3b/docs/Schedule/schedule.md#L8-L9)首次给第三章填入录像地址，和上一行相同。第三章通知则把另一地址和第三章作业放在一起，[笔记第 535 行](https://github.com/zps1011/zps1011_learning_notes/blob/7fe9786ffe294f5a9b6e316bd221e30715250d6a/组队学习/聪明办法学python（第二版）/Task04-Variables_and_Functions.md#L535)也给出了后一个地址。
- 第四至六章的公告均说录像暂存个人账号。第五、六章在[9 月 21 日](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/062e14c95fa27794498f2755b25633779dc9e035/docs/Schedule/schedule.md#L11-L12)还能和公告逐条对上，[9 月 22 日](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/db1f21f55f4b77aaaf2169c5521347d8a5cffe7a/docs/Schedule/schedule.md#L11-L12)两行一同更换。第四章没有出现同样的修改。仅凭[另一份笔记](https://github.com/zps1011/zps1011_learning_notes/blob/7fe9786ffe294f5a9b6e316bd221e30715250d6a/组队学习/聪明办法学python（第二版）/Task05-conditionals.md#L558)中的不同编号，不能替教师改掉第四章的链接。
- [9 月 22 日的调试课](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/db1f21f55f4b77aaaf2169c5521347d8a5cffe7a/docs/Schedule/schedule.md#L22)使用 BV1qF411S7QD，[9 月 23 日](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/e7f256a89637324660efecc92ef84f13e6b49576/docs/Schedule/schedule.md#L22)改成 BV1jk4y1c78E。课表路径下的六份含文章编号的文件都指向同一篇 CSDN 文章，没有指向此前已读的[讲者独立讲义](p2s-talk2-20261213.md)。

## 哪些计数会变

把六章、三种来源分别记作观察位置，一共 18 个。去掉来源列，只看“章号和录像编号”的不同组合，共 10 个。只数不同的录像编号，又少一个，剩 9 个。这里数的是链接标识，无法从标识推出有多少段内容不同的录像。

只取固定课表的六行，枚举全部 720 种排列。循环执行同键赋值，每个排列恰丢掉一章。第二章和第三章各丢 360 次。改成同键下追加章号，再逐条展开，720 次都恢复了完整的六对对应关系。这个校验没有要求不同排列给出相同的列表顺序，更没有据此选择哪条链接正确。可对照[第 204 课的字典练习](../../docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md#ordered-record-ids)。

## 边界与复查

[离线程序](p2s-schedule-20261226.py)及[记录表](../manifests/p2s-schedule-20261226.json)保留提交、录像字段变动、文件摘要和配对结果。课表历史从 GitHub 的 commits 接口按路径及固定提交查询，单页上限 100，返回 29 条。另用 contents 按各自提交取文件。原始列表 `sched-log.json` 和以提交号命名的 .md 与 .meta 文件存于本地应用数据目录的 llm-from-zero/.references/p2s-20261226。对照此前的[公告存档](p2s-announcement-20261211.md)、[笔记存档](p2s-assignment-witnesses-20261212.md)和课表原件，运行 `python -B -X utf8 research/reading/p2s-schedule-20261226.py`。保留 [Datawhale 项目的 CC BY-NC-SA 4.0 声明](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/LICENSE)及笔记原有的许可范围。未打包原文件。

本次还逐一尝试公开入口。六个 Hydro 页面均返回 403，CSDN 文章返回 521。固定课表的 12 个不同录像网址加上笔记另有的两个编号，直接请求 14 个页面均返回 412。状态码为此次观察，离线程序只复核存档，不能重放当时的网络状态。未登录课程、观看录像或取得原题。这些地址与历史行的对照没有增加全文阅读数。
