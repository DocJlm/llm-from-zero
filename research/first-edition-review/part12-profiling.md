# 同一组计时，为什么两张图给出不同次序

2026-12-10。读者从[第 1215 节的训练计划](../../docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md)进入[第 1204 节第 8.5 小节](../../docs/zh-cn/course/12-training-systems/training-profiling.md#updates-and-targets)，先预测长输入在第二张图里的位置，再用下载包复算。两次切换都显示固定范围，一张看每秒更新数，另一张看每秒参与损失计算的目标数。详见[组件](../../docs/.vitepress/theme/components/TrainingRates.vue)、[计算函数](../../docs/.vitepress/theme/utils/training-rates.mjs)和[测试](../../tests/training-rates.test.mjs)。

## 从四列原始时间重算

[首次运行报告](../../labs/67-training-profiling/results/reference-v1/report.json)的 `shapes` 和[此前的读者包独立复跑记录](./part12-archives.json)的 `checks["67"].shapes` 各提供两列 `samples_ns`。两份文件均与正文所引提交 `7e83c77f3` 逐字节核对。[校验脚本](./part12-profiling-data.py)逐项比对[图表输入](../../docs/.vitepress/theme/data/training-rates.json)和这 40 个数。读者包中只有第一组原始报告，第二组数写在正文复算例子里。未取得历史复跑的完整临时报告，复跑结论限于所存记录。

每组各做十次普通计时更新。T4 和 T8 的输入都来自两行序列，目标相对输入向后错一位。每次更新分别计 8 和 16 个有效目标。把十段纳秒相加再换算成秒，分别用 10 和目标总数除以这个时间。

|计时来源|输入|十次合计（毫秒）|更新/秒|有效目标/秒|
|---|---|---:|---:|---:|
|首次|T4|15.5683|642.33|5,138.65|
|首次|T8|14.8222|674.66|10,794.62|
|读者包复跑|T4|28.8226|346.95|2,775.60|
|读者包复跑|T8|34.0416|293.76|4,700.13|

复跑时，T8 每秒只更新 T4 的 0.847 倍，每次却处理两倍的目标。用未舍入值相乘得到 1.693 倍。首次计时的两项比值分别为 1.050 和 2.101。两份记录足以反驳“每秒更新更多就一定处理更多目标”。工作量不同，无法据此推断哪种实现更快、名次为什么改变，或者谁先达到同一验证成绩。

首次 T4 的十次用时中位数为 1.47815 毫秒。用 8 除以这个时长对应的秒数，得到每秒 5,412.17 个。先逐次算速率，再对速率取中位数，得到 5,413.48 个。中间两个值的平均与取倒数交换次序会改变结果。要知道这十次合起来的吞吐量，应当用 80 除以 0.0155683 秒，即每秒 5,138.65 个。

## 失败、补采和独立复跑分别计数

- 首次运行报告保留 `failed`，8 项检查只完成 2 项。共完成 30 次更新、360 个目标呈现。其中进入两张图的普通计时共 20 次更新、240 个目标呈现。
- [导出探针](../../labs/67-training-profiling/results/export-probe-v1/report.json)模型调用和更新均为零。[修复后的补采报告](../../labs/67-training-profiling/results/trace-recovery-v1/report.json)另有 6 项检查，增加 4 次诊断更新、48 个目标呈现。首次加补采共 34 次、408 个。补采没有增加普通计时样本。
- 另一份读者包运行记录独立完成 30 次更新、360 个目标呈现及 8 项检查，未并入上面 34 次。此次仅从已有记录复算，未重新训练、恢复模型或测量 GPU。

[复算结果](./part12-profiling-data.json)还保留了时间线摘要。沿补采 T4 的 `update` 事件 1 依次读取直接子事件 2、4、417、486、1340。核了同线程、同步、包含和不相交条件，并和导出的时间线核对时长。父区间 4,597.704 微秒。子区间前、中、后的六段空档依次为 5.101、3.801、9.102、6.801、10.703、31.507 微秒，合计 67.015 微秒，等于该事件的 CPU self。

两份诊断各含 12 次 `aten::bmm`。从每次事件沿父索引向上找，均有 4 次归到前向、8 次归到反向。按输入形状分组，T4 合成一行，T8 的三行分别包含 6、4、2 次，其中前向各占 2、2、0 次。单看汇总表行数无法得出调用次数。

## 普通构建与读者路径

[修复版测试](./part12-profiling-test.json)与[普通构建](./part12-profiling-build.json)均对应 `dac1f1ba2`。603 项通过，无失败或跳过，仍有压缩后大于 500 kB 的分块警告。未运行新的发布分包预演，上一轮 `3819ec292` 早于本节变更。未上传附件或部署。

[浏览器记录](./part12-profiling.json)来自三个独立 Chromium 会话。320 像素用深色，360 和 1280 像素用浅色。每个视口核了 17 个状态，覆盖 16 至 22 像素七档字号，检查两组切换、方向键、折叠展开、读数、条长、样本顺序和辅助文字。还核了练习答案、渲染出的复算代码、五条来源、配套源码地址、历史锚点及与 1215 的往返。九张组件截图均逐张查看，示例有[深色初始状态](../../output/playwright/part12-profiling/initial-320.png)、[窄屏最大字号](../../output/playwright/part12-profiling/largest-360.png)和[桌面复跑明细](../../output/playwright/part12-profiling/replay-1280.png)。未实测手机或读屏软件。

三次实际下载均与[读者包清单](./part12-bundle.json)一致，2,690,014 字节，SHA-256 为 `152991e4508d20eca9f94f68d8aedb69370bbf76f8dfc08488869127ac9da254`。逐个核 175 个成员，在解压目录用 Python 3.13.7 的 `-B -S -X utf8` 执行第二、第三个 Python 块，与本地包运行输出逐行一致。第一个块只说明采集步骤。

### 窄屏复现

在 320 像素宽度下，修复前 1204 的文档宽度达 525 像素。定位到 Markdown 缩进生成的普通 `pre`，两段分别是训练流程和时间线。[样式修订](../../docs/.vitepress/theme/style.css)为没有 class 的预格式化区块单独开启横向滚动，保留空格和行结构。测试在构建产物的默认样式下记录宽度和滚动终点，再临时改回可见溢出，最后恢复并要求测量值相同。

|页面末段|临时关闭局部滚动时文档宽度|修复后文档宽度|各区块最右端滚动偏移|
|---|---:|---:|---|
|index-pool|800|320|167、504|
|mhc-mixing|370|320|74|
|sao-credit|435|320|139|
|training-precision|485|320|141、189|
|training-profiling|525|320|229、127、0|

单位为 CSS 像素。360 像素下也有八段可滚动，1280 像素下仅 index-pool 的第二段需要滚动。五页在三种宽度下均未撑开整页。

### 全站静态核对

[汇总](./part12-profiling-render.json)核了 509 个目录页的 12,062 处正文区中文内链、2,018 条来源和 284 条源码链接。公式标记共 20,017 个，其中 4,167 个独立成行。与基线相比，仅 1204 的公式数从 33 变为 42，独立成行数从 15 变为 16。此项只核标记和页面文件，未据此评判推导正确性或外部来源时效。

[搜索检查](./part12-profiling-index.json)从预览读取全部 175 组文件，核字节和摘要后还原索引。在同一构建内，428 条查询按需读取与完整索引的检索结果一致。“每秒更新更少”“不装训练框架”“沿补采记录”分别将第 8.5 小节、标准库例子和第 8.6 小节排在首位。512 条路由上的 9,134 个搜索目标均能唯一定位。

[下载检查](../reader-archive-audit-v1/production-downloads.json)从 245 页取得 148 个本地 ZIP，逐包核 HTTP 响应与磁盘文件、顶层成员完整性及 936 份 Markdown 或许可文本中的 689 处相对文件引用。没有发现缺失。未核外部地址、包内锚点和内嵌 ZIP 的内部路径。

## 在核验副本中重做

从仓库根目录执行，脚本会写回同名检查记录。先确认构建输入已提交，使用仓库锁定的依赖。浏览器脚本接收本地 Playwright CLI 入口路径。预览只监听回环地址。

~~~powershell
$qa = 'research/first-edition-review'
python -B -X utf8 "$qa/part12-profiling-data.py"
python -B -X utf8 "$qa/search-status-build.py" test part12-profiling
python -B -X utf8 "$qa/search-status-build.py" build part12-profiling
node research/proof-pages-v1/check-search-index.mjs
python -B -X utf8 research/proof-pages-v1/check-production-math.py
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
~~~

另开终端，在根目录设好 `$cli` 变量，再按顺序执行以下命令。下载和搜索检查都依赖本地 HTTP 服务，汇总脚本依赖前面生成的记录。全部结束后关闭预览。

~~~powershell
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs part12-profiling
python -B -X utf8 research/first-edition-review/part12-profiling.py $cli
python -B -X utf8 research/first-edition-review/part12-profiling-render.py
~~~

实现参考限于 Vue 的[单选按钮绑定](https://vuejs.org/guide/essentials/forms.html#radio)、[内联样式绑定](https://vuejs.org/guide/essentials/class-and-style.html#binding-inline-styles)和 Playwright 的[定位后按键](https://playwright.dev/docs/api/class-locator#locator-press)。当前在线指南与本地锁定版本分开记录，运行结论来自本地构建。
