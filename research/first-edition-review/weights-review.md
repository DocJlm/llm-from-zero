# 第 1401 课的任务权重与缺测范围

网站输入为 `e6b7df78636acf8e747926a6df3e6663562c451e`。[正文第 6.5 节](../../docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md#task-weights)沿用第 6.2 节的十二道纸面题。动机来自[同一张成绩表的三个分数](../reading/self-minimax-m2-20261214.md)，练习只用原课的两组通过数。没有把假设比例称为模型实测。

## 分母和边界

用整数刻度 t 表示 T1 的权重 t/60。T2 和 T3 各占 (60−t)/120。把整张考卷折成 360 份，T1 的每题是 t 份，另两类每题各为 60−t 份。于是甲乙分别为 120+4t 和 240−t 份。两式相等时 t 为 24，也就是直接问答占 40%。只在界面显示时转成百分比，排名不受四舍五入影响。

若 T3 未测，甲至少有 60+5t 份，乙至多有 300−2t 份。甲下界超过乙上界的条件是 7t 大于 240，所以整数刻度从 35 起就能判定甲领先。斜线画出分数上下界之间的跨度，三道题实际只有四种通过数。权重为零的任务不会扩大范围。

[计算函数](../../docs/.vitepress/theme/utils/task-weights.mjs)与[页面](../../docs/.vitepress/theme/components/TaskWeights.vue)分开。[单元测试](../../tests/task-weights.test.mjs)遍历 61 个刻度与 16 种缺测补全组合，另核完整成绩、错误输入与导入路径。[浏览器期望](weights-ui.py)用独立分数运算枚举每个边界，实际从页面读回滑块、按钮状态、两种分数与长度、结论。没有把页面函数的返回值直接当期望。

## 本地验证

- 重建目录后仍有 549 篇正文与 7 个导航页。全套 687 项测试通过，无跳过。
- 两版按 VitePress 普通和分包规则各渲染 8 篇，另核对 57 个关联目标存在。仍有脚本块超过 500 kB 的构建提示。累计核对起初误将十四编实验包视为需要另发的大包。核查实际分包清单和两份 HTML 后，更正为验证站内链接和归档散列，另对 ZIP 的 40 个条目做了 CRC 校验，含 part14-score-sheet.py。局部预览只带必要资源，没有把这次链接检查写成站内下载实测。
- [普通版](weights-ui-normal.json)和[分包规则版](weights-ui-pages.json)都从 1509 搜索到新标题，首项命中，收藏并重开后恢复在距顶 85 像素处。320 像素深色、1280 像素浅色各测 17 与 22 像素字号。每次用键盘遍历 122 个状态，加上按钮、勾选与展开练习，两版合计核 976 组分数显示。未发现横向溢出、公式错误、页面报错或水合不匹配。入口 27 个公式，1401 有 91 个。查看普通版四幅截图，另一版各图摘要相同。
- 全书索引初次生成 187、186 个分片。分片器按连续首字符与字节预算分组，数值文档编号和编码字节顺序可能随生成次序变化。为[普通版](weights-scan-normal.json)和[分包规则版](weights-scan-pages.json)增加逐分片还原，重跑时各得 187 片。每版全部核文件名、完整性、词数、首字符和还原后的原始索引散列。两份原始散列不同，换成按网址排序的文档编号后，标题、字段长度、存储字段和 209,714 个词项对应的 4,032,784 条字段词频记录各自的汇总摘要全部一致。不能由此倒推最初那一轮的每个分片边界。
- [751 项查询](weights-search-cases.json)各访问 186 片，85 项指定首位目标全部命中，命中集合与前十六名顺序的摘要分别相同。[累计预期](weights-expected.json)仍以完整的 graph-paths 为基线，比对前七页正文、下载路径及所有公式，新增标题后共 9,537 个搜索段落。556 页、557 个网址、20,761 个公式、4,197 个块级公式是下轮整站应达到的数目。全站尚未重建或发布。

## 重跑方法

沿用[上一批的本地环境](optimizer-review.md)。REV 指上述网站输入，OLD 指 graph-paths 的完整双版本地预览，WORK 使用新目录。运行 `npm.cmd run catalog` 与 `npm.cmd test`，测试标准输出以 UTF-8 写入 WORK/test.log。MODE 依次为 normal 和 pages，PORT 是可用本地端口，CLI 是 Playwright CLI 的 JS 入口。下列命令从仓库根目录执行，最后一行等两版均通过再运行。

```text
node --max-old-space-size=1100 research/first-edition-review/attention-preview.mjs MODE WORK REV --weights
python -B -X utf8 research/first-edition-review/weights-ui.py WORK MODE PORT CLI
node --max-old-space-size=1750 research/first-edition-review/attention-scan.mjs MODE REV weights
node --max-old-space-size=800 research/first-edition-review/weights-expected.mjs OLD WORK
```
