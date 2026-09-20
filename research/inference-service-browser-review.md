# 1310《让学习助手接住别的程序发来的问题》局部浏览器验收

本章约定的局部 UI 验收通过，无需修改正文。以下结论只覆盖网页表现，不代表 vLLM 服务、模型或 Lab80 已由本次浏览器检查运行。

## 1．版本、工具与范围

- 正式页：`docs/zh-cn/course/13-inference-deployment/model-service.md`。
- 本次结束时实际磁盘身份：**35081 B**，SHA-256 **`724725e52fbcbb3af6914739084df6326c7f1b71fb814553399d20ba0ec700ab`**。
- 预览：`http://127.0.0.1:4289/llm-from-zero/zh-cn/course/13-inference-deployment/model-service.html`。root 告知最终构建 38.21 s 成功后启用新端口；本代理没有构建或启动模型服务。
- 工具：按已读 `agent-browser`、`agent-browser-verify` 技能使用 `agent-browser@0.38.1`，独立会话 `llm0-service-qa`。首次 open 为直接 CLI，紧接 snapshot、errors、screenshot；复杂 JavaScript 全部经 stdin。
- 仅本章 390×844、1440×1000 的布局，以及 1309 末尾 pager 进入本章。未扩大旧章或全站交互检查。
- 原始事件见 [inference-service-browser.json](inference-service-browser.json)，共 50 个包装器事件，另保留直接首次 open 的真实输出；直接 open 没有独立 UTC，未补造时间。

## 2．实际观察

| 项目 | 390×844 | 1440×1000 |
|---|---|---|
| 页面 scrollWidth | 390 px | 1440 px |
| 数学 | 9 处，其中 2 处 display | 9 处，其中 2 处 display |
| 公式异常 | 无 KaTeX 错误、零尺寸、过宽 display 或越出页面的行内公式 | 同左 |
| 练习答案 | 6 个 summary 逐个实际 click 后均 open，展开高度 270.625–333.5 px | 同一批答案保持展开，高度 207.75–239.1875 px |
| 代码容器 | 16 块，16 个复制按钮；容器 390 px，pre 为 overflow-x:auto、tabindex=0 | 16 块；容器 688 px，pre 为 overflow-x:auto、tabindex=0 |
| 表格 | 9 张，clientWidth=scrollWidth=342 px | 9 张，clientWidth=scrollWidth=688 px |

六个答案通过 `click '.vp-doc details:nth-of-type(N) > summary'` 逐项操作。测量脚本不设置 `detail.open`，因此展开状态来自实际点击。窄屏长代码中，第 7 块服务启动命令的 pre 宽 390 px、内容宽 833 px；聚焦后实际按 ArrowRight，scrollLeft **0→40 px**，整页仍宽 390 px。此处只操作文本容器，没有运行或安装命令。

第 2 张三列表格实际聚焦并按 ArrowRight，scrollLeft **0→0 px**，因为内容已在 342 px 内换行。本次不能声称表格产生了横向位移；其容器焦点、auto 溢出策略和换行表现正常。

服务启动代码的复制按钮通过实际 ref click 操作；随后读取到 `class="copy copied"`，伪元素反馈为“已复制”。**未读取剪贴板内容**，结论只到按钮反馈。

1309 只打开并读取页尾 pager。实际点击“下一节 让学习助手接住别的程序发来的问题”后，到达 `/model-service`。随后实际点击站点搜索按钮、输入完整标题，搜索列表首项为本章标题；实际点击该结果后，到达 `/model-service#让学习助手接住别的程序发来的问题` 对应的编码锚点，搜索框关闭。

记录了本章 3 个外部 GitHub 链接的实际 href（request.json、client.py、README.md）。未打开外部认证页面，因此没有把 href 检查写成外部可访问性验收。

## 3．保留的中间状态与错误范围

开始的 `snapshot -s '.vp-doc details' -c` 返回 `(empty page)`；真实 DOM 随后列出 6 个 `summary`，均为“查看解答”。这属于快照范围的观察限制，已原样保留；没有据此认定正文缺少答案，也没有靠直接设置 open 伪造点击。

完整标题刚输入后的第一份搜索快照与截图没有结果项。稍后再次读取稳定状态时出现完整标题及本章小节；没有重复填词或盲目点击。早期空结果截图与随后有结果截图分别保存，不覆盖前者。

启动、搜索期间和结束时的 `errors` 均为空；结束时 `console` 为空，当前页面 Performance 记录中的 33 个资源条目未出现 responseStatus≥400，未见 Vite 错误覆盖层。这是此次浏览器会话的观测，不是全站所有资源审计。

## 4．截图与结束状态

以下 8 张截图均已调用 `view_image` 实际查看；JSON 保存各自字节数、SHA-256 与观察说明。

| 文件 | 实际读图内容 |
|---|---|
| [inference-service-startup.png](screenshots/inference-service-startup.png) | 桌面默认初始视口，标题、导读和站点框架可见。 |
| [inference-service-narrow-answers.png](screenshots/inference-service-narrow-answers.png) | 实际第六个 summary 点击后答案展开，上一份答案底部也可见；无正文横向裁切。 |
| [inference-service-narrow-formula.png](screenshots/inference-service-narrow-formula.png) | 两行运行内存公式完整显示，正文和下一节标题在 390 px 内换行。 |
| [inference-service-narrow-code.png](screenshots/inference-service-narrow-code.png) | 长命令容器经 ArrowRight 后左移 40 px；截图的行首裁切来自实际容器滚动，未执行命令。 |
| [inference-service-narrow-table.png](screenshots/inference-service-narrow-table.png) | 三列表格在正文 342 px 内换行；焦点边框可见，长参数名按单元格换行。 |
| [inference-service-desktop-top.png](screenshots/inference-service-desktop-top.png) | 1440×1000 下标题、主侧栏、页内目录和正文布局正常。 |
| [inference-service-search.png](screenshots/inference-service-search.png) | 输入完整标题后的较早截图，结果尚未出现；保留原始中间状态。 |
| [inference-service-search-results.png](screenshots/inference-service-search-results.png) | 随后搜索结果出现，首项为完整标题，后续为本章小节。 |

独立浏览器会话已 `close`，退出成功。root 所有的预览进程未由本代理关闭。没有运行任何 Lab、测试、模型、服务请求或 benchmark，没有修改 docs、labs 或 Git。未重测书签、阅读进度及旧章节机制。
