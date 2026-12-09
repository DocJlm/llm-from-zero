# 打开搜索框，只取这次会用到的词

2026-12-10。在“十秒为什么”之后输入“模型卡上的”，什么时候能看到相应论文列在首位？前一次改动把索引压成一个约 5.54 MB 的响应。新版本第一次搜索只传了约 0.70 MB。第一次换词时又多取了四个文件，读者要多等一会儿。

## 把第一次换词单独算

继续使用[原来的操作脚本](./local-search-baseline-20261209.js)。本地 Vite 预览，桌面 Chromium 的 320 深色、1280 浅色、360 浅色、1280 深色四次独立会话，视口高 900 像素。每次先开搜索框查第一个词，再换第二个词，关掉重开并重复两轮。下表是从准备点击或换词到预期首条出现的毫秒中位数，包括输入、防抖、浏览器处理和脚本等待。两版按先后顺序测，未随机交错。

| 动作 | 各版次数 | [整份索引](./search-status-timing.json) `2e146eb94` | [按需取回](./search-parts-timing.json) `c180134ef` |
| --- | ---: | ---: | ---: |
| 第一次查“十秒为什么” | 4 | 895 | 389 |
| 第一次改成“模型卡上的” | 4 | 236 | 328.5 |
| 关掉重开查第一个词 | 8 | 245 | 246.5 |
| 再改成第二个词 | 8 | 228.5 | 228 |
| 合并所有换词 | 12 | 231.5 | 232 |

只看最后一行会漏掉首次换词多出的 92.5 毫秒。新版四次首搜分别是 396、388、379、390 毫秒，中位数减少约 56.5%。首搜期间旧版每次观测到的最长任务为 53 至 65 毫秒，新版没有观测到浏览器上报长任务。样本少，不能把几毫秒的差异或某一次的等待完全归因于网络。

四次首搜取回的清单编码响应正文都是 585,901 字节，另有四组词条，共计 695,134 字节，相比旧版的 5,544,362 字节减少约 87.5%。换词后累计 806,442 字节，后两轮未多取分组。这里只加索引相关的 `encodedBodySize`，不含请求头、响应头或页面模块。[成品搜索清单](../proof-pages-v1/production-search.json)的 `asset.bytes` 仅为磁盘上入口模块的 2,562,162 字节。普通构建全部索引文件共 12,324,614 字节，略大于旧版的 12,291,979 字节。

## 为什么不直接拆成许多小文件

输入一个字，前缀搜索要找出以它开头的所有词。例如“模”还可能匹配“模型”。[拆分脚本](../../docs/.vitepress/search-split.mjs)按原序合并连续且首个 UTF-16 码元相同的词，同一段尽量放进一个文件。一个大段可以独占文件，普通构建最大文件为 138,010 字节。多个文件可以包含同一个首码元，查询时取全，按清单顺序拼回。完整保留文档编号、字段长度、标题和全书统计量，继续由 MiniSearch 打分。

用[上一版冻结索引估算](./search-parts-plan.json)六个目标大小。对固定的 250 条查询，分别从空缓存开始，按 32 KiB 拆成 349 个文件，清单和所需分组的 JSON 平均共 2,624,633 字节。64 KiB 得到 175 个文件，平均 2,625,247 字节，只多 614 字节，故采用 64 KiB。估算没有加模块包装或 HTTP 压缩，也没测时间。重新构建会改变小节编号与词条排列，本次普通版实际为 172 组。

[构建插件](../../docs/.vitepress/book-build-memory.mjs)在大索引上输出带内容摘要的静态文件。[浏览器加载代码](../../docs/.vitepress/search-reuse.mjs)沿用 30 秒内重开对话框的复用逻辑。同组请求可以共用，失败的请求会移出缓存。当前设置关闭模糊匹配，按前缀选组。通配、额外查询选项等路径可退回全量。打开的对话框有自己的引用，30 秒后仍可能保留已取的分组。静态请求不带原始检索词，分组请求限定同源，不带凭据和来源页。托管方根据请求的文件组合仍可能推测部分首码元。首次访问未缓存的分组需要网络。

