# 1309 本地部署章：浏览器局部验收

本章在刷新后的本地预览服务上通过本次 UI 验收。两种屏宽的公式、表格和代码容器均未撑宽页面，搜索命中并进入本章，复制按钮显示“已复制”，1308 的下一节链接实际到达 1309。初检发现的公式截断、显式实验链接缺失已由主任务修正；随后发生的交互失效来自旧预览服务对新脚本返回 404，刷新服务后恢复，不涉及新增源码修改。

## 对象、工具与检查边界

- 正式文件：`docs/zh-cn/course/13-inference-deployment/local-deployment.md`。
- 最终磁盘身份：49207 字节，SHA-256 `0243c9aaef13efe4e6b8030d48b2a5aa6295b4e3893b5b6b5ad1daaf7891f2fa`。交接前重新读取实际字节核对。
- 工具：已安装的 agent-browser 与 agent-browser-verify 技能；CLI `agent-browser@0.38.1`，独立会话 `llm0-local-qa`。
- 最终预览：`http://127.0.0.1:4288/llm-from-zero/zh-cn/course/13-inference-deployment/local-deployment.html`。
- 浏览器操作原始记录：`research/inference-local-browser.json`，85 个事件，保留命令、输入 JavaScript、UTC、退出码、stdout、stderr 和实际返回数据。
- 只检查本章；1308 仅作为下一节导航起点。没有复测旧章机制、书签或进度；没有执行模型、Lab、安装、下载、转换、量化、推理、benchmark 或构建。
- 主任务提供构建与预览服务，本代理没有构建或修改正文。构建耗时和 PID 来自主任务交接，不冒充浏览器测量。

初次 `open` 直接运行 CLI，没有放进捕获输出的包装器；随后立即 snapshot、errors、screenshot。后续复杂 eval 全部经 stdin 输入。包装器首次终端输出显示乱码，落盘的 UTF-8 JSON 中文正常；随后统一用 Python `-X utf8` 显示。最后 `browser-close` 成功，独立浏览器会话已经关闭，未停止主任务持有的预览服务。

## 最终页面测量

主要通过依据为端口 4288 的 `hydrated-desktop-measure` 与 `hydrated-narrow-measure`，均在页面脚本加载后实际执行。旧服务上的同名近似检查仍保留为旧状态证据，没有用它们替代最终几何测量。

| 项目 | 390 × 844 | 1440 × 1000 |
|---|---:|---:|
| 页面 scrollWidth | 390 | 1440 |
| KaTeX 公式 / 其中显示公式 | 15 / 4 | 15 / 4 |
| 超宽显示公式 / 越界行内公式 | 0 / 0 | 0 / 0 |
| KaTeX 错误 / 零尺寸公式 | 0 / 0 | 0 / 0 |
| 原生 details / 解答 | 6 / 6 | 6 / 6 |
| 表格数 | 7 | 7 |
| 表格可见宽 / 内容宽 | 均为 342 / 342 | 均为 688 / 688 |
| 代码块 / 复制按钮 | 23 / 23 | 23 / 23 |
| 内部内容超过 pre 可见宽的代码块 | 19 | 16 |
| 破损图片 / 遮挡浮层 | 0 / 无 | 0 / 无 |

所有表格容器的 `overflow-x` 为 `auto`、`tabindex` 为 0。窄页的表格通过单元格换行容纳内容，无需横向滚动。初检实际聚焦第 7 张排错表并按 ArrowRight，`scrollLeft` 为 0→0，内容宽与可见宽同为 342；截图中的三列完整。因此本记录只确认表格可聚焦、没有溢出，**不声称该表发生了横向位移**。

所有代码 pre 容器均为 `overflow-x:auto`、`tabindex=0`。窄页代码块按主题设计铺满 390 像素，内容仍在 pre 内滚动，没有撑宽文档。§8 长 Python 下载代码的内容宽为 941，可见宽为 390；初检真实聚焦后按 ArrowRight，`scrollLeft` 从 0 变为 40，页面宽仍为 390。最终 4288 再次测得同一块 941 / 390，实际复制按钮反馈另行通过。

六个原生 `summary` 在初检中逐项调用 DOM 的 `summary.click()`，均确实切换到展开状态；这不是 Playwright/CLI 的鼠标点击记录。旧服务最终 HTML 中也保留了答案展开截图。按主任务要求，刷新预览后没有重复六次点击，仅设置 `details.open=true` 以测量展开后的最终布局，JSON 用 `summaryStates/openForMeasurement` 与先前的 `summaryClicks/openAfterNativeSummaryClick` 明确区分。六个展开答案均存在，公式测量包含答案中的公式。

## 最终实际操作

