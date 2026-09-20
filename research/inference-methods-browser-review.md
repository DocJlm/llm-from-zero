# 1307 量化方法章：浏览器验收

2026-09-21，独立检查者 `/root/quantization_affine_source`。使用已读的agent-browser与agent-browser-verify流程，独立session `llm0-methods-qa`。新预览4284（进程session30061）启动后首先执行页面打开、snapshot、errors与截图，不复用旧预览页，不运行算法/Lab，不重建、不修改正文或全局组件。

初次完整检查的正式页为 `docs/zh-cn/course/13-inference-deployment/quantization-methods.md`，40,039 bytes，SHA256 `98197d228645dd58a9730706b9ca529873989ca8ce904d7f0dcb8e737d6af36f`。本轮实际读取该身份。该版所有限定UI检查通过；随后root补回GPTQ目标中的网格约束，最终局部复核见末节，不能用初版身份冒充修订后身份。

## 完整页面检查

| 项目 | 390×844 | 1440×1000 |
|---|---:|---:|
| 全页scrollWidth | 390 | 1440 |
| KaTeX公式 | 155 | 155 |
| 其中display公式 | 32 | 32 |
| display超容器 / 零尺寸公式 | 0 / 0 | 0 / 0 |
| 原生summary点击后打开 | 6/6 | 6/6 |
| 练习答案数 | 6 | 6 |
| 文本伪码块 / 复制按钮 | 1 / 1 | 1 / 1 |
| KaTeX错误、坏图、未渲染美元符段落、错误覆盖层 | 无 | 无 |

细节记录在 `research/inference-methods-browser.json` 的`mobile-initial`、`desktop-initial`。每次先关闭6项details，再逐个调用原生`summary.click()`，记录open=true与非零高度；不是直接赋open=true后声称完成点击。所有公式尺寸在答案打开后检查，正文以及答案中的公式都计入。

手机4张表中有两张内容401px、容器342px，其余与容器同宽；桌面4张表均在688px正文容器内。较宽表由自身容器横滑，没有撑宽整页。32个display的annotation与尺寸也另保存在`copy-feedback-and-formulas`，包括LLM.int8、SmoothQuant、GPTQ推导、AWQ和练习公式；没有只看公式总数就替代尺寸检查。

## 实际交互

- **表格横滑：** 聚焦手机第一张宽表，实际发送3次ArrowRight。scrollLeft从0到59，刚好覆盖401−342的可滚动范围；整页仍390px。相关截图实际查看。
- **复制按钮：** 真实CLI点击唯一文本伪码块的复制按钮，DOM记录class为`copy copied`。只验证按钮反馈，未读取剪贴板内容；伪码没有执行。第一次点击后未及时采反馈，第二次点击才形成记录，不能假称只点了一次。
- **章节跳转：** 打开1306，只查看footer/pager，实际点击“下一节 哪些数值得多留一点精度”，到达1307并取得正确H1。没有重新验收1306的数学或旧章节。
- **全文搜索：** 实际打开搜索框，输入完整标题“哪些数值得多留一点精度”，等待结果链接出现，snapshot包含主标题与章节命中；点击主标题命中后取得正确H1。不是用直接访问URL替代搜索结果点击。
- 未复测未改动的收藏、进度或其他全站功能，也没有改localStorage制造状态。

## 截图与实际查看

初查生成并实际查看10张截图，前缀均为`research/screenshots/inference-methods-`：

- `start.png`、`mobile-initial.png`、`desktop-initial.png`：启动及两种宽度的正文/导航。
- `desktop-pseudocode.png`：文本伪码与附近三角因子公式；复制成功的短时状态另由DOM记录证明。
- `mobile-table.png`：横向滚动后显示的表格，外层页面未横移。
- `search.png`：完整标题检索及命中列表。
- `mobile-gptq.png`：带约束的连续补偿推导，矩阵逆元素/下标可读。
- `mobile-mixed-precision.png`：LLM.int8普通分支与高精度分支的合并公式，没有裁切。
- `mobile-exercise.png`、`desktop-exercise.png`：第三题展开答案，两种宽度下矩阵及分数可读。

截图是可见排版证据，不冒称逐像素审查了整本书；155公式的全量渲染/尺寸由相应DOM记录支持。

## 首次启动包装器的停顿与恢复

初次open通过Python `subprocess.run(capture_output=True)`包装执行。页面实际已经打开，但包装进程长时间未返回。继续轮询的是同一批命令handle37100，没有因一次观察超时重新启动浏览器。只读进程检查发现自己的Python包装器仍活着；另用同一浏览器session的`get url`得到准确的4284/1307地址，证实浏览器与页面已经可用。

问题可能来自首次启动daemon继承了捕获输出管道，但本轮没有声称完成底层根因诊断。确认自己的进程61664命令行正是startup-open包装器后，只结束该Python包装进程，让原批命令继续snapshot/errors/截图和后续检查；未结束或重启浏览器daemon。首次open的捕获输出因停顿未落进JSON；直接URL观察、进程号、恢复方式在本记录和JSON元信息保留，不能虚构一条正常完成的startup-open事件。

之后所有记录命令均正常返回，浏览器errors为空。所有复杂JS通过保存文件和stdin传入；本轮记录器会拒绝没有stdin文件的eval调用，未再次出现此前仿射量化章的意外shell重定向文件。

初轮检查结束已成功close浏览器并保存事件。root随后提出网格约束修订时消息抵达于close之后，因此局部复核需要重新打开同名session；这不改变已完成的交互证据。

## 最终网格约束局部复核

root最终构建完成后，按授权另起新预览4285（进程session54229），避免旧preview缓存；立即直接CLI open同名浏览器session，再snapshot/errors/截图。本次首次open不放进Python捕获包装器，正常返回，没有再次停顿。

最终正式页为40,117 bytes，SHA256 `a474a52afda4991e3450f11ad9796a4d967d458724a91468e74756e8a33dc570`，本次最终实际读取身份。仅核新目标 `\min_{\widehat W\in\mathcal G} \|WX-\widehat WX\|_F^2` 和邻近G定义：

- 390×844下，目标公式content/clientWidth均342px，高59.14px；整页390px。
- 1440×1000下，目标公式content/clientWidth均688px，高59.14px；整页1440px。
- 两宽都实际找到网格约束，邻近段落定义G为量化网格允许的权重矩阵集合；KaTeX错误为空。
- 最终总公式156、display32；增加的是定义中的一项行内G公式。原6个答案和已通过交互保留初版完整检查证据，没有借此次定点复核声称把所有操作又重测一遍。

新增3张`final-start.png`、`final-grid-mobile.png`、`final-grid-desktop.png`均已实际查看，两个目标公式及定义均清楚、没有裁切。连同初版10张，本轮13张截图全部实际查看。最后再次close自己的浏览器，返回Browser closed，`final-browser-close`事件保留。

**限定结论：1307本轮新增页面及1306必要跳转通过本地验收，最终数学网格约束的两宽复核通过。** 未执行任何量化算法、Lab、训练或任务评测；未重建、修改正文、操作Git或公开发布。此记录不代表全书首版验收完成。
