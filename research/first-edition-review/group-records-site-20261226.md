# 第 204 课和第 1706 课的检索、跳转与窄屏操作

2026-12-26。以 cdc3e1c65 为对照，分两次构建本地分包。7a8241c3e 新增两节互相引用的练习。复查新增小节的截图时，第 1706 课有一个长表达式在手机上断开了函数名。f8541a4ae 把这条操作分为倒序读表、删除短片段两步。前后两版 556 个页面的 main 内容相比，只有第 1706 课发生变化。与最初对照相比，变化仍限于[第 204 课](../../docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md#group-attempts)和[第 1706 课](../../docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md#allocation-keys)。

## 读者能否照着题目操作

用浏览器从资源页搜索“为什么只剩一次成绩”，展开答案，点文内链接进入第十七编，再点链接返回。调到最大字号后，改用“表里有五行”搜索第十七编的题目。两个入口的实际标题落在距视口上缘 132–134 像素处。网页上的四段程序逐一取回，去掉末尾空白，各自在对应页面中出现一次，与[下载包复算时使用的代码](group-records-20261226.md)一致。没有改写系统剪贴板。

| 观察位置 | 原来 | 修改后 |
| --- | --- | --- |
| 320 像素宽、字号 17 | 行内替换式拆开了 short | 直接在第三个 print 内删除指定文字，保留原来用于算明细的表达式 |
| 320 像素宽、字号 22 | 同一条指令还从 resource_summary 中间断开 | reversed(rows) 和 known_device_seconds 都能各自完整显示。短字符串里的 GPU-A 可在连字符处换行，文字没有裁切 |
| 1440 像素宽、字号 17 和 22 | 可直接查看代码与题解 | 补充说明 True 是成员存在判断，第三行打印的 240 来自短表，末行 480 来自完整表 |

窄屏使用深色，宽屏使用浅色。窄屏的四段代码在各自区域内可横移 133、137、221、114 像素，实际都能移到末尾。宽屏无须横移。正文段落和整页的横向溢出测量均为零。仅靠这一项数字发现不了上面的换行问题，因此同时保留截图摘要和实际观察。

## 搜索结果与本地传输

两版各查 556 个目录标题，都在第一条找到对应页面，并逐个核对 HTML 中的锚点。除两个实点的检索短语外，“换个顺序，为什么有时能算完”和 `check_groups.py` 也都唯一命中第 1706 课新增小节。对照 758 个历史查询，92 个指定落点的排名没变。另核 23 条补充查询的命中数与前排结果。比最初对照多出命中项的旧查询在首次构建有 5 条，修订后有 4 条，只有新增小节出现在差异里。前 16 名的顺序都没变。全文搜索不能仅凭多命中一条就判为效果改善。

| 校验 | 两节练习初版 7a8241c3e | 操作修订版 f8541a4ae |
| --- | ---: | ---: |
| 网站测试通过数 | 720 | 720 |
| 工作流与传输相关的 Python 测试通过数 | 19 | 19 |
| 本机 HTTP 传输件数 | 30 | 30 |
| 传输字节 | 1,037,889,178 | 1,037,887,762 |
| 还原文件 | 6,258 | 6,258 |
| 还原文件字节 | 803,712,211 | 803,712,884 |

每轮按原始校验总表核对 169 份站内 ZIP 和 29 份独立附件。将网页归档和附件逐件从本地回环地址取回，还原后逐个打开，核对相对路径、长度和 SHA-256。两版各有 16 个构建后的 JS 文件大于 500,000 字节。体积提示仍保留，未测公网加载时间。[汇总记录](group-records-site-20261226.json)区分首次和修订后的浏览器证据。

## 复核方式

本轮保留三份输入。以 `$old` 指向 cdc3e1c65，以 `$mid` 指向 7a8241c3e，以 `$work` 指向 f8541a4ae。按[前次实体构建说明](evidence-slots-site-20261215.md#怎样复核)分别在匹配的源版本上生成分包，执行准备与回读。用上一次提交的[原版程序与报告](https://github.com/DocJlm/llm-from-zero/blob/da99ce0cfe73b001875c5fa552588bc70b8f339c/research/first-edition-review/group-records-site-20261226.md)复查中间版，并保留该目录的 groups-ui.json、截图、构建记录和页面。然后切回修改后的输入，执行以下检查。

`$review` 为 research/first-edition-review，`$cli` 指向 Playwright CLI 的 playwright-cli.js，`$log` 指向修订后 `node --test --test-concurrency=3 tests/*.test.mjs` 的完整输出。复查用新目录以便保留原始记录。

```powershell
node "$review/compare-rehearsal-search.mjs" $old $work "$old/rehearsal-search.json" '为什么只剩一次成绩' '表里有五行' '换个顺序，为什么有时能算完' 'check_groups.py'
node "$review/catalog-title-check-20261215.mjs" $work
python -B -X utf8 "$review/group-records-site-20261226.py" browser $work $cli
python -B -X utf8 "$review/group-records-site-20261226.py" verify $old $mid $work $log
```

[程序](group-records-site-20261226.py)与[浏览器步骤](group-records-site-20261226.js)使用本地回环地址和独立会话。归档记录中 first 对应中间版，其余站点数据对应修订版。未改 GitHub 可见性、发布资产或部署站点。
