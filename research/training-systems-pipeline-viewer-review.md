# Lab75 独立事件查看器：浏览器验收

2026-09-21，审查者 `/root/sharding_chapter`。**本次限定范围通过：四个已保存案例的显示、代表性交互和两档宽度未发现阻断性 UI 问题。** 没有重跑调度、生成新的实验数据或修改查看器。课程页和 iframe 嵌入由 root 另行验收，本记录不替代那部分结果。

## 对象、工具与身份

- 已读并使用 `vercel:agent-browser` 技能：`C:/Users/___________/.codex/plugins/cache/openai-curated-remote/vercel/0.21.4/skills/agent-browser/SKILL.md`。
- CLI：缓存中的 `npx.cmd --yes agent-browser@0.38.1`。独立会话 `llm0-pipeline-viewer`；没有操作 root 的 `llm0-qa`。
- 实际 URL：`http://127.0.0.1:4278/llm-from-zero/labs/pipeline-schedules-reference-v1.html`。使用 root 已运行的 preview，没有启动或停止服务器。
- 页面源文件：`docs/public/labs/pipeline-schedules-reference-v1.html`，351983 B，SHA256 `49ce3f21212cf75599425a583a506e5fae805ec60095f06feee088df7de78c79`。验收前后哈希相同。
- 浏览器记录：`research/training-systems-pipeline-viewer-browser.json`，57889 B，SHA256 `b950fbdc4588a4ea4acca5c2d0ff8edc755e948c7f9eb35d067c92f2dc3c2a5d`。保留98项浏览器命令/观察；重复快照保留前20行、原快照行数及UTF-8 SHA，不重复存整页refs。
- 截图11张，逐张实际调用 `view_image` 查看；字节、像素尺寸和SHA均在JSON中。长页截图有显示缩小，另查看了原视口截图，未声称在缩小总览里逐字读清所有表格单元。

打开页面后先取得 snapshot、errors、初始截图，再开始交互；页面初始错误输出为空。首次截图为浏览器初始1264×625，正式桌面验收设1440×1000，手机验收设390×844。

## 四个案例实际切换

每个宽度下均用CLI `select` 实际切换四个选项，并在切换后取得新快照和DOM观察。不是只读页面源码后推断交互成功。

| 下拉选项 | 显示T | SVG事件条 | 事件表行 | 1440宽度 | 390宽度 |
| --- | ---: | ---: | ---: | --- | --- |
| 阶段均衡，先填满后排空，反向按微批顺序 | 33 | 64 | 64 | 通过 | 通过 |
| 阶段均衡，同步1F1B | 33 | 64 | 64 | 通过 | 通过 |
| 阶段1耗时加倍，先填满后排空 | 57 | 64 | 64 | 通过 | 通过 |
| 阶段1耗时加倍，同步1F1B | 53 | 64 | 64 | 通过 | 通过 |

桌面还直接读取页面已有 `saved-data` 中相应案例的 `timeline.time` 与事件数组长度，与显示对应；没有求解前驱、重排时间线或重新生成T。每次切换默认选中第一个事件，选中信息没有遗留上一案例。

阶段账本对应地显示均衡忙碌24、在途峰值两种排法分别[8,8,8,8]与[4,3,2,1]；变慢案例阶段1忙碌48。这里只确认已有表格内容与案例切换，不作为新的模拟正确性或资源计算审查。

## 实际交互

在桌面均衡填满排空案例完成以下操作，逐次读取事件说明、`aria-pressed`与选中表格行：

- 悬停`s3/B0`，说明变成第33/64个事件，区间[11,13)，前驱和声明活动区间出现；图内与事件表均选择同一ID。
- 将焦点放到首事件；ArrowRight到`s0/F1`，ArrowLeft回`s0/F0`。End到`s0/B7`，再次ArrowRight保持末项；Home回首项，再次ArrowLeft保持首项。首尾对应的前/后按钮禁用状态正确。
- Tab从首事件进入第二个事件；“上一个事件”和“下一个事件”按钮分别切回首项、再到第二项，并将焦点放到对应SVG事件。
- 实际点击事件表第45行按钮`s2/B3`，选中信息、SVG焦点与表格选中行一致；说明区被带入视野。
- 两个details均实际展开。均衡填满排空例显示23条活动快照、32条活动区间和10条来源身份记录。

