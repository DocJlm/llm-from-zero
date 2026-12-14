# 改动三处正文后，参数、日志和图里的数还能对上吗？

2026-12-14 在私有提交 `6966a35fd8bd587cae01e825c670a94b2e191b0d` 上先构建三页，再分别构建普通整站与应用 Pages 下载规则的整站。两次完整构建输入相同，保留[上批整站](fractions.md)作逐页对照。[联合记录](tables-joined.json)只覆盖本地预演，未上传附件或部署。

## 三个可核查的问题

- [第 503 课](../../docs/zh-cn/course/05-text-language/embedding.md#count-tied-tables)用两个状态名称连接同一块参数。小表中改一个数，另一边是否跟着变，取决于共享的是否是同一个对象。再按两份 [Qwen1.5 文件头](../reading/handy-ollama-import-20261214.md)的 291 个名字逐个核对形状。在两份结构上分别打开和关闭绑定，独立参数数目都从 463,987,712 变成 619,570,176。关掉绑定是人工对照。大模型只在 meta 设备上建结构，没有读入整份权重。
- [第 805 课](../../docs/zh-cn/course/08-data-pretraining/training-stability.md#zero-in-the-log)拆开十次相同输入。用[固定代码](../reading/self-yuan-index-20261214.md)得到的原始零、微小正数和被过滤的 NaN 都可能写成 0.0。检查的对象是记录函数。
- [第 1004 课](../../docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md#matched-projections)对照 [Phi-3、MiniCPM5](../reading/self-oss-phi-20261214.md) 与 [Yi](../reading/self-spatial-yi-20261214.md)。同一份七项名单在不同结构上实际命中 64、168、224 个投影。检查还覆盖改错一个名字与无一命中两种情况。

[复算程序](tied-tables.py)核对前端数据，四项[定向测试](../../tests/tied-tables.test.mjs)绑定不同实验的记录。Node 22.23.2 下完整测试 696 项全部通过，无跳过。

## 浏览器看到了什么

最初两份局部构建只拷贝了 favicon，浏览器打开第 805 课时报告 stability-updates.svg 返回 404。当时的浏览器结果未采用。在[局部构建脚本](tables-preview.mjs)补入原图并核对 Git 对象和拷贝后，改用空目录重建两版并重测。修正只涉及研究脚本。整站和复测均未报告失败请求或客户端异常。

按[局部普通版](tables-ui-partial-normal.json)、[局部分包版](tables-ui-partial-pages.json)、[完整普通版](tables-ui-full-normal.json)、[完整分包版](tables-ui-full-pages.json)检查。每版各跑 320 像素深色与 1280 像素浅色，在 17、22 像素字号下切换两组尺寸、两种绑定。共核对 64 个状态。检查每段条宽、顺序、总数、说明和重置，键盘操作最小按钮高度为 44 像素。三个搜索首项均落在新标题，收藏和返回阅读位置通过，后两页的表格内容也在浏览器中核对。

以局部普通版 12 张练习图为基准，其余 36 张逐一比对，32 张文件摘要相同。其余四张逐像素检查后，所有差异都在桌面 22 像素字号下第二条图的右上圆角。三张各一个像素，另一张两个像素，单通道最大差值为 3。[记录](tables-checked.json)保留坐标和通道差，程序对照实际像素，未放宽其他区域。此项使用 Chromium 视口模拟，未替代真机验收。

## 整站复核

| 检查 | 两版结果 |
| --- | --- |
| [页面与公式](tables-index.json) | 每版 556 页，地图含外层入口共 557 项。原有 9,538 个标题层级保持，新增 3 个。20,761 处公式含 4,197 个独立公式，TeX 顺序摘要未变。 |
| [逐页和全词项比对](tables-postings.json) | 各自与上一版相比，553 页正文不变，三页与各自局部构建匹配。186、187 个搜索分片各自还原，统一按文档地址和词排序后，209,776 个词与 4,035,128 条词频记录一致。 |
| [查询](tables-search.json) | 755 个查询结果集合及前 16 项顺序一致，指定的 89 项全部首位命中，三个预期空结果保持。30,131 个匹配分数末位有别，最大绝对差约 1.27 × 10⁻¹¹。 |
| [链接与来源](tables-checked.json) | 每版 13,157 处本地链接、10,241 个片段定位，无未解析目标。549 个来源面板共 2,204 项。外部 2,038 个地址有 5,352 处引用。 |
| [新增外链](tables-external.json) | 增加九处引用、八个地址，页面均返回 200 且含目标文件标记。另取两个原始源码文件，比对 Git 对象、行号与本地使用的库文件。没有重新联网检查全部旧地址。 |
| [普通下载](tables-downloads.json)与[分包下载](tables-pages-downloads.json) | 198 与 169 个站内包，分别核 828 和 564 处包内相对引用。另读[普通版 3,520 项](tables-assets-normal.json)和[分包版 3,483 项](tables-assets-pages.json)映射文件，49 个被移出的地址在后者按预期返回 404。 |

[传输与恢复](tables-transport.json)含 11 项发布测试和 actionlint 1.7.12。站点压缩包 298,864,212 字节，另有 29 个附件 738,668,835 字节。去除两个实验目录的 .gitignore 后，恢复清单 6,257 个文件共 803,279,031 字节。全部经过回环 HTTP 读取，含 753 个读者路径和其余 5,504 个文件。

普通版与分包版构建进程各用 381.9 和 404.0 秒。均有分块大于 500 kB 的提示。三秒采样期间主机可用物理内存最低约 55 MiB，仍需留意构建资源。

## 复跑入口

按[上批环境](fractions.md)和前述 Qwen 资料准备独立副本，站点输入保持开头版本，另补入此批研究脚本。以下脚本名相对 research/first-edition-review。保留前批整站 OLD，准备空目录 SMALL 和 WORK，MODE 依次用 normal 和 pages。

1. 执行 `python -B -X utf8 tied-tables.py`，用 `node tables-preview.mjs MODE SMALL REVISION` 构建三页。用 `joined-build-windows.py WORK MODE` 构建整站。REVISION 为开头的完整提交。将 npm test 输出以 UTF-8 保存为 WORK/test.log。
2. 用 `local-preview-index.mjs WORK tables fractions`、`local-preview-search.mjs WORK tables` 和 `compared-postings.mjs WORK OLD SMALL tables fractions` 核对索引。
3. 在 SMALL 与 WORK 各用 `tables-ui.py DIR MODE PORT CLI` 跑浏览器，端口为 4361 和 4362。再用 `tables-site.py WORK MODE PORT files` 跑下载，端口为 4363 和 4364。执行 `tables-site.py WORK SMALL OLD`，截图需 Pillow。
4. 在同卷用 `tables-site.py WORK pages 4364 transport ACTIONLINT` 打包恢复。用 `tables-summary.py external SMALL OLD` 检查新链接，可附代理地址。最后用 `tables-summary.py WORK` 联合检查。Python 保持断言开启。
