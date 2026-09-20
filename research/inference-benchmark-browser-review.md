# 1311《同一组问题，怎样比较速度、质量和资源》局部浏览器验收

本章约定的局部 UI 验收已通过。实际发现并由 root 修复了一个窄屏公式溢出和缺少 favicon 声明导致的404；旧证据保留。另有一次工具记录文件写入失败，范围与缺失输出如实列在下文。

## 1．最终身份与检查范围

- 正式页：`docs/zh-cn/course/13-inference-deployment/benchmark.md`，最终实际磁盘 **57789 B**，SHA-256 **`a11b78e98079294efa665966e28f39c3024df213cb813381c8c685681954b487`**。
- 最终预览：`http://127.0.0.1:4292/llm-from-zero/zh-cn/course/13-inference-deployment/benchmark.html`。
- 按已全文读取的agent-browser及agent-browser-verify技能使用`agent-browser@0.38.1`，独立会话`llm0-benchmark-qa`。首次open为直接CLI，紧接snapshot/errors/screenshot；复杂JS全部走stdin。
- 本代理没有构建、启动模型服务、运行正文命令或执行任何Lab。root提供的三次对应构建时间为40.22、41.62和41.97秒；这些不是本代理测量。
- 原始记录：[inference-benchmark-browser.json](inference-benchmark-browser.json)，61条已持久化包装器事件，另有首次直接open和1条未能持久化的工具事件。

## 2．各版本的实际观察

4290初版为57754 B / `5bb8c362…`。完成390×844、1440×1000的全文DOM几何检查，78个公式中有21个display；六个“查看解答”分别真实CLI click展开，测量脚本不直接设置open。全部12个代码块与10张表格纳入宽度/溢出/焦点检查。

| 项目 | 390×844 | 1440×1000 |
|---|---|---|
| 页面scrollWidth | 390 px | 1440 px |
| 公式 | 78处、21个display；无KaTeX错误或零尺寸 | 同左 |
| 六个实际展开答案高度 | 414.375–526.6875 px | 288.625–351.5 px |
| 代码容器 | 12块，容器390 px，pre为auto且tabindex=0 | 12块，容器688 px |
| 表格 | 10张，容器342 px，1张内容401 px需横滚 | 10张，内容均在688 px内 |

原p95计算式`Q(0.95)=0.25×1.0+0.75×2.0=1.75 s`的窄屏内容宽380 px、可用342 px，截图能看到末尾裁切；其余display和行内公式未越出页面。root只把这条计算改成aligned两行，数学不变。4291修订版为57789 B / `a11b78e…`；定点复查两种屏宽，p95内容/可用宽分别为342/342和688/688，高度75.53125 px，读图确认完整显示。最终仍为78公式、21display、6答案、12代码块和10表。

此前通过的实际交互没有反复重做：context JSON的pre内容571 px，窄屏容器390 px，聚焦后ArrowRight使scrollLeft **0→40 px**；四轮表内容401 px、容器342 px，同样实际 **0→40 px**。代码复制按钮实际click后，读取到`copy copied`类及“已复制”伪元素反馈；**未读取剪贴板**。

4291实际打开1310页尾，仅测试pager。点击“下一节 同一组问题，怎样比较速度、质量和资源”后到达`/benchmark`。随后在窄屏实际打开搜索、填写完整标题，等待结果元素、读到首项标题，再实际点击进入该页标题锚点。没有执行旧章内容或复测书签/进度。

## 3．favicon修复与最终资源

4291在两种屏宽的资源记录中都有一个`/favicon.ico` 404；DOM没有rel=icon声明，initiatorType为other。没有把它写成正文资源已全部通过。root补原创SVG和带仓库前缀的声明后重建，并启用新4292；正文哈希保持不变。

4292只复查新增部分和基本页面身份：DOM的`rel=icon`指向`/llm-from-zero/favicon.svg`，浏览器实际请求该SVG得到 **HTTP200**。最终当前页观测到16条资源，未出现responseStatus≥400；errors和console为空，标题、首屏与页面状态正常。未扩大为全站资源或所有缓存状态审计。

正文的两条GitHub实验链接仅记录了href，不冒称外部认证页面的可访问性已验收。

## 4．工具记录失败也保留

4292第一次scoped snapshot之后，包装器在写`research/inference-benchmark-browser.json`时出现`OSError: [Errno 22] Invalid argument`（tool chunk `75fa83`）。调用已经返回到写文件位置，但尚未来得及打印或持久化浏览器stdout，所以该stdout不可得；没有补造快照、没有将这条记为成功，也没有为了隐藏失败重开浏览器。

后续事件正常写入同一JSON，错误原文、命令和缺失范围单独保存在`uncaptured_tool_events`。其文件系统原因未确定，不能据此推断页面有浏览器错误。最终截图、DOM标题、图标实际200、资源状态和console/errors是分别成功取得的独立证据。

## 5．截图与结束

以下9张截图全部经`view_image`实际查看。原始失败截图未覆盖；JSON含字节数、SHA和读图说明。

| 文件 | 实际读图内容 |
|---|---|
| [inference-benchmark-startup.png](screenshots/inference-benchmark-startup.png) | 初始页面标题、引导段落和站点框架正常。 |
| [inference-benchmark-narrow-answers.png](screenshots/inference-benchmark-narrow-answers.png) | 第六份答案真实点击展开；正文在窄屏内换行。 |
| [inference-benchmark-narrow-p95-overflow.png](screenshots/inference-benchmark-narrow-p95-overflow.png) | 原p95单行计算末尾被容器裁切，测得内容380px、可用342px；保留失败。 |
| [inference-benchmark-narrow-code.png](screenshots/inference-benchmark-narrow-code.png) | context JSON代码经ArrowRight实际横滚40px，行首被卷出符合滚动状态。 |
| [inference-benchmark-narrow-table.png](screenshots/inference-benchmark-narrow-table.png) | 四轮表经ArrowRight实际横滚40px，右侧列可见，焦点边框完整。 |
| [inference-benchmark-desktop-final.png](screenshots/inference-benchmark-desktop-final.png) | 公式修订后1440×1000首屏，主侧栏/页内目录/标题/正文正常。 |
| [inference-benchmark-narrow-p95-final.png](screenshots/inference-benchmark-narrow-p95-final.png) | p95计算改为两行后完整显示，无横向裁切。 |
| [inference-benchmark-search.png](screenshots/inference-benchmark-search.png) | 窄屏输入完整标题后首项为本章，随后实际点击进入对应锚点。 |
| [inference-benchmark-icon-final-page.png](screenshots/inference-benchmark-icon-final-page.png) | 图标修复后的最终窄屏首屏，标题及正文正常。 |

独立浏览器已成功close。root的预览进程没有由本代理关闭。没有修改docs、Labs或Git，没有运行模型、客户端、benchmark、旧实验或正文安装命令。后续仅由root接收和推送本验收成果。