1. **搜索**：端口 4288 实际点击 `.VPNavBarSearchButton`，`#localsearch-input` 出现；填入“把学习助手放到自己的电脑上”。结果列表首项命中完整标题，实际点击 `@e1686` 后到达本章标题锚点。搜索截图与到达 snapshot 均已保存。
2. **复制**：在窄页聚焦 §8 Python 代码，实际 CLI 点击按钮 `@e1483`。紧接的返回值为 `copyClass="copy copied"`、`::before` 内容为“已复制”。本次只检查按钮反馈，**没有读取剪贴板，不能据此声称已逐字核对剪贴板内容**。截图捕获时短暂反馈已结束，反馈结论来自即时 DOM 记录。
3. **章节导航**：实际打开 1308 `speculative-decoding.html`，只读取页尾 pager；点击“下一节 把学习助手放到自己的电脑上” `@e1800`，到达 `/local-deployment`，h1 正确。未测试 1308 正文算法或实验。
4. **代码入口**：最终 DOM 有“校验脚本”“固定文件清单”“实验说明”三个显式链接，分别指向 `labs/79-local-deployment/verify_artifact.py`、`artifact.json`、`README.md` 的 GitHub `blob/main` 地址，`target=_blank`。本次检查的是可见标签和精确 href；没有访问未登录的私有仓库页面，也没有将其可见性当作本站缺链。仓库文件已推送是主任务提供的状态，外部访问不在本次验收范围。

最终 `hydrated-final-errors` 为 `errors:[]`。`refreshed-resource-evidence` 中本次记录的 HTTP 资源状态全部为 200，app、theme、本章脚本均成功加载。浏览器自动预取了邻章脚本，预取不计作阅读或测试邻章。

## 原始失败与处理

1. **公式截断**：初版 48775 字节，SHA-256 `7d475a5c03800e57c874f2fb49458ea154314bb298143dee68ed6fa70d7e0b18`。窄页运行内存公式内容宽 365、容器宽 342，右端被截断。主任务把这一个公式改为 `aligned` 两行；最终两宽测量均没有超宽公式。初检失败截图保留。
2. **实验链接缺入口**：初检 DOM 没有三个实验代码入口，frontmatter 字段本身不能替代读者可点的链接。主任务在 §3 加入三个显式链接。最终测量核对通过。
3. **一次 CLI 参数错误**：`narrow-download-code-copy-click` 的未加引号 `@e200` 被 PowerShell 处理，CLI 返回 `Missing arguments for: click`，退出码 1。加引号后真实点击成功；原失败事件不删。最后在 4288 又独立完成实际复制反馈检查。
4. **旧 HTML / 旧预览资源**：主任务第一次修正文后，普通 open 仍看到旧页面；加 `?qa=0243c9aa` 得到最终 HTML 和两行公式，但旧端口 4287 的预览服务对新 `app.CLpP7Xsf.js`、`chunks/theme.CP4G95Yy.js` 和本章 `local-deployment.md.Dh0bx5le.lean.js` 返回 404。此时正文是可显示的 SSR HTML，交互脚本没有正常加载。
5. **搜索失败保留**：4287 上按钮点击、重试、Control+k 和新查询地址均未出现输入框；查询 `.VPLocalSearchBox` 返回未匹配元素，退出码 1。同期 `errors`、`console` 为空，不能据此断言页面工作正常；Performance 资源状态才暴露上述 404。主任务确认旧 PID 36852 的命令身份后停止它，以未变化的最终 dist 新起 4288 / PID 62372。本代理随即 open、snapshot、errors、screenshot，再通过两宽测量、搜索、复制与 pager。没有为该服务状态问题补丁全局组件或重新构建。

## 截图阅读记录

本次保存的 12 张截图均已实际打开查看，文件大小和 SHA-256 已写入 JSON 的 `screenshots`。截图不等于整页逐像素检查；全页公式、表格、代码容器的覆盖来自上面的 DOM 测量。

| 文件名（均在 `research/screenshots/`） | 状态与实际观察 |
|---|---|
| `inference-local-startup.png` | 初始 4287，首页标题与正文正常出现 |
| `inference-local-narrow-initial-formula.png` | 初始 4287，单行内存公式右端截断，失败证据 |
| `inference-local-narrow-download-code.png` | 初始 4287，长 Python 代码在容器内延伸 |
| `inference-local-narrow-table.png` | 初始 4287，排错表三列换行，没有额外横向内容 |
| `inference-local-narrow-final-formula.png` | 4287 最终 HTML，修正后的两行公式完整显示 |
| `inference-local-narrow-answer.png` | 4287 最终 HTML，第 4 题解答展开，正文与公式可读 |
| `inference-local-desktop-top.png` | 4287 最终 SSR 页面；脚本未齐，不作为最终交互页面截图 |
| `inference-local-desktop-formula.png` | 4287 最终 HTML，桌面内存公式与 KV 计算可读 |
| `inference-local-search-initial-state.png` | 4287 搜索失败后页面，没有搜索弹框 |
| `inference-local-refreshed-preview.png` | 4288 最终交互页面，首页正文、侧栏和右侧目录出现 |
| `inference-local-search-final.png` | 4288 搜索结果，完整标题实际命中 |
| `inference-local-hydrated-download-code.png` | 4288 窄页长代码与复制按钮正常显示 |

尚未覆盖的是外部私有 GitHub 页面可访问性、剪贴板内容、模型与部署命令的运行行为；这些均不属于本次 UI 检查。最终正式页在本次约定范围内没有待主任务修复的问题。
