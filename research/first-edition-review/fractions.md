# 答错的分数为何领先，切换规则后页面能否说清原因？

2026-12-14，在私有提交 `1da3b040c60d462f4d785168e688778c7442db73` 上制作两页预览和两份整站。新练习位于[第 1107 课](../../docs/zh-cn/course/11-reinforcement/answer-verifiers.md#fraction-rewards)。[联合记录](fractions-joined.json)覆盖本地构建、浏览器和站点恢复。公开站点及远程附件仍待首版验收。

## 先按两套规则各算一次

问题是 2 + 2。甲写 8/2，乙写 4/2。原有三个奖励相加时，第三项只拿到 8 和 4，甲总分 −4.5、乙总分 0.5。改用 Lab63 的完整分数规则，甲得 1.1，乙得 0.1。改成 4/0、4e1 后还可以区分分母为零与不支持科学计数法。两种规则只在各自内部排名。

[Python 复核](fraction-replay.py)对照[三个原函数的实算记录](../reading/self-qwen3-checks-20261214.md)、Lab63 检查器和读者压缩包。八条固定输入生成的[前端数据](../../docs/.vitepress/theme/data/fraction-rewards.json)未漂移。浏览器检查另从实算记录和检查器构造预期。页面无需运行 Notebook 或调用模型。

| 进入页面的方式 | 320 像素深色与 1280 像素浅色 | 结果 |
| --- | --- | --- |
| 两页预览的[普通版](fractions-ui-partial-normal.json)与[分包版](fractions-ui-partial-pages.json) | 17、22 像素字号，乙有七种写法，每种两套规则 | 112 个状态 |
| 整站的[普通版](fractions-ui-full-normal.json)与[分包版](fractions-ui-full-pages.json) | 同样的操作顺序和断言 | 112 个状态 |

从组内相对目标一课打开搜索，首项直接落在新标题。逐项核对下划线范围、字段名、每项分数、总分和名次。用键盘切换、重来、展开与收起答案。收藏后离开再打开，标题回到距离视口顶部 85 像素处，收藏状态保留。每组八张练习截图，查看了局部普通版八张，其余三组对应文件的 SHA-256 完全相同。检查范围是 Chromium 的视口模拟。未见控件或页面横向溢出、公式渲染错误或控制台报错。

## 全站中变了什么

- [页面、公式与标题](fractions-index.json)覆盖每版 556 页和 557 个站点地图地址。9,537 个原有标题的层级未变，增加一个。20,761 处公式含 4,197 处独立公式，TeX 的逐页顺序摘要与[前一版](weights-full.md)一致。比较相同模式的正文 HTML，只有 1107 改变，另 555 页相同。
- [索引还原](fractions-postings.json)逐片读取普通版 186 片、分包版 187 片，核对完整性并还原各自源摘要。按文档地址和词排序后，两版的 209,733 个词和 4,033,466 项词频记录一致。[752 个查询](fractions-search.json)的结果集合与前 16 项排序均一致，86 个指定首项逐一命中，三项预期无结果的查询均返回空列表。逐条对比时有 35,861 个分数末位不同，最大绝对差约 7.28 × 10⁻¹²。查询实际打开 185 和 186 片，其余片由全量还原检查覆盖。
- [静态检查](fractions-checked.json)每版核过 13,154 处本地链接、10,238 处片段定位、549 个来源面板的 2,204 项。两版外部链接落点都为 5,343 处。相比上一版只新增一处。[复查](fractions-external.json)访问了新增的 GitHub 文件页和原始 Notebook，均返回 200，原始字节与冻结快照相同。没有重访其余外部网址。
- [普通版](fractions-downloads.json)和[分包版](fractions-pages-downloads.json)分别检查 198、169 个站内实验包及包内 828、564 处相对引用，无缺失。另经本地服务逐项读取[普通版 3,520 个](fractions-assets-normal.json)和[分包版 3,483 个](fractions-assets-pages.json)映射文件。分包版 29 个预留附件与 20 个历史文件的旧地址均按预期返回 404。
- [传输与恢复](fractions-transport.json)运行 11 项发布测试与 actionlint 1.7.12。本地传输站点压缩包 298,845,265 字节和 29 个附件 738,668,835 字节。预览目录 6,259 个文件，去掉两个共 42 字节的实验目录 .gitignore，物理恢复 6,257 个文件共 803,240,443 字节。恢复清单摘要一致，本地 HTTP 再读取 753 个读者路径和其余 5,504 个文件。
- Node 22.23.2 下 692 项工程测试通过，未跳过。两次整站进程分别用时 506.5 秒、393.8 秒。均有压缩后分块超过 500 kB 的提醒，三秒采样期间主机可用物理内存一度降至约 110 MiB。构建时间受本机负载影响，未用来比较两种模式的性能。

## 复核次序

保留前一版的整站目录 OLD，在上述提交上另备空目录 PAIR 和 WORK，补入本次研究脚本。以下脚本名相对 research/first-edition-review，命令在仓库根目录执行。MODE 按 normal、pages 各跑一次，CLI 指向 Playwright CLI 的 JavaScript 入口。检查脚本会写记录，复跑请在独立副本进行。

1. 运行 `python -B -X utf8 fraction-replay.py`。两种模式分别运行 `node fraction-preview.mjs MODE PAIR REVISION` 与 `python -B -X utf8 joined-build-windows.py WORK MODE`。REVISION 取开头完整提交。保存 `npm test` 的 UTF-8 输出到 WORK/test.log。
2. 执行 `node local-preview-index.mjs WORK fractions weights`、`node local-preview-search.mjs WORK fractions` 与 `node fraction-postings.mjs WORK OLD PAIR`。
3. 依次用 `python -B -X utf8 fraction-ui.py DIR MODE PORT CLI` 检查 PAIR 和 WORK，端口 4351、4352。再运行 `fraction-site.py WORK MODE PORT files`，端口 4353、4354。运行 `fraction-site.py WORK PAIR OLD` 做整体比对。
4. 用 `fraction-site.py WORK pages 4354 transport ACTIONLINT` 在同卷临时目录打包和恢复。用 `fraction-summary.py external` 复查新增公开资料，可追加代理地址。最后执行 `fraction-summary.py WORK`。均沿用 Python 的断言模式。
