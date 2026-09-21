# 1405《小幅领先值得相信吗》有限网页验收

状态：本次约定范围通过，未发现需要修改正文或样式的问题。2026-09-21 完成，专用浏览器会话已关闭。本记录是单页网页检查，不代替内容审稿或全站验收。

## 对象与工具

- 页面：`http://127.0.0.1:4295/llm-from-zero/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores`。
- 实际核对的正式源：`docs/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores.md`，68,935 字节，SHA256 `9fa564ab0bfc2513e3aa2fb9c8f2695557f500fae57bae6b89cfd8cf52d5aa89`。
- 使用已存在的 PID 62340：`node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4295 --strictPort`；重新只读确认监听 `127.0.0.1:4295`。未启动、停止或重启服务，未构建。
- 本轮完整读 agent-browser 与 agent-browser-verify 技能。采用缓存的 `agent-browser@0.38.1`，通过 `npx.cmd --offline --yes` 使用单独会话 `llm0-uncertainty-qa`。复杂 JavaScript 由 `eval --stdin` 传入。
- 原始操作、参数、eval 输入、返回文字与退出状态均在 `evaluation-uncertainty-browser.json`，共 74 项浏览器操作；全部退出码为 0，没有被省略的失败命令。首次 open 的终端 ANSI 输出也保留。较长 shell 批次曾正常返回执行会话、随后收取完成结果，并非页面超时。

## 实际覆盖

### 桌面与手机宽度

分别使用 1440×1000、390×844 视口。两次完整 DOM 观察均在六份解答展开后进行：199 个 KaTeX 公式、53 个显示公式、6 个 details、14 张表、0 个代码块。全部公式具有 MathML 与 HTML，边界宽高为正，未发现 `.katex-error`。显示式容器没有超出视口。

桌面文档宽度为 1440，正文 `clientWidth/scrollWidth=688/688`；手机文档宽度为 390，正文为 `342/342`。两者均无整页横向溢出。桌面所有显示式与表格均无需横向滚动；手机实际超宽的容器如下（序号从 1 开始）：

| 容器 | 内容识别 | 可见宽 / 内容宽 px | 实际键盘操作结果 |
| --- | --- | --- | --- |
| 表 1 | 旧题、新题与全部题目得分 | 342 / 401 | 点击后 ArrowRight，scrollLeft 0→40 |
| 表 5 | 三个来源组及组内题差 | 342 / 401 | 0→40 |
| 表 11 | 三次训练运行×20题 | 342 / 501 | 0→40 |
| 表 12 | Lab82 四条人工输出记录 | 342 / 401 | 0→40 |
| 显示式 6 | 两系统得分的协方差定义 | 342 / 348 | 0→6，达到右端 |
| 显示式 31 | R7 的 h、j、gamma 定义 | 342 / 379 | 0→37，达到右端 |
| 显示式 39 | Bonferroni 并集界 | 342 / 364 | 0→22，达到右端 |

以上 7 个容器都为 `overflow-x:auto`、`tabindex=0`，都实际点击并发送方向键，不以 DOM 可滚动属性代替行为。为查看最宽表的最后一列，仅对表 11 另作一次程序化 `scrollLeft=scrollWidth`，观测右端为 159 px，并截图；这一步与真实方向键明确分开。公式右端截图来自方向键结果。截图中因右滚而暂时隐藏左端是容器内滚动状态，未把它误报为整页裁切。

### 答案、收藏与导航

六个“查看解答”均在桌面逐个真实点击，从关闭变为打开；六份答案均有正文和正高度。手机重新检查六个 open 状态、正文与公式；另将第一题在手机实际关闭再打开，其余五题没有声称重复手机点击。代表性的桌面答案截图已查看。

初始为“收藏本篇”且 `aria-pressed=false`。点击收藏、执行一次 Ctrl+R 后，仍在本页且显示“已收藏”与 true；随后真实取消收藏。最终 `llm0-favorites-v1` 为 `[]`。普通阅读位置记录仍存在并随阅读更新，不把它等同收藏、也不声称清除了所有站点存储。

实际点击本页先修链接到 1404《测试题会不会已经被学过》，再点击 1404 的相关链接回到本页；随后点击站点标题到首页。在首页仅输入一次完整标题“小幅领先值得相信吗”，结果中出现本章，实际点击标题结果返回本章标题锚点。没有追加其他搜索词或检索召回率测试。

结束时 URL、h1 与新章一致，搜索框已关闭，手机文档宽度仍为 390，KaTeX 错误数为 0。会话 `console`、`errors` 输出均为空；随后 `close` 成功。全章 0 个代码块，因此没有复制按钮或剪贴板检查。

## 截图证据

以下 6 张均已通过本地图片查看工具亲自查看，完整 SHA256 与字节数存 JSON；没有把截图命令成功当作视觉检查完成。

| 文件（相对 research/screenshots） | 实际看到的范围 |
| --- | --- |
| `evaluation-uncertainty-desktop-top.png` | 桌面标题、来源、前置与正文开头 |
| `evaluation-uncertainty-desktop-answer.png` | 第一题展开后的文本及公式 |
| `evaluation-uncertainty-mobile-top.png` | 390 宽首屏、标题与页面布局 |
| `evaluation-uncertainty-mobile-math-right.png` | 手机并集界公式经方向键到右端 |
| `evaluation-uncertainty-mobile-table-right.png` | 表 11 额外程序化滚到右端的题20列 |
| `evaluation-uncertainty-mobile-search.png` | 唯一完整标题查询与本章搜索结果 |

## 边界

这是一种浏览器的两种视口检查，不是实体触屏、多浏览器、多系统测试。完整公式检查指 DOM 结构、正尺寸、错误与容器布局；视觉判断来自上述代表截图，没有逐式截图或重新证明数学内容。仅检查约定的导航与标题搜索，未遍历外链、做全站或全文检索覆盖测试。没有运行模型、旧 Lab、正文代码块、统计重算、性能/资源传输探针或构建。既有构建耗时与内容总量由根任务提供，不记成本次执行结果。

本记录及 JSON、6 图之外未修改课程、样式、实验或 Git。证据整理结束后停止写入。
