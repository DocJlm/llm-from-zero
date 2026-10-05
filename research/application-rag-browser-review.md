# 1509本地阅读流程核查

2026-10-06。采用agent-browser、agent-browser-verify与verification的有限读者流程；没有创建公开部署。故事是：从搜索/导航找到1509→阅读已构建正文与公式→展开六题/复制完整示例→保存和恢复阅读状态→往返1508及首页。站点数据为Markdown构建的静态页面、目录/本地搜索索引和浏览器localStorage，没有本轮新增API、数据库或模型推理路径。

## 实际证据

- fca88b确认一次生产构建exit0，日志内121.54s，完整包装器126.22769570001401s；220内容页、7导航页，ID/related/先修图检查通过。只有已有chunk-size advisory。
- 38c4db现查预览PID43960仍为本项目vite preview，127.0.0.1:4295。0bb53a显示无旧浏览器会话；d981c7创建本次rag1509，标题与目标URL正确，未沿用旧机PID或旧章会话。
- abdb06/2e3e1b/6118f6：1440×1000视口，根clientWidth与scrollWidth均1425（含原生滚动条差异），27公式、六题真实键盘展开，三个超宽内容块真实ArrowRight横移。首屏/正文布局无整体溢出。
- 469bb3/19927d：F01示例真实复制、空白页原生粘贴244字符，与DOM、Markdown和冻结夹具解析值一致；收藏刷新后保留再清除；1300px/4%阅读进度刷新后恢复；全标题搜索实际点击；1509→1508→相关回链1509，以及首页→后退均实际完成。
- 7ace41/04094e/1996e9：390×844视口，根宽375/375，27公式及六题真实展开，22个超宽表格/代码/公式逐个ArrowRight确实移动。闭合details里的公式与显示错误区分；全部展开后没有隐藏公式或零尺寸公式。
- 五张PNG均实际查看：桌面首屏、完整F01 JSON、手机首屏、手机公式、手机练习2解答。手机超宽公式在局部横移容器内，滚动条和键盘焦点可见；正文字号/换行、表格内容与解答可阅读。
- 7fe0ca末次页面错误与console为空；5d598d close成功但立即列会话仍短暂见rag1509，193cf1再次读取同一状态为No active sessions，没有重开或把瞬时清理状态当失败。两次视口初始errors/console也为空。
- 91d4f5通过保存动作接收器：207 CLI调用全部exit0且stderr空；两个重复label是每视口capture与open-solutions各自的closed inventory观察，不是覆盖一次失败。完整原调用在JSONL中保留。

## 采用结果及范围

formal71262B/SHA2e04cc8ffd045e58adb7ae0b789a7863b4486aef6ac3ab20f48e7f81285f1806；候选71595B/SHA880df2e250ae890fe0e8b727adb340cf410d741fa54664e3393c1e99b24e9a1b。正式版只去一条维护注记及其后空行。1508只新增一项related ID，旧1508全文件SHA对应添加回链前版本，正文未改。

application-rag-browser.json绑定截图/原调用/build/catalog；integration与source-acceptance记录作者全文复读、静态、构建和这次限定浏览器通过。没有本轮网站功能修补，不重跑旧Lab，也没有生成新模型回答。此结论覆盖两视口、已列交互和本章，不扩展成全设备、全站、独立审阅或最终公开验收。

f41c20现查仓库isPrivate=true、visibility=PRIVATE。下一章按curriculum-applications.md继续1510“这次错误发生在检索，还是发生在回答”，不是跳到1511Agent。1503–1509独立复核、1510–1514、多模态/研究篇、模型家族/阅读缺口和全书最终公开验收仍待。Goal保持active。
