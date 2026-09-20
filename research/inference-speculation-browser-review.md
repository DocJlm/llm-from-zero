# 1308 推测解码：浏览器接收记录

2026-09-21，独立会话 `llm0-speculation-qa`，agent-browser 0.38.1。依照已安装的 agent-browser 与 agent-browser-verify 技能执行。结论：本章限定网页接收通过，没有需要修改正文或组件的排版问题。保留了两次操作方式造成的失败记录，详见下文，不能把本轮笼统描述为“从未出现错误”。

## 范围、页面身份与启动

正式页：`docs/zh-cn/course/13-inference-deployment/speculative-decoding.md`，32631字节，SHA-256 `094666dfb5c38f60a5e494cdd9d5a425d5ce36719bac0c987a663963ee2ef0d8`。结束时重新读取文件字节确认，身份与主任务交接一致。

主任务提供的构建已成功，耗时39.62秒；本审查没有重新构建。自行启动全新4286预览（终端session 10820），之后立即用直接CLI首次open，再snapshot、errors和截图，未用可能挂住首次daemon输出管道的capture wrapper。启动时页面标题、正文与导航正常，errors为空，无空白页或错误遮罩。初始地址为 `http://127.0.0.1:4286/llm-from-zero/zh-cn/course/13-inference-deployment/speculative-decoding.html`。

仅检查1308。1307只访问其末尾pager并点击下一节，不复测该章正文。不运行、导入、调用Lab78或其它实验；没有随机采样、模型、计时或机制验证。本轮没有修改docs、Git、全局组件或旧验收脚本。阅读进度与收藏不在这次增量范围。

## 两种宽度的正文与公式

| 项目 | 390×844 | 1440×1000 |
|---|---:|---:|
| 页面scrollWidth | 390 | 1440 |
| KaTeX公式总数 | 150 | 150 |
| 块级公式 | 18 | 18 |
| 零尺寸公式 | 0 | 0 |
| KaTeX错误 | 0 | 0 |
| 超出自身容器的块级公式 | 0 | 0 |
| 表格以外超出页面的行内公式 | 0 | 0 |
| 原生details | 7 | 7 |
| 练习详解 | 6 | 6 |
| 代码块/复制按钮 | 4/4 | 4/4 |

每种宽度均先关闭7个details，再逐一调用其原生summary的click方法，记录点击后的open状态和高度；7项均实际展开。不是仅直接设置 `open=true` 后把结果当作点击成功。第一个是“再深入一点：接受率与两个分布相差多远”，其余6项是“展开详解”。展开后测量了全部150个公式，并在原始JSON中保存每个公式的TeX、尺寸和类型。

两种宽度下均未发现坏图、公式原始美元符号残留或Vite错误遮罩。人工查看首页、证明、缓存表与练习答案截图：窄屏证明的分行和符号完整，答案中的行内公式可以随正文换行；桌面正文、侧栏和页内目录正常。这里的“全部公式检查”指对150项逐项DOM测量；人工视觉检查范围是下列11张实际截图，不声称把所有公式分别截屏阅读了一遍。

## 表格与伪码复制

窄屏的三张表格分别为：401/342、342/342、406/342像素（内容宽/容器宽），均为 `overflow-x:auto` 且 `tabindex=0`。整页仍为390像素，没有因表格撑宽。桌面三张表均为688/688像素，无需横滑。

对窄屏第3张缓存状态表，先定位并聚焦表格，再实际发送两次ArrowRight。scrollLeft从0变为64像素，到达可横滑范围的右端；页面宽度仍为390，焦点留在表格。保存并查看了滚到右端的截图，最右列可见；此时左列被容器裁掉是滚动位置的正常结果。

本章有4个复制按钮。本次实际验证第3个按钮，即第7节完整伪码，代码前缀为“输入：已提交前缀 H，剩余输出预算 R，计划草稿数 G”。先前通过DOM `button.click()` 调用时，80毫秒后未出现copied反馈。原始事件 `narrow-pseudocode-copy` 保留这个失败状态。随后取得新快照，用agent-browser的真实浏览器点击 `@e157`，记录到 `class="copy copied"` 与CSS反馈“已复制”。没有读剪贴板，也不据此声称逐字核验了剪贴板内容。

最终 `errors --json` 明确保存了初次操作的错误：`NotAllowedError: Failed to execute 'writeText' on 'Clipboard': Write permission denied.`。因此判断初次DOM点击没有获得所需写入手势；真实浏览器点击成功，未要求修改页面来绕过浏览器的权限规则。错误记录未清空、覆盖或伪装成首次成功。

## 上一章与搜索进入本章

在1307“哪些数值得多留一点精度”页，只读取末尾pager。起初 `.pager` 只匹配到前一节容器；随后尝试 `nav[aria-label=Pager]` 没有匹配，命令exit 1原样保留。读取实际DOM后确认导航使用 `nav.prev-next` 与 `aria-labelledby`，再从该区域取得真实下一节ref。

实际点击1307的 `@e348`“下一节 先让便宜模型猜几步，大模型怎样确认”，成功进入 `/llm-from-zero/zh-cn/course/13-inference-deployment/speculative-decoding`。重新snapshot确认h1为本章标题。这验证了实际链接跳转，而不只是检查href。

随后点击顶栏搜索，输入“先让便宜模型猜几步”。输入后的第一张立即快照尚未列出异步结果；接着的截图、正文读取和新快照显示标题结果排在第一项，并有本章多个小节结果。实际点击首条标题链接 `@e729`，搜索框关闭，地址进入本章h1锚点，重新snapshot确认标题正确。没有为通过检查改成只验证搜索索引文件。

## 截图与原始记录

以下11张均在本次实际打开查看；没有生成后不看就记为视觉通过：

- `research/screenshots/inference-speculation-startup.png`：启动后正文、导航与标题。
- `research/screenshots/inference-speculation-narrow-top.png`：390像素首页。
- `research/screenshots/inference-speculation-narrow-proof.png`：正残差与最终概率证明。
- `research/screenshots/inference-speculation-narrow-table-right.png`：键盘横滑后的缓存表。
- `research/screenshots/inference-speculation-narrow-pseudocode.png`：完整伪码所在代码块；宽行在代码容器内横向裁切。
- `research/screenshots/inference-speculation-narrow-answer.png`：练习5详解及相邻题目。
- `research/screenshots/inference-speculation-desktop-top.png`：1440像素首页与侧栏。
- `research/screenshots/inference-speculation-desktop-proof.png`：证明与已展开的深入说明。
- `research/screenshots/inference-speculation-desktop-table.png`：完整缓存表。
- `research/screenshots/inference-speculation-desktop-answer.png`：练习5详解与练习6开头。
- `research/screenshots/inference-speculation-search.png`：真实搜索结果和首条标题命中。

`research/inference-speculation-browser.json` 保存49个后续CLI事件及启动说明、原始stdout/stderr、退出状态、stdin JavaScript、逐公式测量、截图身份和最终源码身份。复杂eval全部经stdin传入，未把箭头函数拼入PowerShell/cmd命令。辅助脚本只操作浏览器及保存UI记录，没有读取执行任何Lab函数。

结束时执行本会话的 `close`，返回“Browser closed”。本章接收已完成，无待修内容；4286仅为本地预览，不构成公开发布。