手机变慢1F1B案例还实际使用Home和End：Home将图容器滚到左端并选择首项，End将图容器滚到右端并选择第64项`s0/B7`。显示的末事件为[51,53)，活动区间为[33,53)，内容可读。手机上第二个details实际收起、再展开，`open`状态及内容恢复正确。

这些是代表性路径，不是所有64事件在四案例中的逐一点击测试。没有屏幕阅读器朗读验收，也没有将语义属性存在等同于完整无障碍验收。

## 两档宽度与截图观察

四案各自的 `innerWidth`、document.scrollWidth、body.scrollWidth均为1440或390。两details展开后也没有把整页撑宽。

- 桌面主区域内容宽1146，图表与各表格容器宽度一致，无内部横溢。标题、选择框、三项统计、四行事件、按钮和说明区在相应视口截图中排布正常。
- 手机容器宽328，图宽710，阶段表宽513、事件表宽522，其余明细表约336–356。超出部分由各自`overflow-x:auto`容器承接，页面仍为390，page scrollX保持0。
- 用文档支持的容器scroll命令实际从图左端滚到右端，scrollLeft为0→382；阶段表向右滚到185，末列可见，整页不横移。手机Home/End也能把首末事件带入可见图区域。
- 手机统计项改为纵排，标题与说明自然换行。来源SHA在窄列内换行会使该明细较长，但没有整页溢出或覆盖。

截图索引（均位于`research/screenshots/`）：

| 文件后缀，统一前缀`review-pipeline-viewer-` | 实际查看内容 |
| --- | --- |
| `initial.png` | 初始页面，不作为正式两档宽度证据 |
| `desktop-overview.png` | 1440×1000标题、统计与完整图 |
| `desktop-full.png` | 1440×8093全页，两details展开，总体结构 |
| `desktop-details.png` | 桌面活动快照和区间表视口细节 |
| `mobile-top.png` | 390×844标题、选择框及纵排统计 |
| `mobile-full.png` | 390×14176全页，两details展开，总体结构 |
| `mobile-chart-left.png` | 首次scrollintoview后的图视口；文件名沿用，实际容器当时居中，不能当作左端证据 |
| `mobile-chart-start.png` | Home后左端，首事件聚焦 |
| `mobile-chart-end.png` | End后右端，末事件聚焦 |
| `mobile-table-end.png` | 表容器向右滚动后末列与说明 |
| `mobile-sources.png` | 窄屏来源身份表和SHA换行 |

## 工具调用偏差与真实边界

1. shell PATH没有直接的`agent-browser`，改用既有记录及root确认的缓存npx版本，没有另装全局工具。
2. 首个直接引号eval在Windows/npx传参时失败，返回SyntaxError；之后统一stdin传JavaScript。root发现根目录0字节`e.textContent)})`，与该表达式末尾相符，已向root确认来源并请其清理；本代理没有自行删除限定目录外文件。该意外文件不是预期产物，也未隐去这次失败。没有将其归为网页错误。
3. 一次`mouse wheel`水平请求报告发送成功，观察到图的scrollLeft仍为191，故不计通过。随后以真实Home/End焦点及已文档化容器scroll核实两端可达。没有为此改CSS或用直接DOM赋值伪造滚动；物理触屏滑动和特定鼠标驱动行为仍未测。
4. 一次DOM观察误把未聚焦时的BODY全文放入`active`字段，包含重复页面数据；保存记录将该字段明确改为BODY说明，保留事件选择、区间、表格行等实际观察，不把无焦点悬停写成键盘聚焦。

验收过程中多次errors/console及最后一次查询均为空数组。独立会话已通过CLI `close`成功关闭；preview4278留给root，未停止、未切换到root的新预览或会话。

本次**0 Lab执行、0新调度/时间线生成、0模型前后向、0数值模拟、0真实训练通信、0 GPU或网络性能测量**。仅页面读取已保存数组后展示及浏览器UI操作；没有运行Lab verifier或改HTML源码/原结果。

未测其它浏览器引擎、真实手机触摸、屏幕阅读器、高倍缩放、打印、所有事件组合、断网/恶意数组或存储损坏。没有全站构建、课程页/iframe验收或发布操作。计划内产物为本审查、浏览器JSON和11张指定前缀截图；前述意外0字节shell产物已单独向root披露。
