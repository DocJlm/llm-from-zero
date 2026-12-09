# 网页性能教程的九份译文

2026-12-10。依据[简中阅读记录](easy-vibe-root-35.jsonl)第 2 行，逐篇核对 easy-vibe [固定版本](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs)下 `appendix/3-browser-and-frontend/web-performance.md` 的译本。[笔记](easy-vibe-performance-20261210.jsonl)按版列出观察和原始行号。[校验记录](easy-vibe-performance-20261210.json)保留每版文件摘要、围栏和同文映射。英文逐行读，繁中对简中，另七版对英文。去除空行与首尾空白后，5,418 个非空行中另读 3,683 行，1,735 行按顺序映射至已经读过的相同内容。译本只增加重复版本记录。

## 声称的效果怎样核实

- 要从请求数判断传输量，先看请求的文件是什么，再加响应正文的字节。英文第 411、567 行两处延迟载入都把占位图填入 src。文内给出的张数、带宽节省比例及加载时间没有配套的原始记录。
- 英文第 376 行描述首次内容绘制。第 501 行的算式取自导航计时，起点是 fetchStart，终点是 loadEventEnd。它没有观察到哪一刻画出了第一块内容。可对照 [FCP 的定义](https://web.dev/articles/fcp)。
- 英文第 450、459、463 行分别谈超限、文件命名和告警阈值。[Vite 的分块告警选项](https://vite.dev/config/build-options.html#build-chunksizewarninglimit)与阻止合并分属不同环节。教材站这次保留原阈值，另测直接访问和跳转，见[公式脚本对照](../first-edition-review/math-lean.md)。

## 代码核对

每份含 24 个围栏，共 216 个。只对其中 63 个 js 围栏做模块语法检查。九版各有一段将普通 import 和按需加载的同名 About、Contact 声明放在一起。整段均报告重声明，沿第二次 About 声明分开检查后，18 个片段均可解析。含注释在内按文本摘要复用结果，实际解析 73 份不同文本。这个结果只说明语法，未加载示例模块、执行命令、编译 Vue 模板、阅读四个演示组件源码、收集用户数据或实测上游项目。

在项目根目录用 `python -B -X utf8 research/reading/easy-vibe-performance-20261210.py` 对应[脚本](easy-vibe-performance-20261210.py)复查。需要与清单匹配的本地上游快照和 Node，本次为 v22.23.2。
