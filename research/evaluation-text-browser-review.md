# 1403《答案怎样从文本变成分数》局部浏览器验收

2026-09-21。本轮通过，未发现需要修改正式页面的布局或交互问题。

## 对象与边界

- 正式源：`docs/zh-cn/course/14-evaluation-reliability/scoring-text-and-code.md`，53,381 B，SHA256 `79e42085260af64d6f0a0d430125afb9e64a2f54f2b5f195bcaccedbcf12b945`。本轮结束时重新读取磁盘身份，与 root 交付一致。
- 地址：`http://127.0.0.1:4295/llm-from-zero/zh-cn/course/14-evaluation-reliability/scoring-text-and-code`。
- 已读 agent-browser 与 agent-browser-verify 技能；使用本地已安装的 agent-browser@0.38.1、独立会话 `llm0-text-qa`。首次直接 open，随即 snapshot、errors、截图。
- 只检查本章、1402 的进出链接及首页导航。没有启动或停止预览服务，没有运行正文命令、实验、模型、构建或重新评测搜索性能；没有修改课程或配置。

## 页面与公式

两次完整 DOM 测量均在六个原生 summary 已逐一真实点击展开后进行，并保存全部答案文本以核读。

| 项目 | 1440×1000 | 390×844 |
| --- | --- | --- |
| document clientWidth / scrollWidth | 1440 / 1440 | 390 / 390 |
| KaTeX 总数／实际可见数 | 96 / 96 | 96 / 96 |
| 显示公式 | 29 | 29 |
| KaTeX 错误 | 0 | 0 |
| 六份答案 open | 全 true | 全 true |
| 正文表格／代码块 | 20 / 13 | 20 / 13 |
| 容器内需要横滚的表格／代码 | 0 / 1 | 6 / 6 |

29 个显示公式均未超过自身容器；窄屏全部 96 个公式的外边界均在视口内。没有页面整体横向溢出。代表性截图核到了桌面首屏、窄屏 DP 公式、展开的组合计数解答、DP 表与长命令区域。公式与答案内容核读的依据是 DOM 全量记录加代表图，不声称逐公式分别截图。

## 横向滚动的实际操作

所有索引从 0 开始，按本章 DOM 顺序。

首先对窄屏实际溢出的每个区域执行真实 click 聚焦，再按一次 ArrowRight，随后读取 activeElement 和 scrollLeft。全部聚焦成功；表格六项从 0 到 40 px，代码五项到 40 px，代码 9 到其最大值 28 px。这一步只证明实际键盘横滚，不能称各区域都已到最右端。

随后单独通过程序设置 `scrollLeft = scrollWidth` 核查右端可达。该补查明确属于程序滚动，不是键盘到右端、物理触屏或真实触控板手势。12 项均满足最终 scrollLeft 等于 scrollWidth−clientWidth：

| 区域 | 索引 | 最终 scrollLeft / 最大值（px） |
| --- | --- | --- |
| 表格 | 3、4、5、9、11、16 | 59、59、259、159、59、159，均等于最大值 |
| 代码 pre | 3、5、7、9、11、12 | 112、143、51、28、466、51，均等于最大值 |

DP 表和最长命令的初次小幅横移图与右端图分别保留，未用右端截图覆盖初次证据。桌面唯一溢出代码也是索引 11；桌面只记录其 688 / 856 px 宽度，键盘与右端交互是在窄屏完成，不扩大为桌面每种输入设备验证。垂直定位截图时使用过 scrollIntoView 和 scrollBy，同样不标成物理滚动。

## 交互与导航

- 六个 `details > summary` 通过 CLI 原生 click 逐一展开；两宽完整测量时均打开，六份完整 DOM 答案已读。
- 对第 12 个代码块的复制按钮执行真实 click。事先只观察按钮属性，点击后捕获 class 从 `copy` 到 `copy copied`。这证明页面反馈发生；未读取剪贴板，不声称复制文本内容通过验证。
- 1403 的先修链接进入 1402，再点击 1402「相关讲解与实验」中的本章链接回到 1403；每次导航后重新 snapshot 并取 URL。
- 点击站点标题到首页，实际首屏截图可见正常首页内容。
- 从首页打开搜索，只输入一次完整标题「答案怎样从文本变成分数」。首次填入后的 snapshot 已有命中；截图保留首条结果，随后真实点击该结果进入 1403 的标题锚点。没有再次查询其他词或读取索引耗时探针。

## 异常、资源和证据

有一次工具操作失败：包含带引号属性值的选择器经 Windows 命令行传递后，错误输出显示为 `.prerequisite-line a[href$=/interpreting-perplexity]`，报告 Element not found；页面没有导航。随后按已观察的两个先修链接，以 `find nth 1 '.prerequisite-line a' click` 成功。原始失败输出保留在 JSON，不算作站点坏链接，也不伪装为首次成功。初始全页交互 snapshot 的工具展示曾截断；公式和答案依据后续完整结构化探测，不依赖该截断内容。

最终 errors 与 console 命令均无输出；错误 overlay 为 false，brokenImages 为空。最终已有 Performance 资源条目共 41 条，记录的 responseStatus 全部 200（包括当前页面脚本、字体、图标、首页图片和搜索索引）。只报告本会话已经加载的资源，不等于外部文献／私有 GitHub 链接联网验收。

十张截图均实际打开查看，保存在 `research/screenshots/`：

1. `evaluation-text-startup.png`：启动首屏，默认初始视口。
2. `evaluation-text-desktop-top.png`：1440×1000 首屏。
3. `evaluation-text-narrow-table.png`：DP 表经键盘小幅横移。
4. `evaluation-text-narrow-code.png`：长命令经键盘小幅横移。
5. `evaluation-text-narrow-formula.png`：DP 前缀公式与文字。
6. `evaluation-text-narrow-answer.png`：练习 5 已展开。
7. `evaluation-text-narrow-table-right.png`：DP 表程序滚动到右端。
8. `evaluation-text-narrow-code-right.png`：长命令程序滚动到右端，复制按钮仍有悬停显示。
9. `evaluation-text-home.png`：实际点击到首页。
10. `evaluation-text-search.png`：单次完整标题查询的结果。

测量、答案全文及包含失败的工具输出见 `research/evaluation-text-browser.json`。浏览器关闭命令已成功（chunk `4e75e7`）；结束时仅关闭自己的 `llm0-text-qa`，未操作 root 的预览进程。

产物写入后，工具编排中额外打印文本字节数时遇到 `TextEncoder is not defined`；这发生在 JSON 已保存之后，不在浏览器中。随后使用 PowerShell 核对文件身份，未重新浏览或复测页面。
