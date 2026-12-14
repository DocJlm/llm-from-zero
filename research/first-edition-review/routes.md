# 两套借用流程、页码命中和同名启动

本地构建依据私有提交 `0f2391e63844047e88514a11c2797411c8e661af`。先用[三页预览](routes-preview.mjs)检查文章和交互，再用同一组源文件构建普通整站和按 Pages 规则分包的整站。与[上一轮](tables.md)分别逐页对照。[联合结果](routes-joined.json)只适用于本地预演。

## 哪些地方会多算一次

- [Lab202 的借用流程](../../docs/zh-cn/labs/graph-paths.md#same-procedure)把相机借用通知分为自助柜和服务台两列，共六张卡。逐一选择 8 条路线，每条都试两种规则。只看步号时 8 条能走完，还要求同一流程时只剩 2 条。说明中另问两栏各有五步的情况。用[原始数据两表与原文标题](../reading/all-in-rag-step-order-20261214.md)核查了 32 条可能路线和 30 条中途换列的情形。校园例子、卡片和程序为原创。
- [第 1510 课](../../docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md#page-hit)里，第三张卡拿到正确页码，归还时间却在第四张。对照[原评分函数](../reading/systems-score-sheets-20261214.md)的 440 次空正文查询。没有把替身得分换算成真实检索质量。
- [第 1204 课](../../docs/zh-cn/course/12-training-systems/training-profiling.md#count-launches)同一个核在两阶段归约里启动两次。核过[固定 HIP 代码和跟踪表](../reading/hello-gpu-profile-tables-20261214.md)。读者题设另给五次计时和一次校验，二者相加为 12 次该核启动。没有进行 GPU 测速。

## 交互、返回与搜索

[独立测试](../../tests/route-steps.test.mjs)用显式枚举的路线对照[连线程序](../../docs/.vitepress/theme/route-steps.mjs)。第一次运行时，新测试文件多出一个右括号。修正后定向三项与 Node 22.23.2 全套 699 项均通过，未跳过。

[浏览器脚本](routes-ui.js)配合[独立期望值](routes-ui.py)，分别在 320 像素深色、1280 像素浅色下检查 17 与 22 像素字号。每种状态核按钮文字、选中项、分组、提示、图上允许的边数和已选连线的坐标。还核了键盘与鼠标操作、还原、展开解答、搜索首项、收藏和恢复到小节。按钮高度至少 44 像素。浏览器初次提取按钮名称时正则转义多了一层，未能扣除可见步号。修正脚本再跑，保留通过的结果。

[局部普通](routes-ui-partial-normal.json)、[局部分包](routes-ui-partial-pages.json)、[整站普通](routes-ui-full-normal.json)、[整站分包](routes-ui-full-pages.json)各检查 64 个状态，共 256 个。每次回到目标标题时距视口顶部 85 像素。用局部普通版 12 张图为基准，另三版 36 张中 33 张文件一致。其余三张是同一个 1280 宽、22 像素字号、只看步号的交叉路线。查看两份 576 × 608 截图并逐像素比对，三次都仅在两条虚线的相同 28 个像素有差，单通道最大差 14。保留具体坐标与通道差，[检查程序](routes-site.py)同时锁定文件名和差异摘要。此处是 Chromium 视口模拟，真机阅读另查。

## 两个整站

| 项目 | 验证范围 |
| --- | --- |
| [导航、标题与公式](routes-index.json) | 556 页，加外层入口共 557 个站点地图项。原 9,541 项标题层级保留，增加 3 项。20,761 处公式含 4,197 处独立公式，TeX 顺序摘要不变。 |
| [正文与搜索分片](routes-postings.json) | 各自有 553 页正文与上一轮相同，三页改动与相应小预览一致。每版 187 个分片，统一按地址和词排序后 209,838 个词与 4,036,594 条词频记录一致。 |
| [查询](routes-search.json) | 758 个查询的命中集合及前 16 项次序一致。[指定目标](routes-search-cases.json) 92 项均为首位，3 个预期空结果保留。31,024 个匹配分数有末位差异，最大绝对差约为 3.18 × 10⁻¹²。 |
| [正文与来源](routes-checked.json) | 每版 13,161 处正文站内链接，10,245 处片段定位，未发现未解析目标。549 个来源面板含 2,207 项，外部 2,041 个地址共 5,355 处引用。 |
| [新增外部来源](routes-external.json) | 三个页面均返回 200，均含目标文件标记。取回三份原文件，按 Git 对象与 SHA-256 核对，再检查引用行或单元。未重新联网请求全部旧地址。 |
| [普通下载](routes-downloads.json)和[分包下载](routes-pages-downloads.json) | 198 和 169 个站内包，分别核 828 和 564 处相对引用。另经回环 HTTP 核[普通映射](routes-assets-normal.json) 3,520 个、[分包映射](routes-assets-pages.json) 3,483 个文件。分包移出的 49 个路径按预期返回 404。 |

[分包与恢复记录](routes-transport.json)包括 11 项发布测试和 actionlint 检查。临时站点压缩包 298,884,553 字节，另备 29 个实验包共 738,668,835 字节。去掉两个实验目录的 .gitignore 后，按部署清单还原 6,257 个文件、803,310,034 字节。对 753 条读者路径及其余 5,504 个文件分别通过本地 HTTP 读取。未改变远端可见性，未上传附件。

两版构建进程分别用时 662.8 和 769.3 秒。均有分块大于 500 kB 的提示。按三秒采样，可用物理内存最低约 26 MiB。构建时 D 盘可用空间一度只有约 115 MiB。输出和分包传输继续放在另一个卷上。

## 复查方法

沿用[上批环境](tables.md)。先准备两个空目录 SMALL 与 WORK，保留前一轮完整预览 OLD，REVISION 取首段完整提交。以下脚本相对 research/first-edition-review。Python 保持断言，MODE 依次取 normal 和 pages。

1. 运行 `npm test`，把 UTF-8 日志保存为 WORK/test.log。以 `node routes-preview.mjs MODE SMALL REVISION` 构建三页，再以 `python -B -X utf8 joined-build-windows.py WORK MODE` 构建完整预览。
2. 依次运行 `local-preview-index.mjs WORK routes tables`、`local-preview-search.mjs WORK routes` 和 `compared-postings.mjs WORK OLD SMALL routes tables`。用 `routes-summary.py external SMALL OLD` 核新增来源，可追加代理地址。
3. 在 SMALL 和 WORK 各跑 `routes-ui.py DIR MODE PORT CLI`，端口为 4361、4362。用 `routes-site.py WORK MODE PORT files` 核下载，端口为 4363、4364。
4. 运行 `routes-site.py WORK SMALL OLD`，再运行 `routes-site.py WORK pages 4364 transport ACTIONLINT` 和 `routes-summary.py WORK`。报告覆盖本地构建、读取与传输，尚未发布。
