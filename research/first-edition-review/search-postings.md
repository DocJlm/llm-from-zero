# 打开搜索框后，多久才能看到第一个结果？

同一份教材中搜“十秒为什么”，再改成“模型卡上的”。在同一标签页中关闭再开两次，每次重复这两个词。初次打开要取回索引，改词时索引已到，重开时还可能命中短期缓存。三种时间分开看。

2026-12-10，本地 Vite 预览，Chromium 独立会话，视口依次为 320 深色、1280 浅色、360 浅色、1280 深色，高均为 900 像素。每个构建各 4 次首搜、8 次重开、12 次换词。沿用[原操作脚本](./local-search-baseline-20261209.js)，从脚本准备点按钮或换词计到预期论文链接出现在首位，含输入、检索防抖、自动化等待和当时的机器负载。各阶段先后执行，未随机交错。以下为中位数，单位毫秒。

| 构建 | 首次 | 重开 | 换词 | 索引资源解码字节 | 编码后响应正文字节 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [原版](./search-postings-before.json) `a49ae0fd9` | 3847.5 | 243 | 227 | 40,188,978 | 10,552,725 |
| [压缩版](./search-postings-after.json) `4dc5413fd` | 904 | 288.5 | 233.5 | 12,292,578 | 5,545,855 |
| [带提示版](./search-status-timing.json) `2e146eb94` | 895 | 245 | 231.5 | 12,291,979 | 5,544,362 |

带提示版首搜四次为 887、878、903、907 毫秒。与原版相比，首搜中位数下降约 76.7%，索引响应正文字节减少约 47.5%。首次期间观测到的最长任务由每次 1,679 至 1,721 毫秒，降到每次 53 至 65 毫秒。网络请求时间和长任务都可能包含在总时间里，不能与总时间相加。重开和换词没有呈现相同收益，第一次压缩构建的重开中位数还增加了 45.5 毫秒。没有把各版本间几毫秒的差距解释成稳定变化。

[压缩版汇总](./search-postings-render.json)与[带提示版汇总](./search-status-render.json)只覆盖本地普通构建。实际公网的带宽、缓存策略、设备和其他任务都会影响速度。

## 为何能少读一些数据

一个词可能出现在上百个小节。原索引按字段记录“小节编号 → 词频”。例如正文里小节 7 出现一次，9 出现三次，40 又出现一次。按编号从小到大，从 −1 起算，三个差值就是 8、2、31。每个差值乘二，遇到多次出现就加一并紧跟次数。得到 16、5、3、62，末尾加 0 表示这个字段结束。字段号另存。实际写入时每个字符带五位数字和一位继续标识。构建时逐词解回去比对。

[构建插件](../../docs/.vitepress/book-build-memory.mjs)只给根语言的生产索引换存储格式。[编码与还原](../../docs/.vitepress/search-postings.mjs)保留每个小节的地址、标题、字段长度和全书统计量。取回的仍是一个完整文件。浏览器把词按首个 UTF-16 码元分组，输入关键词后，在相应组中找所有匹配前缀的词，再还原这些词的文档编号和次数。多个前缀重叠，词条也只还原一份。原始查询仍完整交给 MiniSearch 计算分数和排列结果。

这一步依赖本站固定分词、默认小写处理和关闭模糊匹配的设置。新的搜索模式可能需要更多词，指定额外查询参数、通配查询或模糊匹配时使用完整索引。保留原来的 30 秒复用窗口。对话框仍由 VitePress 管理。没有把查询发给第三方，也没有在首页预先取全文索引。

