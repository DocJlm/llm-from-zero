# 从分享链接读到一半，为什么列表里找不到这篇文章？

2026-12-10。在 360 像素的浏览器里打开显存账本，在网址末尾加上 `?via=class&week=3`。向下读到“先作一组明确约定”这一段。旧页面已经保存了滚动距离 6,593 像素，打开[我的阅读与收藏](../../docs/zh-cn/reading.md)却看到[空列表](../../output/playwright/reading-address/before-recent.png)。旧组件写入的地址带着查询参数，列表查找时只用目录中的地址。直接访问以 `.html` 结尾的文件也会遇到同样的问题。

## 怎样认出同一篇

[保存进度](../../docs/.vitepress/theme/components/ReadingProgress.vue)和[列出最近阅读](../../docs/.vitepress/theme/components/ReadingLibrary.vue)现在共用[地址处理和旧记录查找逻辑](../../docs/.vitepress/theme/utils/readingBookmark.js)。保留站点前缀和文章路径，去掉路径末尾的 `.html`，新写入的文章进度不带查询串和小节片段。浏览器地址本身不变。实现前核对了 [VitePress 的路由说明](https://vitepress.dev/guide/routing#generating-clean-urls)、项目锁定的 2.0.0-alpha.16 路由代码和本书目录。在线文档的版本较新，下面的结果来自本地构建。当前 502 篇文章都能用干净路径区分。若以后某个查询参数会切换正文版本，届时需重新决定阅读进度是否共用。

- 读取旧记录时先查标准地址，再从本书的进度键中找同一篇的其他地址。每条记录内部的路径必须与原键一致，取更新时间较新的记录，时间相同时优先使用标准地址。旧键留在原处，未批量删改，也未清除旧键中已有的查询串。
- 合并后再过滤回到页首的记录，避免已经读回开头的文章又被旧位置带到中间。浏览器不允许枚举存储时仍尝试读取标准地址。若完全禁用存储，无法持久保存进度。
- [新增测试](../../tests/reading-address.test.mjs)按目录逐篇查五种地址写法，再查记录合并、回顶、错误路径、损坏内容与受限存储。原组件及工具保留 Datawhale easy-vibe 的 CC BY-NC-SA 4.0 标注。

## 同一份测试走了哪些路

[浏览器操作](./reading-address.js)与[核对程序](./reading-address.py)在独立的本地 Chromium 会话中运行。每例先清除测试会话下本书的模拟进度，打开文章、滚动到选定段落、进入阅读列表。如果能找到文章，先点回去，再用另一个查询串直接重开。这些参数是测试用的。每种地址分别在 360 和 1,280 像素下测一次。

| 入口 | 页面 | [旧版能找到](./reading-address-before.json) | [新版能找到](./reading-address-after.json) |
| --- | --- | ---: | ---: |
| 查询串，包括中文编码和重复参数 | 显存账本、Kimi Linear 家族和论文、卡片实验 | 0/8 | 8/8 |
| 文件后缀加查询串 | 第 1615 节 | 0/2 | 2/2 |
| 仅文件后缀 | 显存账本 | 0/2 | 2/2 |
| 目录中的常规地址 | 显存账本 | 2/2 | 2/2 |

[新版截图](../../output/playwright/reading-address/after-recent.png)中显存账本只有一项，位置为 51%。在独立的旧记录测试中，为同一篇写入三份不带段落字段的旧进度，依时间先后分别为 1,250、1,650、2,090 像素。旧版点回去到 1,250，新版到 2,090。随后指定显存账本中讲推理缓存的小节，两次构建中标题都落在距离视口顶端约 124 像素处。

## 为什么要复核整段文字

首次复测中，脚本按正文全部子元素的下标取回段落，遇到一次文字不一致。那次日志没有记下具体页面，不能归因到某一篇。原脚本完整复跑通过，另做了一次[控制加载顺序的实验](./reading-address-late.js)，用[请求拦截](https://playwright.dev/docs/mock)暂缓第 1615 节的交互代码，等同一段出现 850 毫秒后再放行。没有修改静态文件。下标从零开始。

| [三个时点](./reading-address-late.json) | 已载入的示例数 | 所有子元素中的下标 | 段落中的下标 | 段首距视口顶端 |
| --- | ---: | ---: | ---: | ---: |
| 分享链接打开后 | 6 | 401 | 316 | 88.84 px |
| 从列表返回，示例仍在等待 | 0 | 397 | 316 | 89.33 px |
| 放行示例后 | 6 | 401 | 316 | 88.84 px |

等待时若仍去找 401 号元素，会读到另一段。原文“假设真实速度恒为1”仍在视口内，段首偏差不足半个像素。这个对照说明按所有子元素编号取样会误判。

[另一份操作脚本](./reading-address-passages.js)只在同级普通段落中编号，并在第 1615 节等待六个示例和终点对照图就绪。首次阅读时让目标段落高度的四分之一处靠近视口上方 128 像素参考线，记录实际比例。每次返回都要求整段文字、小节标识相同，且按原比例折算的位置距参考线不超过两个 CSS 像素。14 组各测从列表返回和换查询串直达，[28 次核对](./reading-address-passages.json)均通过，本次同宽复测最大偏差为 0。只在会话中比较全文，记录中保留短摘、段落序号和几何数据。

另用[原有的五篇文章](./reading-position.md)复测 1280 → 360、320 → 1280 和 360 → 360 三种组合。[15 组](./reading-address-reflow.json)都能回到原段落，最大偏差 0.484375 个 CSS 像素。[窄屏截图](../../output/playwright/reading-position/address-narrow.png)能看到图像扩散课第 6.15 节前的原段落。这里不要求换行后视口内的第一个字保持不变。

## 全站检查与边界

- 旧站使用 `88e539a29` 的普通构建。新站以 `feed430af` [运行测试](./reading-address-test.json)和[构建](./reading-address-build.json)，610 项测试通过，仍有压缩后超过 500 kB 的分块提示。
- [静态复核](./reading-address-render.json)覆盖 509 个目录页、12,067 处正文区中文内链、2,018 条来源记录、20,030 处公式标记及 9,136 个唯一搜索目标。[173 个索引分组](./reading-address-index.json)与完整索引的 436 条查询结果一致。“从分享链接读到一半”和“我的阅读与收藏”都将阅读页排在第一位。
- [本地下载](../reader-archive-audit-v1/production-downloads.json)从 245 个页面核到 148 份 ZIP，未发现损坏的顶层包或缺失的包内相对文件引用。未检查嵌套 ZIP 内部、外部链接和包内锚点。
- 检查限于本地普通构建和模拟视口。没有测实体手机、跨设备、公网、全部来源的时效与许可，未重新进行分包部署预演。早期预演 `3819ec292` 仍需在正式发布前更新。

## 路由教程阅读范围

[逐篇笔记](../reading/easy-vibe-routing-20261210.jsonl)对应 easy-vibe 固定版本 `130e9b75b28b524e8cc74e615fd9733a4e2b330d`。英语、繁中、德语、西班牙语、法语、日语、韩语、阿拉伯语和越南语各一份。九份都映射到[简中原作记录](../reading/easy-vibe-root-35.jsonl)第 1 行。共 6,660 个非空行，单独读 3,596 行，复用内容相同的 3,064 行。繁中对简中，其余非英语译本对英语，按非空行顺序比对去掉首尾空白的内容。各自保留原文件行号。

[核验脚本](../reading/easy-vibe-routing-20261210.py)检查文件清单、字节数、Git blob 和 SHA-256。[语法结果](../reading/easy-vibe-routing-20261210.json)按 135 个 JavaScript 示例出现位置登记，其中 127 个不同文本。同一版本的四个路由配置片段、一段有两种并列写法的加载示例和一段组件选项单独解析时不通过，九种译本合计 54 处。补足外围语法或拆开两种写法，额外 63 次按位置计的检查均可解析。Node 只做语法检查，未执行上游代码。原文件保持不变，未测试组件或服务器。语法通过也无法证明路由能匹配。例如手写 Hash 路由拿参数模板直接与具体路径作字符串比较，History 类调用的匹配方法也没有在该类里定义。

[固定文本清单](../reading-audit-20261108/text-queue.json)本批为 4,206 条，按实际登记范围有通读笔记的 1,287 条，非教程 952 条，重复版本 1,044 条，尚缺精确记录 923 条。译本映射没有重复增加原作通读数。

## 本地复查

在验证副本的仓库根目录运行，保留本批旧版对照文件。构建和复查会更新同名记录。普通构建所需站点依赖应已安装。

~~~powershell
$qa = 'research/first-edition-review'
python -B -X utf8 "$qa/search-status-build.py" test reading-address
python -B -X utf8 "$qa/search-status-build.py" build reading-address
node research/proof-pages-v1/check-search-index.mjs
python -B -X utf8 research/proof-pages-v1/check-production-math.py
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
~~~

保持预览，在另一终端将 `$cli` 设为本地 Playwright CLI 的 JavaScript 入口。以下命令结束后关闭预览。原脚本保留两版对照，遇到下标取样差异时需同时查看延迟加载和整段对照结果。

~~~powershell
$qa = 'research/first-edition-review'
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node --max-old-space-size=6144 "$qa/split-ties-index.mjs" reading-address
python -B -X utf8 "$qa/reading-address.py" $cli after
python -B -X utf8 "$qa/reading-address-late.py" $cli
python -B -X utf8 "$qa/reading-address-passages.py" $cli
python -B -X utf8 "$qa/reading-address-reflow.py" $cli
python -B -X utf8 "$qa/reading-address-render.py"
~~~
