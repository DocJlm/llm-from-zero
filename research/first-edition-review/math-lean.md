# 第一次打开长文，公式为什么要传两遍

2026-12-10。对照旧版 `0832e5f4f` 和新版 `5f5beba51` 的普通构建。在本地预览中，直接打开《图像扩散》时，浏览器取到的该页脚本响应正文由 107,656 字节降至 40,164 字节。页面还有 HTML、公共脚本、样式、字体和图片，下面只比较页面模块。没有测整页加速比例。

## 同一页的两份脚本

浏览器从地址栏进入时已经拿到有公式的 HTML。VitePress 2.0.0-alpha.16 的 `dist/client/app/index.js` 对初次访问加载 `.lean.js`。站内换页时，浏览器会加载能自行创建完整页面的另一份脚本。两条路径的工作不同。如果连后一份里的公式也删除，从相邻章节点击过来的读者就可能看到空白。

[原有渲染](../../docs/.vitepress/math-output.mjs)把 KaTeX 的内部标记作为一个常量，避免 Vue 将 TeX 大括号当成表达式。[Vue 静态缓存机制](https://vuejs.org/guide/extras/rendering-mechanism.html#cache-static-template-elements)能处理大片静态内容。对本项目实际安装的 Vue 3.5.29，检查了 `@vue/compiler-dom` 的 `stringifyStatic` 和 `@vue/runtime-core` 的 `Static` 水合分支。部分短段、表格单元格里的公式仍保留成普通元素的 innerHTML 属性。例如旧版《图像扩散》正文 609 个公式中，首次加载的脚本里又出现了 253 处 MathML 标记。

[本次改动](../../docs/.vitepress/math-lean.mjs)只在 Markdown 客户端编译时接在原有静态分组后面。对剩余缓存节点，只识别原有两种固定外框、无子节点、内部为 JSON 字符串常量且符合 KaTeX 开头的 span。用单根静态节点表示完整公式，交给 VitePress 现有机制处理。初始水合沿用 HTML，站内跳转仍包含原文。未改信任设置、服务端渲染器、动态绑定、搜索渲染、构建阈值或依赖。此处依赖编译器内部表示。升级 Vue 或 VitePress 时须重查[编译测试](../../tests/math-lean.test.mjs)及真实产物。

## 先看读者实际取回的脚本

同一台机器，独立 Chromium 会话，320 × 900 暗色与 1280 × 900 亮色各一次。两个宽度的读数相同。列内单位均为字节。[旧版记录](math-lean-before.json)和[新版记录](math-lean-after.json)保留模块名和浏览器读数。[编码正文](https://developer.mozilla.org/en-US/docs/Web/API/PerformanceResourceTiming/encodedBodySize)指移除内容编码前的响应正文，[解码正文](https://developer.mozilla.org/en-US/docs/Web/API/PerformanceResourceTiming/decodedBodySize)与相应磁盘文件逐个核大小。计数不含 HTTP 头，不能据此推断公网链路的总字节或等待时间。

| 直接打开的章节 | 旧编码正文 | 新编码正文 | 减少 | 旧解码正文 | 新解码正文 |
|---|---:|---:|---:|---:|---:|
| 图像扩散 | 107,656 | 40,164 | 62.69% | 1,289,325 | 119,748 |
| 潜空间图像生成 | 96,677 | 34,953 | 63.85% | 1,142,229 | 99,932 |
| 流匹配 | 59,014 | 20,180 | 65.80% | 781,152 | 55,551 |

[浏览器脚本](math-lean.js)在三页直接打开之外，也核了从扩散到潜空间、从潜空间到流匹配及浏览器后退。在《图像扩散》用右方向键实际移动宽公式。新旧版相同宽度下，核过的 DOM 摘要、可横滚公式数、键盘入口、页面边界一致。预取可能使同一完整版脚本多次出现在资源记录里，表内只取直接访问时唯一的精简模块。

## 再查全站有没有丢公式

- [新旧构建汇总](math-lean-render.json)核对 513 对页面模块，含目录外辅助页。全部精简模块的磁盘大小合计由 26,755,447 降为 3,436,822 字节，减少 87.15%。这个合计跨越不同页面，一次访问不会下载全部文件。精简模块中 `katex-mathml` 标记由 7,017 处降为 0。超过 500,000 字节的精简模块从 8 个降为 0。
- 完整版模块合计由 55,194,179 变为 55,158,237 字节。仍有 13 个超过 500,000 字节。搜索入口模块 2,566,014 字节，[构建](math-lean-build.json)仍有大分块提示。此次没有对所有大文件做拆分。
- [逐页核验脚本](math-lean-ssr.py)从 509 个目录页的 main 中逐个提取完整公式外框，按页面内顺序拼接并计算摘要。[旧版](math-lean-ssr-before.json)和[新版](math-lean-ssr-after.json)逐页相同，共 20,030 个公式，含 4,167 个行间公式。逐页核完整版导航脚本的标记数与 HTML 相符。
- [全站浏览器记录](math-lean-routes.json)覆盖有公式的 428 个目录页。每页直接打开一次，等待阅读设置挂载。再由另一页用[临时注入的链接](math-lean-routes.js)触发站内路由，以时间原点不变及对应页面模块校验导航方式。每次逐式比较当前 DOM 与同页静态响应在浏览器中解析后的外框，包括 MathML、可见内容和键盘属性。两轮各 20,030 次，均一致，无监听到的脚本、控制台或水合错误。每轮 216 页用 360 暗色、212 页用 1280 亮色。此检查没有遍历所有现有链接点击路径，也没有对所有页面逐一截图。
- [615 项测试](math-lean-test.json)通过。另核 12,079 处正文区中文内链、2,018 条来源记录、9,141 个搜索目标和[441 条同构建查询](math-lean-index.json)。[下载检查](../reader-archive-audit-v1/production-downloads.json)核 245 页链接的 148 个 ZIP，包内 689 处相对文件引用无缺失。以上未核公式语义、外部来源时效、真机或公网，不代表整书验收。

## 复查入口

从有本批核验脚本、站点输入与 `5f5beba51` 一致的工作区运行。构建与测试记录写入实际 HEAD。另开终端运行 `node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort`，在预览就绪后执行第二组命令。变量 `$cli` 指向 Playwright CLI 的 JavaScript 入口。复跑会更新实测记录。

```powershell
python -B -X utf8 research/first-edition-review/search-status-build.py test math-lean
python -B -X utf8 research/first-edition-review/search-status-build.py build math-lean
```

```powershell
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/first-edition-review/math-lean-ssr.py after
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs math-lean
python -B -X utf8 research/first-edition-review/math-lean.py $cli after
python -B -X utf8 research/first-edition-review/math-lean-routes.py $cli
python -B -X utf8 research/first-edition-review/math-lean-render.py
```

[逐页驱动](math-lean-routes.py)按构建提交、浏览器脚本内容和驱动摘要复用本地已通过的小组。需要完全重跑时使用新的检出目录。汇总比较以本批已存基线为准，不能把其他批次的数据改名混用。本地预览已关闭。另见[上游性能教程的核读边界](../reading/easy-vibe-performance-20261210.md)。
