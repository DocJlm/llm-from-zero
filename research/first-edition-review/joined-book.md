# 把前几批内容放进同一次整站构建

2026-12-13。检查对象为私有仓库提交 `8cecc89035dadaa266c9eda73e4eea116319bb71`。这次在同一份输入上实际完成普通站和按 Pages 附件规则生成的本地站。上次整站输入为 `50ef040e1`，期间改动十六页，包括新增的[原始 Transformer 带读](../../docs/zh-cn/papers/attention-all-you-need.md)和[同名课的教室](../../docs/zh-cn/labs/graph-paths.md)。[汇合检查](graph-paths-joined.json)保留各项实测结果的摘要。没有建标签、上传附件、触发工作流、公开仓库或启用 Pages。

## 哪些数字已经从网页实取

| 证据 | 实际检查 |
| --- | --- |
| [两套页面和索引](graph-paths-index.json) | 每套 556 个目录页，加外层入口共 557 个网址。549 篇正文含 180 节课程、103 个模型专题、150 篇带读、115 个实验页、一个资源页，另有七个导航页。逐个对照 sitemap、目录和实际输出路径。 |
| [标题与公式](local-preview-index.mjs) | 原 9,517 个标题的层级摘要不变。新增 13 个标题对应到真实页面及检索字段，合计 9,530 个。按目录顺序提取两套正文全部 TeX，并逐页对照 KaTeX 节点，合计 20,750 处，含块级 4,195 处。两版公式序列摘要一致，也与[构建前的预期](graph-paths-expected.json)相符。未逐项复核每个数学命题。 |
| [本地搜索](graph-paths-search.json) | 对两份产物各做 744 次查询，命中集合与前 16 项顺序逐次相同。78 个指定首项的用例全部对上，三个预留空查询无结果。每版 187 个索引分片，查询各读取 186 个，其余文件另有传输校验。40,831 对分值有浮点差，最大绝对差约 5.92×10⁻¹²。这里比较两份站点的结果，未把 744 项全记成语义正确。 |
| [内部链接与来源面板](graph-paths-checked.json) | 每套检查正文区 13,140 处站内页面链接，其中 10,228 处带锚点，均能对应到页面和标识符。866 个先修入口、2,473 个相关阅读入口和 310 个代码入口与目录一致。323 个先修显示名与目标标题不完全相同，检查按稳定编号和目标地址进行。549 个来源面板中的 2,200 项逐条核对标题、位置、版本和主机。项目内 814 个 Git 文件或目录对象已在本地 Git 历史中对上，未声称私有项目对匿名读者可访问。 |

全站 `npm test` 通过 656 项，无跳过。两次构建都提示部分前端文件压缩后超过 500 kB，性能提醒仍保留。实测使用 Node 22.23.2、VitePress 2.0.0-alpha.16，旧生代上限普通站 5,120 MiB、分包版 4,864 MiB，半空间上限 8 MiB。两个进程依次运行，含启动、输入与资源检查分别约 418 秒和 405 秒。约每三秒采样，构建进程树私有字节采样最大值分别为 6,169,452,544 与 6,021,738,496。Windows 报告的可用提交空间最低约 567 MB 和 784 MB。采样会遗漏瞬时峰值，不能用这些上限保证其它机器的构建成功。

## 读者操作与文件

[普通站浏览器检查](graph-paths-browser-normal.json)和[分包站浏览器检查](graph-paths-browser-pages.json)各在新的 Playwright CLI 会话进行。每站都走 320 × 900 暗色与 1280 × 900 亮色窗口。共 64 次访问改动页、52 次从搜索框点首项到新标题、20 次浏览器文件落盘。没有发现整页横向溢出、页面错误、请求失败或水合不一致。宽度模拟不替代实体设备。核查动作集中在本次改动，未把 556 页都称作逐页手动操作。

从 603 进入原始论文，把查询与键改为每头 16 维，核对 655,360、36,962,304、1,776 和 1,488 四项数值，正文有 33 个 MathML 节点。从 1508 到教室实验，按编号查三步，先因资料不足停下，再筛到松木教室。收藏两文，打开“我的阅读”，核实两条收藏及最近阅读小节，点回原文，四组窗口中标题均回到距顶部 85 像素。随后在测试会话取消收藏。查看了两种宽度的实际截图。四对截图三对字节一致，桌面带读图在侧栏坐标 (231, 464) 的红通道相差 1，其余像素相同。

[普通站下载](graph-paths-downloads.json)从 304 个引用页面找到 198 个现用包，逐件 GET、比较字节、检查 ZIP 成员和 828 处包内相对文件引用。[分包站下载](graph-paths-pages-downloads.json)有 169 个站内包和 564 处包内相对引用。其余 29 个转为预演附件地址，已逐项比对涉及哪些页面。上述引用检查不包含外部网页、文件内锚点或解读每个依赖的再分发权。

[普通站的 3,520 项](graph-paths-assets-normal.json)与[分包站的 3,483 项](graph-paths-assets-pages.json)由本地预览按请求读取已固定的文件，逐一 GET 并对 Git blob。分包站另查 29 个附件与 20 个历史包的原站内地址，49 项均按计划返回 404。下面的打包步骤实际取用对应文件，不把目录映射带到解包端。

## 一次磁盘错误和一次完整传输

第一次在继承 NTFS 压缩属性的接收目录里复验，已经完成压缩流回放，解包写文件时出现 `OSError [Errno 28]`。首轮未验收。保留错误位置为 `publishing/site_release.py` 的 restore 调用 checksum 写出块。事后无法只凭当时的剩余字节判断具体原因。重跑采用新建的非压缩接收目录，复查余量后重新打包、下载、解包。原有缓存和上游文件未清除。