实现参考 [Rollup 输出静态资源](https://rollupjs.org/plugin-development/#this-emitfile)、[Vite 插件接口](https://vite.dev/guide/api-plugin.html)、[Fetch 请求选项](https://developer.mozilla.org/en-US/docs/Web/API/RequestInit)和 [Playwright 的响应替换](https://playwright.dev/docs/api/class-route#route-fulfill)。插件文档与项目锁定版本有差异，分别对照本地 Rollup 4.63.3、Vite 7.3.6、VitePress 2.0.0-alpha.16 的接口或源码段，以本次运行结果为准。升级时要复查虚拟模块、分词和搜索组件的调用方式。之前的词频编码和依赖核对见[三版首搜记录](./search-postings.md)。

## 断网、损坏和迟到的请求

- [限速和断网记录](./search-parts-states.json)与[整份索引版](./search-status.json)从已载入的首页开始，360 × 830 视口设 120 毫秒延迟，下载上限每秒 500,000 字节，上传上限每秒 125,000 字节。查“GPU显存”，等 800 毫秒，截图并关闭，重开改成“只认文档编号”。从第一次准备打开到 Lab10 被选中，两次单样本分别为 12.16 秒和 2.55 秒。新版只取一份清单和后一个词所需的五个分组，共 739,061 字节。这里包含关开操作和主动等待。另在 320 深色视口阻断清单一次，解除阻断并刷新后恢复输入。两次均回车进入 Lab10，按 End 到第 70 种，另查不存在的词。
- [晚到与完整性检查](./search-parts-race.json)从嵌套课程页查“把脚本名换回”，暂扣其中一个文件。改查“只认文档编号”并选中 Lab10 后才放行，原结果没覆盖新词。接着把“单个注意力”的一个响应替换成状态 200、内容为 `[]` 的文件。Chromium 拒绝不匹配的 SHA-256，界面没有残留上一条结果，回车没有误跳。恢复原响应，清空并重新输入，只有损坏文件请求了第二次，点击结果能到缓存分配一节。
- 实际查看[等待](../../output/playwright/search-parts/loading-360.png)、[命中](../../output/playwright/search-parts/ready-360.png)、[清单失败](../../output/playwright/search-parts/error-320.png)、[分组失败](../../output/playwright/search-parts/part-error.png)四张窄屏截图。两种失败分别给出刷新和重新输入的操作提示。未做真机、辅助技术或公网测试。

## 召回和顺序分别核对

[普通版逐文件检查](./search-parts-index.json)核对 172 个分组的磁盘内容、本地 HTTP 响应、摘要和行数，解码后完整索引的 SHA-256 与构建前一致。原 250 条查询另加每组一个可分词的样例，共 422 条，覆盖全部分组。与同一索引的全量搜索逐对象一致，另核了通配查询。[跨构建比较](./search-parts-compare.json)按完整网址匹配 9,130 个小节，3,725 个内部编号变化。标题、上级标题、字段长度、197,485 个词的 3,787,963 条词频一致。

两版共有的 250 条查询，命中集合和前 16 名顺序相同。194 条的结果摘要完全一致，其余查询按同一网址匹配的最大分数差约 2.27 × 10⁻¹³。字段平均长度的末位也有变化。7 条在第 16 项之后有换序，换序位置两边的分差最大约 4.44 × 10⁻¹⁵。以上为固定样例，未穷举全部输入。

## 分包后，再从课程页搜一次

[普通构建记录](./search-parts-build.json)和[测试结果](./search-parts-test.json)对应 `c180134ef`，597 项全部通过。[普通成品复核](./search-parts-render.json)检查 502 篇内容及 7 个导航页的 12,052 处中文站内链接和 2,016 条来源记录。428 页含 20,007 处公式标记，含 4,166 处行间公式。9,130 个搜索目标在 512 页中均能找到唯一锚点，含 3 份实验附页。这里检查的是标记和目标存在性，技术推导、外部来源时效与许可还要分别审查。

[本地预演](./search-parts-stage.json)开始于 `f058afc0f`，与普通构建的 docs、scripts、tests、包配置、锁文件和预览配置经 Git 比较一致。两次都出现大分块警告。[文件清单核对](./search-parts-files.json)遍历 515 个 HTML 文件，核对两边目录页面的标识、公式数量、链接和站点地图。普通目录 1,546,784,653 字节，预演站 6,007 个文件共 739,804,061 字节。按打包脚本的十进制 1 GB 上限计算，余 260,195,939 字节。

148 个当前 ZIP 中，119 个留在站内，29 个另放本地附件目录。20 个历史包留在原处和普通构建。49 页共 60 个附件链接改到预留地址，检查静态页面及客户端模块。逐个对照两边当前位置的文件大小或摘要与[归档记录](../reader-archive-audit-v1/production-downloads.json)。未把全部 ZIP 都按网络下载重测。

[预演站搜索核对](./search-parts-pages.json)通过本地 HTTP 取回清单和全部 175 个分组。两次构建有 3,941 个小节编号变化，按网址对照的标题、字段长度与全部词频一致。同一批 422 条查询在预演版内部做全量和按需比较，完整返回对象相同。与普通版相比，命中集合、前 16 名顺序也一致。不能拿普通版的分组文件补齐另一版的清单。发布和清缓存时需要让页面、入口模块与它引用的文件来自匹配的构建。

[浏览器记录](./search-parts-ui.json)覆盖 320 深色、360 和 1280 浅色。每次从搜索进入命令行课，再搜到 Lab10。另经实验目录逐项操作 70 种分法，下载第三编实验包并核对 SHA-256。预留的 `conditional-ddim.zip` 地址在单页跳转与刷新后相同，浏览器没有请求该附件。[汇总记录](./search-parts-summary.json)只对应本地预演，未创建发布标签、上传附件、公开仓库或部署 Pages。正式上线前仍须按最终版重做分包及验证。

## 如何重做

在独立核查副本按项目锁文件准备依赖，在仓库根目录操作。记录脚本会写回同名 JSON。普通版测试和构建记各自运行时的 HEAD。后补的分析脚本和证据可晚于该版本。用已安装的 Playwright CLI 入口 `playwright-cli.js` 的实际路径给 `$cli` 赋值。两个构建按顺序运行。

```powershell
python -B -X utf8 research/first-edition-review/search-status-build.py test search-parts
python -B -X utf8 research/first-edition-review/search-status-build.py build search-parts
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
```

预览启动后另开终端，检查普通版。计时和故障测试分开跑。

```powershell
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/search-parts-index.mjs
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
python -B -X utf8 research/first-edition-review/search-parts.py $cli states
python -B -X utf8 research/first-edition-review/search-parts.py $cli race
python -B -X utf8 research/first-edition-review/search-parts.py $cli timing
```

旧版索引仅存于忽略目录，跨版比较需先由旧构建保留与 [旧记录](./search-status-index.json) 摘要完全匹配的模块副本，保存为 `.mjs`。下列命令以本次本地副本为例。不同的重新构建可能分配不同编号，不能只替换文件摘要。缺旧输入时可独立做上面的普通版检查，需另留一整套新基线才能重做跨版结论。

```powershell
node research/first-edition-review/search-parts-plan.mjs .references/search-parts/baseline.mjs
node --max-old-space-size=6144 research/first-edition-review/search-parts-compare.mjs .references/search-parts/baseline.mjs
python -B -X utf8 research/first-edition-review/search-parts-render.py
```

结束普通预览。运行 [本地分包脚本](./search-parts-stage.py)，把它输出的新目录绝对路径保存到 `$folder`。只在预览中提供其 `pages` 子目录。下方最后三条在预览就绪后用另一个终端执行，结束后关闭预览。

```powershell
python -B -X utf8 research/first-edition-review/search-parts-stage.py
python -B -X utf8 research/first-edition-review/search-parts-rehearsal.py $cli $folder files
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4268 --strictPort --outDir "$folder/pages"
node --max-old-space-size=6144 research/first-edition-review/search-parts-pages.mjs $folder
python -B -X utf8 research/first-edition-review/search-parts-rehearsal.py $cli $folder ui
python -B -X utf8 research/first-edition-review/search-parts-rehearsal.py $cli $folder summary
```
