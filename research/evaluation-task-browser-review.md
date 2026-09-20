# 1401 局部浏览器验收

2026-09-21，使用已安装的 `agent-browser@0.38.1`，专属会话 `llm0-evaluation-task-qa`。已阅读 agent-browser 与 agent-browser-verify 技能。本次指定的阅读与操作检查通过；首次搜索有可见加载等待，原始过程保留。浏览器会话已关闭。

## 页面身份与范围

预览：`http://127.0.0.1:4293/llm-from-zero/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.html`。

| 文件 | 磁盘字节 | SHA256 |
| --- | ---: | --- |
| `docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md` | 63843 | `871599b92006a2b5ba792f247367c1499cdae2afc4a731b5c750716d1b5f61a9` |
| `docs/zh-cn/course/13-inference-deployment/benchmark.md` | 57933 | `4c3d701df93b691dbae8dc844f59ed298a7ec375e098238ece87a70e3a102242` |

只验 1401，以及 1311 的 Q01 新增过程说明和通往 1401 的下一节链接。首个 open 直接调用 CLI，随后立即 snapshot、errors、screenshot；未使用旧端口。完整输出、命令、DOM 读数及 68 个后续事件见 [JSON 原始记录](evaluation-task-browser.json)，另单列首次直接 open 的真实结果。

## 实际检查结果

| 项目 | 390×844 | 1440×1000 |
| --- | --- | --- |
| 页面宽度 | 390，无整页横溢出 | 1440，无整页横溢出 |
| 公式 | 91 个，其中显示公式 16 个 | 同左 |
| 公式错误、超宽、页外及零尺寸 | 均为 0 | 均为 0 |
| 解答 | 实际逐个点击 6 个 summary，全部展开 | 切换尺寸后 6 个均保持展开、可见 |
| 表格／代码块／复制按钮 | 15／5／5 | 15／5／5 |
| 错误覆盖层／损坏图片 | 无 | 无 |

窄屏三个超宽表格（索引 2、9、14）与三个超宽代码容器（索引 0、1、2）全部实际按 ArrowRight：表格的 `scrollLeft` 分别从 0 变为 40；代码分别变为 40、40、11。其余容器可容纳内容。所有表格及代码 pre 均有 `overflow-x:auto` 和 `tabindex=0`。操作先通过 DOM 定位、聚焦，再发送实际按键；本记录不等于全站 Tab 顺序审计。

实际点击第一个 JSON 代码块的复制按钮后，观察到 `copy copied` 类和“已复制”反馈。没有读取或粘贴剪贴板，只确认按钮反馈。

从 1401 的上一篇链接进入 1311，定位后实际看到了 Q01 题干及“只报终值 1.6，还没有满足题目明确要求的计算过程”说明；随后实际点击 1311 的“下一节”返回 1401。再打开搜索框，输入完整标题“为学习助手写一份可执行的考卷”，实际点击同名结果，进入本章标题锚点，搜索浮层关闭。

启动、文章检查和最终 errors 均为空；文章与最终 console 为空。最终 Performance 中记录的 38 项资源状态均为 HTTP 200，包括正文、搜索组件、搜索索引与 favicon。检查范围是实际浏览器资源条目，没有另取服务端全量网络日志。

## 保留的过程与观察

1. 首次 Q01 定位要求同一段同时含有“Q01”和“过程”，结果为空，因此第一张 Q01 命名截图实际是 1311 首屏。保留原事件、原图；改用正文中的明确句子定位后，另存 Q01-final，澄清句清楚可见。这是验收定位偏差，没有修改课程。
2. 首次输入标题后，搜索索引尚未完成加载，初图没有结果。该索引的本次资源耗时为 **16659.10 ms**，HTTP 200；加载完成后出现结果，实际点击成功。两种状态均保留，不将它表述为即时搜索。这个数只表示本次本地预览的一条资源记录，不是总体性能测量。

## 截图

以下 9 张截图均已用 `view_image` 实际打开查看；大小与 SHA256 保存在 JSON 中。

- [初始页面](screenshots/evaluation-task-startup.png)、[桌面首屏](screenshots/evaluation-task-desktop-top.png)。
- [窄屏公式](screenshots/evaluation-task-narrow-formula.png)、[窄屏表格横滚](screenshots/evaluation-task-narrow-table.png)、[窄屏代码横滚](screenshots/evaluation-task-narrow-code.png)。
- [首次定位后实际为 1311 首屏](screenshots/evaluation-task-1311-q01.png)、[Q01 澄清句实际可见](screenshots/evaluation-task-1311-q01-final.png)。
- [搜索首次加载状态](screenshots/evaluation-task-search.png)、[搜索结果出现](screenshots/evaluation-task-search-final.png)。

没有执行正文命令、模型、Lab、runner、数值实验或构建；没有安装工具、操作 Git、打开外部下载链接、修改正文或扩测旧章节功能。本报告是上述局部页面验收，不代表全书或公开网站验收完成。