参考 [MiniSearch 7.2.0 的加载与查询接口](https://github.com/lucaong/minisearch/blob/v7.2.0/docs/classes/MiniSearch.MiniSearch.html)、[Vite 插件接口](https://vite.dev/guide/api-plugin.html)和 [VitePress 本地搜索](https://vitepress.dev/reference/default-theme-search)。核读安装的 MiniSearch 7.2.0 的序列化、恢复、查询和前缀评分代码段，以及 VitePress 2.0.0-alpha.16 的虚拟索引模块生成与默认搜索组件。锁定 Vite 7.3.6，插件文档示例取自相邻的 7.3.5，按项目实际构建复核。新增[提示适配](../../docs/.vitepress/search-status.mjs)使用默认主题已有的搜索状态与焦点范围，不改依赖目录。升级时需重查默认组件、虚拟模块、分词与索引版本。结构不符的样例见[适配测试](../../tests/search-status.test.mjs)。

## 怎样确认没有漏掉检索内容

1. 用[旧索引](./search-postings-index-before.json)做压缩和还原，得到与原始字符串逐字节相同的结果。用[第一次压缩构建](./search-postings-index-after.json)还原后重算 SHA-256，与生成模块前的摘要一致。各自的 152 条查询在同一个构建内逐项比对全量加载与按需还原，所有返回对象一致，包括排序、匹配与分数。
2. [跨构建比较](./search-postings-compare.json)用带锚点的完整网址匹配小节。9,130 个小节中有 5,089 个内部编号改变。逐个比较标题、上级标题、字段长度和 197,485 个词的 3,787,963 条字段与小节词频，全部相同。
3. 两份查询列表有 54 条重合，其中 23 条的返回摘要完全相同。其余 31 条在**两份全量索引**之间比较，命中集合一致，按网址匹配的最大分数差约 6.82 × 10⁻¹³。两次构建的字段平均长度也有末位差异。7 条查询在第 16 项以后发生换序，换序位置两边的最大分差约 1.78 × 10⁻¹⁴。54 条查询在界面展示的前 16 项均保持原顺序。这项比较未穷举全部查询。
4. [带提示版](./search-status-index.json)复核解码还原后的全量 SHA-256，并取以上两份查询的并集，共 250 条。同一构建内逐条核对全量加载和按需还原，完整返回对象一致。另将全部 9,130 个搜索目标与本次实际输出 HTML 的 id 比对。覆盖 502 篇正文、7 个导航页和 3 份实验附页。

[本批测试](./search-status-test.json)通过 592 项。[构建](./search-status-build.json)仍有大分块警告。另核 12,052 处中文站内链接、2,016 条来源记录、20,007 个公式标记和 148 个 ZIP。来源可用性、公式推导正确性和全部实验的训练效果仍需分别判断。本批没有做发布分包、上传附件或公网部署。

## 网络变慢和加载失败是两种情况

在 360 像素浅色视口中，等首页就绪后通过 Chromium 的[网络仿真规则](https://raw.githubusercontent.com/ChromeDevTools/devtools-protocol/master/pdl/domains/Network.pdl)将下载上限设为每秒 500,000 字节，上传上限为每秒 125,000 字节，延迟设为 120 毫秒。先输“GPU显存”，按 Escape 关闭，再打开并换成“只认文档编号”。记录从准备第一次按搜索按钮到第二个词出现预期首条的总时间，包含中间特意等待 800 毫秒和截图的时间。

| 对照 | 请求途中 | 完成后 | 本次总时间 |
| --- | --- | --- | ---: |
| [压缩版](./search-postings-limited.json) | [输入框下方空白](../../output/playwright/search-postings/loading.png) | [Lab10 在首位](../../output/playwright/search-postings/result.png) | 12.48 秒 |
| [带提示版](./search-status.json) | [提示可以先输入](../../output/playwright/search-status/loading-360.png) | [Lab10 仍在首位](../../output/playwright/search-status/ready-360.png) | 12.16 秒 |

带提示版只请求一次索引，索引请求约占 11.42 秒。提示在关闭重开后仍可见，取得结果后消失。两组完成截图的 SHA-256 相同。两次样本不足以说明提示使检索变快。限速下仍在下载全量文件，下一步要优先评估缩小首次请求，同时保留正文匹配和全书统计量。

再用 [Playwright 请求拦截](https://playwright.dev/docs/network)做一次独立的 320 像素深色检查，只让索引请求失败。界面出现[网络检查与刷新说明](../../output/playwright/search-status/error-320.png)，没有误报为无匹配。撤销拦截，刷新并重开后，查询词仍在，能回到相同结果。网络错误和加载失败日志均按预期出现。两种场景都用 Enter 进入 Lab10，把滑块调到 70，再查一个不存在的字符串，确认此时才显示无结果提示。限速已在跳转前撤除。没有模拟全站离线或手机真机。

## 如何复核

本批检查使用 Node 22.23.2 和本地 Chromium。安装按项目锁文件进行。下面以 Windows PowerShell 为例，在独立验证副本、仓库根目录运行。先使用带提示的站点源码和本批检查文件，确认当前 `dist`、版本记录和构建日志相配。历史记录可能被同名检查覆盖，不要混用不同构建的索引文件。

```powershell
python -B -X utf8 research/first-edition-review/search-status-build.py test
python -B -X utf8 research/first-edition-review/search-status-build.py build
npm.cmd run preview -- --port 4267 --strictPort
```

确认本地中文首页成功响应，另开终端执行以下检查。令 `$cli` 指向已安装的 Playwright CLI 的 `playwright-cli.js`，并确保能使用本地 Chromium。四次计时与限速测试分开运行。

```powershell
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/search-status-index.mjs
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
python -B -X utf8 research/first-edition-review/search-status.py $cli timing
python -B -X utf8 research/first-edition-review/search-status.py $cli states
python -B -X utf8 research/first-edition-review/search-status-render.py
```

[复跑入口](./search-status-build.py)封装同样的 npm 测试和构建命令，记录实际 HEAD、退出码、耗时、日志摘要和末尾输出。本轮先用命令行内联脚本记录两个过程，随后整理出该入口，单独做了语法检查。测试与构建的 `commit` 表示运行时的源版本，复核脚本和说明可晚于该版本。

前两版的复现另用各自的站点源码、操作脚本和匹配的构建记录。分别运行索引 HTTP 核对、`search-postings-index.mjs before` 或 `after`、`search-postings.py $cli before` 或 `after`。跨构建脚本 `search-postings-compare.mjs` 在第一次压缩版上运行，唯一参数是保存为 `.mjs` 的原版索引模块路径，需匹配原记录的 SHA-256。此次仅在忽略目录保留副本。并发编入顺序可变，重新构建时应同时重取两个版本的证据。不要通过改摘要让不匹配的构建通过检查。
