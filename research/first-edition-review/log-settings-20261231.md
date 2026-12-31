# 同一份成绩报告，日志里为什么少了一行

2026-12-31。作者 `3ae965f6d`。[补读调试文章](../reading/p2s-csdn-20261231.md)时观察到，连续试两段日志示例会带上上一次的设置。教材改用原有的练习记录做对照，先把标准输出和日志分开，再看内核如何保留已经删除的那一行的效果。没有转载上游截图、讲稿或代码。

## 脚本和内核

[核对程序](log-settings-20261231.py)直接抽取第 204 课的校验函数、第 206 课的程序和新增设置，检查三个片段的摘要。去掉第 206、210 课新加的小节，三课内容仍与第二编上轮记录一致。下表用 I 表示原来的 INFO 设置，W 表示新增的 WARNING 设置。每列都用一个新进程。

| 筛选 | I | W 再 I | I 再 W | 三次的报告 |
| --- | --- | --- | --- | --- |
| 小齐 | 一条 INFO，一条 WARNING | 只剩带“先设置”的警告 | 与 I 相同 | 0 条，准确率 null |
| 小林 | 两条 INFO | 没有日志 | 与 I 相同 | 1 条，准确率 0.8 |

检查了标准输出解析后的完整 JSON、两条输出流的分离、事件的内容和顺序。日志没有学生姓名与原始行号标识。以[原始记录](log-settings-20261231.json)为准。

在临时环境依 Lab06 固定 `nbclient 0.11.0`、`nbformat 5.11.1`、`ipykernel 7.3.0`，依赖检查通过。Python 3.13.7 实际启动三个内核，分别提交“WI → I”“I”“I → WI”。每组启动时根记录器都没有处理器，第一次报告后有一个，后续数量不变。第一组第二次只交 I，仍得到一条带旧前缀的警告。第二组和第三组的每次报告均有两条事件。五次 JSON 完全一致。内核在本地运行，出现本地 TCP 通信未加密的提示。只用虚构练习数据，操作为前后两次提交不同单元内容，没有操作 JupyterLab 菜单。临时项目和依赖环境已退出并移除。

## 页面、交互与搜索

[局部预览](log-settings-20261231-site.py)实际构建两课，用 [Playwright 检查](log-settings-20261231-site.js)在 320、390、768、1280 宽度各测 17 像素浅色和 22 像素深色正文。触控或键盘展开答案，从 206 到 210，再点回原小节。每组各试 ABBC、ACBC、ABC 三种执行顺序。可见状态、截图摘要和尺寸见[页面记录](log-settings-20261231-site.json)。八组的页面和答案框横向溢出均为零。

首轮截图里两张长答案顶部碰到固定导航。复跑时先在原 1000 像素视口高度中分别滚到摘要和末段，核它们处在视口内且中心能命中内容。只在截整张长答案时暂时加高视口，保留原宽度和字号。重看两个受影响的画面，标题完整。两次预览和图片均已撤去。

`node scripts/build-catalog.mjs --check-sparse` 从 Git 对象读取 201 个包，核了 553 篇文章和 7 个导航页。第一次组合测试中，旧版 Notebook 测试直接从磁盘找 ZIP，17 项通过，1 项缺文件。核对清单摘要后从当前提交临时还原 `first-four-labs.zip` 和 `notebook-state.zip`，未改测试读取方式。重跑以下五个测试文件，18 项全部通过，最后核对原字节并收回两包及其临时目录。完整检出可直接运行。

```powershell
node --test tests/notebook-order.test.mjs tests/part02-practice.test.mjs tests/position-rows.test.mjs tests/decoder-calls.test.mjs tests/recall-denominator.test.mjs
python -B -X utf8 research/first-edition-review/log-settings-20261231.py
node --max-old-space-size=3584 --expose-gc research/first-edition-review/lessons-search.mjs log-settings-20261231-queries
```

普通 Python 命令只比对六次脚本输出。用安装了 Lab06 依赖的环境追加 `--kernels` 才会另开内核。预览命令为 `python -B -X utf8 research/first-edition-review/log-settings-20261231-site.py $cli`，其中 `$cli` 指向本地 Playwright CLI 的 JavaScript 入口。

[改稿前后检索](log-settings-20261231-search.json)以 `8f67a59d2` 为前版。两次完整内存索引覆盖 560 页，从 9,907 增至 9,909 节，均分成 193 片。页面标题都能找回本页。758 条旧查询中 6 条命中数变化，首项保持，另有三条预设空查询依旧无结果。92 个指定小节均列首位。原 236 个追踪目标的排名保持，231 个第一。[六条新问题](log-settings-20261231-queries.json)都只有一个结果，指向新小节。该检查使用书中的分词、打包、分片和加载逻辑，未生成新的生产站点。
