# 从分包首页搜索第 1006 节

2026-12-10。本地分包以 `f7e790d46` 为起点，和普通构建 `6430d15c6` 对照，站点的六项 Git 输入一致。普通版的 618 项测试回执可回溯到该次输入。[构建记录](feedback-agreement-stage.json) · [普通版验证](feedback-agreement.md)

在分包首页搜索“怎样查出助手在附和”，从首条结果进入本节。用回车展开题目，核到甲猜一半、乙猜三分之二和同一个分母 12。空格收起答案后打开来源列表，能看到 4 月 29 日与 5 月 2 日的两篇复盘地址，再刷新同一锚点。320 像素深色、390 和 1280 像素浅色会话都完成了这组操作，每个视口另查三档字号。原站与分包版的题面、链接与交互结果一致。[操作回执](feedback-agreement-exercise.json)

| 项目 | 本地比较结果 |
| --- | --- |
| 分包文件 | 站点 6,008 个文件，共 716,945,058 字节。按项目采用的十进制 1 GB 上限还余 283,054,942 字节。 |
| 下载位置 | 119 个 ZIP 保留在站内，29 个预留附件共 738,664,716 字节。20 个历史包排除在这两份成品外。 |
| 页面与公式 | 逐页核对 515 个 HTML 的下载链接。509 个目录页的中文正文链接与片段一致，普通版和分包版的 20,030 处数学片段逐页相符。 |
| 搜索 | 逐组读取分包版的 176 个 HTTP 分组。对齐 9,155 个目标、197,896 个词项与 3,801,960 条词频。4,573 个内部编号改变，459 条查询的命中集合和前 16 项的顺序均相符。 |
| 跨页回归 | 另在 320、360、1280 像素视口打开两条既有搜索结果，经目录进入 Lab10，检查 70 种分法及第三编实验包下载，并比较预留附件在导航和刷新后的地址。 |

[文件](feedback-agreement-files.json)、[搜索](feedback-agreement-pages.json)、[跨页回归](feedback-agreement-ui.json)与[汇总摘要](feedback-agreement-summary.json)对应本地预演。构建仍有大分块提示。预览已关闭。公网、真机与正式分发验收另有范围，语音许可情况见[分发清单](huihui-distribution.md)。

## 复查

在普通构建及回执对应的核验副本内运行下列命令。用实际输出路径设置 `$work`。预览启动后，另开终端并设置相同的变量。`$cli` 指向本机 Playwright CLI 的 JavaScript 入口。

```powershell
$review = 'research/first-edition-review'
python -B -X utf8 "$review/feedback-agreement-stage.py"
$work = '<本次输出的 tmp/pages-随机后缀 目录>'
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4268 --strictPort --outDir "$work/pages"
```

```powershell
python -B -X utf8 "$review/feedback-agreement-stage.py" - $work files
node --max-old-space-size=6144 "$review/search-parts-pages.mjs" $work feedback-agreement
python -B -X utf8 "$review/feedback-agreement-stage.py" $cli $work ui
python -B -X utf8 "$review/feedback-agreement-stage.py" $cli $work exercise
python -B -X utf8 "$review/feedback-agreement-stage.py" - $work summary
```