[本地传输器](preview-transport.py)新增双盘路径。先用同一打包器只计压缩流字节和摘要，再在工作盘临时目录写出第一份真实包，两次结果必须相同。另一块盘既要容纳收到的副本，也必须容纳按未压缩大小计算的全部文件。预留每项分配空间和两盘各自的额外余量，传输前再次检查。单盘默认路径不变。发布端的实际消费代码没有改动。

[成功重跑](graph-paths-transport.json)对应同一提交和 `first-edition-rehearsal`。逐件核对 4,101 个公开目录 Git 对象，排除两份合计 42 字节的 .gitignore。其余 6,257 个文件实际合计 803,008,424 字节，压缩包为 298,749,668 字节。经本机回环地址传输网页包和 29 个单独附件，共 30 次响应，合计 1,037,418,503 字节。解包后再次遍历文件、读回、核对路径、字节数和摘要。另用 753 个入口和 5,504 个其余地址覆盖所有 6,257 个站点文件，按 HTTP 实际响应核对。站点生成的地图包含线上形式的网址，本次访问只走 127.0.0.1。传输期间采样最低余量为接收盘 1,152,528,384 字节、工作盘 437,493,760 字节。临时目录随检查结束清理。未保存可供正式发布的归档。

actionlint 1.7.12 的程序摘要与已有记录一致，实际重新检查工作流语法。`publishing` 目录 11 个本地测试通过。正式阶段仍要从冻结输入使用正式标签重建，核查上传、公开仓库、托管工作流、线上访问和实际链接。

## 新外链和边界

[增量外链检查](graph-paths-external.json)把原本 5,303 处外部引用按既有更正表对齐。两套网页各有 5,331 处，没有丢失旧引用。新增 28 处涉及八个去掉片段后的地址，六个收到 200 响应。两份预印本逐字节与原件相同，BLEU 论文的第 2、5 页对回相关段落。GitHub 的两处行号按固定提交的文件长度和相应代码核对。HTML 标记、PDF 内部页数和 Git 文件范围不能证明浏览器必然滚动到了正确位置。

会议版的[摘要页](https://proceedings.neurips.cc/paper_files/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html)及 [PDF](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf)访问超时。[直连与代理复查](graph-paths-external-retry.json)仍超时，另用 curl 将连接时限调到 28 秒，两条都没有收到 HTTP 状态。文件页码依据同日早先保存的[原件与摘要](../manifests/attention-versions-20261213.json)核过。暂不据此修改引用或判断原站永久失效。上轮受限制的八个外部入口没有在本轮宣布恢复。阅读范围、许可证及 Lab114 的原声分发仍按各自证据处理。

## 复核方法

使用本次的检查脚本和指定构建输入。复查旧结果时另存原记录，采用空的本地输出目录，避免覆盖历史材料。原批输入保持在 HEAD，脚本可从后续维护提交单独取到 research 下。需常规项目依赖、本地 Python 的 psutil、markdown-it-py、requests、PyMuPDF 和可执行 Playwright CLI。PORT 分别用 4339 和 4340，MODE 依次用 normal 和 pages，WORK 为预览目录，CLI 为 Playwright CLI 的 JS 文件路径。网络代理参数按实际条件传入，记录中没有凭据。

1. 本次构建调用 `node --max-old-space-size=5120 --max-semi-space-size=8 research/first-edition-review/local-book-preview.mjs build normal WORK REV`，pages 改为 4864。REV 取开头的完整提交。另设 `GOMEMLIMIT=480MiB`、`GOMAXPROCS=3`、`RAYON_NUM_THREADS=3`。工作目录是预览缓存根目录下新建的 NTFS 压缩目录。此次用临时监视脚本调用，后整理成 [Windows 复跑入口](joined-build-windows.py)，复跑可直接传 WORK MODE。整理后的入口做了语法、内存采样和日志摘要读取检查，未再次执行两个大构建。取样文件和屏幕截图留在原目录。
2. 以下命令从项目根运行，脚本名相对 `research/first-edition-review/`。用 `node local-preview-index.mjs WORK graph-paths code-review graph-paths` 对照旧站和提交中已有的预期，再用 `node local-preview-search.mjs WORK graph-paths`。运行 `npm test`，保留 UTF-8 输出在 WORK/test.log。
3. 每个模式分别执行 `python -B -X utf8 joined-book.py WORK MODE PORT browser CLI` 与 `python -B -X utf8 joined-book.py WORK MODE PORT files`。各次临时服务器在检查后随管道关闭。[浏览器用例](joined-book.js)、[启动和核对](joined-book.py)。然后执行 `python -B -X utf8 joined-book-check.py WORK`。
4. 在另一卷的 WORK 下准备空的普通目录 physical，工作盘保留已有的 tmp 目录。执行 `python -B -X utf8 joined-build-windows.py WORK transport 4340 ACTIONLINT`，最后一个参数传已核对的程序路径。该入口把本次的磁盘采样和 `joined-book.py WORK pages 4340 transport ACTIONLINT --split-scratch` 合并成一步。接收目录、临时包、工作流均用于本地复验。
5. [外部检查](joined-book-external.py)传 WORK 和可选代理，[重查](joined-book-retry.py)仅针对本轮两个超时入口。新结果必须单独保存，若站点恢复，不能照搬本轮的失败断言。最后运行 `python -B -X utf8 joined-book-summary.py WORK` 交叉核对本轮记录。
